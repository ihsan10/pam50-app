"""
train.py (v2) -- PAM50 subtype classifier: leak-free evaluation, calibration,
explainability, applicability domain, portable export.

WHAT THE LABELS ARE: the PAM50 subtypes in GSE96058 are OUTPUTS OF THE PAM50
ALGORITHM (Parker method), not independent clinical truth. This script therefore
measures how well a model AGREES WITH THAT ALGORITHM.

DESIGN (every choice is explained in the report):
  * Unit of analysis = PATIENT. Each patient is represented by ONE sample (the original,
    not the 'repl' repeat). So nobody can be in training and test, and nobody is counted twice.
  * The 136 technical replicates are not used for training. They are used to measure how
    reproducible the PAM50 labels (and our model) are when the same tumour is measured twice.
  * Both sequencing platforms (HiSeq 2000 and NextSeq 500) are used. The report checks how
    well a model trained on HiSeq transfers to NextSeq.
  * ~20% of patients form a TEST set that is touched exactly once (stage 'final').

SHIPPED MODEL = LOGISTIC REGRESSION (decision after the first test look: XGBoost and logistic
regression perform the same, so the simpler one is shipped). Order of stages:
  python train.py cv  ->  python train.py final  ->  python train.py export-lr
'final' keeps XGBoost as the comparison model (bundle in model_bundle_xgboost/). 'export-lr'
refits logistic regression on the development patients with the C chosen in 'cv', chooses its
threshold from development cross-validation, reports the test set (already used; nothing is tuned
on it) and writes model_bundle/ as plain JSON (no pickle, no scikit-learn needed to load it).

STAGES:
  python train.py cv      Development patients only: tuning, model comparison, sanity
                          controls, calibration, threshold, replicate reproducibility,
                          platform transfer, applicability domain, explainability.
                          The test set is never used. Run it as often as you like.
  python train.py final   Looks at the TEST set ONCE, writes the report and the XGBoost
                          comparison bundle (model_bundle_xgboost/). Refuses to run twice
                          unless you add --force (the report then says the test set was
                          looked at more than once).
  python train.py export-lr   Exports the shipped logistic regression to model_bundle/.

Files are found automatically if they are in the current folder
(*gene_expression*.csv and *series_matrix*.txt). Or give them explicitly:
  python train.py cv --expr EXPRESSION.csv --meta MATRIX_HISEQ.txt MATRIX_NEXTSEQ.txt

Needs: numpy pandas scipy scikit-learn xgboost  (matplotlib optional, for plots)
"""
import argparse
import datetime
import glob
import gzip
import json
import math
import os
import re
import shutil
import sys
import time
from collections import Counter

import numpy as np
import pandas as pd
import sklearn
import xgboost
from scipy.optimize import minimize_scalar
from scipy.stats import loguniform, randint, rankdata, uniform
from sklearn.base import BaseEstimator, ClassifierMixin, clone
from sklearn.covariance import LedoitWolf
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (accuracy_score, balanced_accuracy_score, confusion_matrix,
                             f1_score, log_loss, precision_recall_fscore_support)
from sklearn.model_selection import (GridSearchCV, RandomizedSearchCV, StratifiedKFold,
                                     train_test_split)
from sklearn.neighbors import NearestCentroid
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import LabelEncoder, StandardScaler
from sklearn.utils.class_weight import compute_sample_weight
from xgboost import XGBClassifier

# ============================== SETTINGS (edit here) ===============================
SEED = 42                      # one fixed seed used everywhere
CV_FOLDS = 5                   # cross-validation folds on the development patients
TEST_FRACTION = 0.20           # share of PATIENTS held out as the final test set
DEFAULT_N_ITER = 20            # random-search settings tried for XGBoost
LR_C_GRID = [0.01, 0.1, 1, 10, 100]    # regularisation strengths tried for logistic regression
VERSION = "1.0.0"              # version written by the XGBoost 'final' stage (comparison bundle)
LR_VERSION = "2.0.0"           # shipped model = logistic regression; new file format => major version
XGB_ARCHIVE = "model_bundle_xgboost"   # where the XGBoost comparison bundle is kept
INPUT_SCALE = "log2(FPKM+0.1)"
LABEL_NOTE = ("Labels are outputs of the PAM50 algorithm (Parker method), not independent "
              "clinical truth, so this model measures agreement with that algorithm.")

# Rule for the "uncertain" threshold, fixed BEFORE seeing results. Cross-validated predictions
# on development patients decide it; the test set only checks it afterwards:
#   the lowest threshold where, among samples the model answers, accuracy >= TARGET_ACC
#   while it still answers at least MIN_COVERAGE of all samples.
TARGET_ACC = 0.95
MIN_COVERAGE = 0.80
THRESHOLD_GRID = [round(t, 2) for t in np.arange(0.40, 0.96, 0.05)]
PLACEHOLDER_THRESHOLD = 0.60
DOMAIN_PERCENTILE = 99         # applicability domain: flag the 1% most unusual development profiles

# The 50 PAM50 genes (Parker et al., 2009), standard symbols. This order is the
# column order the exported model expects.
PAM50 = ["ACTR3B", "ANLN", "BAG1", "BCL2", "BIRC5", "BLVRA", "CCNB1", "CCNE1", "CDC20", "CDC6",
         "CDH3", "CENPF", "CEP55", "CXXC5", "EGFR", "ERBB2", "ESR1", "EXO1", "FGFR4", "FOXA1",
         "FOXC1", "GPR160", "GRB7", "KIF2C", "KRT14", "KRT17", "KRT5", "MAPT", "MDM2", "MELK",
         "MIA", "MKI67", "MLPH", "MMP11", "MYBL2", "MYC", "NAT1", "NDC80", "NUF2", "ORC6",
         "PGR", "PHGDH", "PTTG1", "RRM2", "SFRP1", "SLC39A6", "TMEM45B", "TYMS", "UBE2C", "UBE2T"]
assert len(PAM50) == 50 and len(set(PAM50)) == 50

EXPECTED_CLASSES = {"Basal", "Her2", "LumA", "LumB", "Normal"}
LOG2_0_1 = math.log2(0.1)
REPL_RE = re.compile(r"[_\-\s]*repl\d*$", re.IGNORECASE)
N_JOBS = os.cpu_count() or 1

PARAM_DIST = {                 # XGBoost settings the random search draws from (modest on purpose)
    "n_estimators": randint(100, 501),
    "max_depth": randint(2, 7),
    "learning_rate": loguniform(0.03, 0.3),
    "subsample": uniform(0.6, 0.4),
    "colsample_bytree": uniform(0.5, 0.5),
    "min_child_weight": randint(1, 11),
    "reg_lambda": loguniform(0.5, 20),
    "gamma": uniform(0.0, 2.0),
}


# ==================================== helpers ======================================
class Tee:
    """Print to screen AND to a report file."""
    def __init__(self, path):
        self.file = open(path, "w", encoding="utf-8")
        self.screen = sys.stdout

    def write(self, text):
        self.screen.write(text)
        self.file.write(text)
        self.file.flush()

    def flush(self):
        self.screen.flush()
        self.file.flush()

    def __getattr__(self, name):          # anything else (isatty, encoding...) -> real screen
        return getattr(self.screen, name)


def header(title):
    print("\n" + "=" * 78 + f"\n{title}\n" + "=" * 78)


def to_py(obj):
    """Make numpy numbers JSON-friendly."""
    if isinstance(obj, dict):
        return {str(k): to_py(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [to_py(v) for v in obj]
    if isinstance(obj, np.generic):
        return obj.item()
    if isinstance(obj, np.ndarray):
        return obj.tolist()
    return obj


def save_json(path, obj):
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(to_py(obj), fh, indent=2)


def open_text(path):
    if path.endswith(".gz"):
        return gzip.open(path, "rt", encoding="utf-8", errors="replace")
    return open(path, "r", encoding="utf-8", errors="replace")


def count_test_looks(outdir):
    """How many times has the test set been evaluated by a 'final' look? (one line per look in the lock
    file; lines starting with 'export-lr' record the logistic-regression export and are not counted)"""
    path = os.path.join(outdir, "TEST_SET_USED.txt")
    if not os.path.exists(path):
        return 0
    lines = open(path, encoding="utf-8").read().splitlines()
    return len([ln for ln in lines if ln.strip() and not ln.startswith("export-lr")])


def short_instrument(name):
    return name.replace("Illumina ", "")


# ================================= data loading ====================================
def read_metadata(paths):
    """sample name -> {'label', 'instrument'} from one or more GEO series-matrix files."""
    meta = {}
    for path in paths:
        titles, chars = [], None
        with open_text(path) as fh:
            for line in fh:
                if line.startswith("!series_matrix_table_begin"):
                    break
                parts = line.rstrip("\n").split("\t")
                vals = [v.strip().strip('"') for v in parts[1:]]
                if parts[0] == "!Sample_title":
                    titles = vals
                elif parts[0] == "!Sample_characteristics_ch1":
                    if chars is None:
                        chars = [{} for _ in vals]
                    for i, v in enumerate(vals):
                        if ": " in v:
                            k, val = v.split(": ", 1)
                            chars[i][k.strip()] = val.strip()
        if not titles or chars is None:
            raise ValueError(f"{path}: no sample titles / characteristics found")
        for t, c in zip(titles, chars):
            if t in meta:
                raise ValueError(f"sample {t} appears in two metadata files")
            meta[t] = {"label": c.get("pam50 subtype"),
                       "instrument": short_instrument(c.get("instrument model", "unknown"))}
    return meta


def load_pam50_expression(path):
    """Read the big expression file in chunks and keep ONLY the 50 PAM50 gene rows."""
    kept = []
    for chunk in pd.read_csv(path, index_col=0, chunksize=2000):
        chunk.index = chunk.index.astype(str).str.strip()
        hit = chunk[chunk.index.isin(PAM50)]
        if len(hit):
            kept.append(hit)
    genes = pd.concat(kept)
    missing = [g for g in PAM50 if g not in genes.index]
    assert not missing, (f"PAM50 genes missing from the expression file: {missing}. "
                         "Check for old names (KNTC2=NDC80, ORC6L=ORC6, CDCA1=NUF2).")
    assert genes.index.is_unique, "a PAM50 gene appears on more than one row"
    X = genes.loc[PAM50].T.astype(float)       # samples x 50, columns in the fixed PAM50 order
    X.columns.name = None
    return X


def patient_id(sample_name):
    """F3135repl -> F3135 : every sample of one patient gets the same id."""
    return REPL_RE.sub("", sample_name.strip())


def build_dataset(expr_path, meta_paths):
    header("DATA: loading and checks")
    X_all = load_pam50_expression(expr_path)
    meta = read_metadata(meta_paths)
    print(f"Expression columns (samples)          : {len(X_all)}")
    print(f"Samples in metadata file(s)           : {len(meta)}")
    unknown = {meta[n]["label"] for n in X_all.index if n in meta} - EXPECTED_CLASSES - {None}
    assert not unknown, f"unexpected label values: {unknown}"
    keep = [n for n in X_all.index if n in meta and meta[n]["label"] in EXPECTED_CLASSES]
    print(f"Samples with a PAM50 label            : {len(keep)}")
    print(f"Samples WITHOUT a label (skipped)     : {len(X_all) - len(keep)}"
          "   <- not in the metadata file(s) you gave")
    df = pd.DataFrame({
        "sample": keep,
        "patient": [patient_id(n) for n in keep],
        "label": [meta[n]["label"] for n in keep],
        "instrument": [meta[n]["instrument"] for n in keep],
        "is_repl": [bool(REPL_RE.search(n)) for n in keep],
    })
    # Every patient needs a labelled ORIGINAL sample; replicates without one are dropped.
    has_orig = set(df.loc[~df["is_repl"], "patient"])
    orphan = df["is_repl"] & ~df["patient"].isin(has_orig)
    print(f"Replicates whose original is missing  : {int(orphan.sum())} (dropped)")
    df = df[~orphan].reset_index(drop=True)
    assert df.loc[~df["is_repl"], "patient"].is_unique, "a patient has two original samples"
    X = X_all.loc[df["sample"]].copy()
    # ---- sanity checks on the numbers (scale, missing values) ----
    assert not X.isna().any().any(), "NaN values in the PAM50 expression table"
    lo, hi = float(X.values.min()), float(X.values.max())
    assert lo >= LOG2_0_1 - 1e-6, (f"smallest value {lo:.4f} is below log2(0.1)={LOG2_0_1:.4f}: "
                                   "the scale is not log2(FPKM+0.1)")
    top_gene = X.max().idxmax()
    print(f"PAM50 value range                     : {lo:.3f} .. {hi:.3f}  (floor = log2(0.1) = {LOG2_0_1:.3f})")
    print(f"  largest value is gene {top_gene}: {X[top_gene].max():.3f}; "
          f"median of all PAM50 values {np.median(X.values):.3f}")
    o = df[~df["is_repl"]]
    print(f"Patients (one original sample each)   : {len(o)}")
    print(f"Technical replicates (kept separately): {int(df['is_repl'].sum())}")
    print(f"Patients by instrument                : {dict(Counter(o['instrument']))}")
    print(f"Patients by subtype                   : {dict(Counter(o['label']))}")
    return X, df


def make_split(df, outdir):
    """Hold out ~20% of PATIENTS (stratified by subtype). A patient's replicates follow the patient."""
    o = df[~df["is_repl"]]
    dev_p, test_p = train_test_split(o["patient"].to_numpy(), test_size=TEST_FRACTION,
                                     stratify=o["label"].to_numpy(), random_state=SEED)
    set_of = {p: "dev" for p in dev_p}
    set_of.update({p: "test" for p in test_p})
    df["set"] = df["patient"].map(set_of)
    assert df["set"].notna().all()
    assert not (set(df.loc[df["set"] == "dev", "patient"]) & set(df.loc[df["set"] == "test", "patient"])), \
        "LEAK: a patient is in both development and test"
    path = os.path.join(outdir, "split.csv")
    split = df[["sample", "patient", "label", "instrument", "is_repl", "set"]]
    if os.path.exists(path):                       # same split in both stages, or stop
        old = pd.read_csv(path)
        if not old[["sample", "set"]].equals(split[["sample", "set"]]):
            raise SystemExit("split.csv differs from the split computed now. The input files "
                             "changed between stages. Delete the outputs folder and start again.")
    else:
        split.to_csv(path, index=False)
    isrep, isdev = df["is_repl"].to_numpy(), (df["set"] == "dev").to_numpy()
    return {"dev_o": np.where(isdev & ~isrep)[0], "dev_r": np.where(isdev & isrep)[0],
            "test_o": np.where(~isdev & ~isrep)[0], "test_r": np.where(~isdev & isrep)[0]}


# ==================================== models =======================================
class BalancedXGB(XGBClassifier):
    """XGBoost that computes 'balanced' sample weights from whatever training labels it is
    given (so inside cross-validation the weights come from the training part only)."""
    def fit(self, X, y, **kwargs):
        kwargs.pop("sample_weight", None)
        return super().fit(X, y, sample_weight=compute_sample_weight("balanced", y), **kwargs)


class SpearmanCentroid(BaseEstimator, ClassifierMixin):
    """Parker-style nearest centroid: centre every gene on the TRAINING median, build one
    centroid per subtype, and assign the subtype whose centroid has the highest Spearman
    (rank) correlation with the sample's 50 values. This mimics how the labels were made."""
    def fit(self, X, y):
        X = np.asarray(X, float)
        self.classes_ = np.unique(y)
        self.median_ = np.median(X, axis=0)
        Xc = X - self.median_
        self.centroids_ = np.vstack([Xc[np.asarray(y) == c].mean(axis=0) for c in self.classes_])
        return self

    def predict(self, X):
        Xc = np.asarray(X, float) - self.median_
        rx, rc = rankdata(Xc, axis=1), rankdata(self.centroids_, axis=1)
        rx = rx - rx.mean(1, keepdims=True)
        rc = rc - rc.mean(1, keepdims=True)
        rx /= np.linalg.norm(rx, axis=1, keepdims=True)
        rc /= np.linalg.norm(rc, axis=1, keepdims=True)
        return self.classes_[(rx @ rc.T).argmax(axis=1)]


def make_xgb(**params):
    return BalancedXGB(objective="multi:softprob", tree_method="hist", eval_metric="mlogloss",
                       random_state=SEED, n_jobs=N_JOBS, **params)


def make_lr(C=1.0):
    return make_pipeline(StandardScaler(),
                         LogisticRegression(class_weight="balanced", max_iter=5000, C=C))


def make_baselines(lr_C):
    return {
        "Nearest centroid (z-score, Euclidean)": make_pipeline(StandardScaler(), NearestCentroid()),
        "Nearest centroid (Parker-style, Spearman)": SpearmanCentroid(),
        f"Logistic regression (balanced, C={lr_C:g})": make_lr(lr_C),
    }


def oof_predict(model, X, y, df, io, ir, n_classes, want_proba, seed=SEED + 1, y_override=None):
    """Out-of-fold predictions at PATIENT level: every patient is predicted by a model that never
    saw that patient. Replicates are predicted by the model that did not see their patient."""
    yo = y[io] if y_override is None else y_override
    pat = df["patient"].to_numpy()
    pat_o, pat_r = pat[io], pat[ir]
    pred_o = np.full(len(io), -1)
    pred_r = np.full(len(ir), -1)
    proba_o = np.full((len(io), n_classes), np.nan) if want_proba else None
    skf = StratifiedKFold(n_splits=CV_FOLDS, shuffle=True, random_state=seed)
    for tr, va in skf.split(np.zeros(len(io)), yo):
        m = clone(model).fit(X.iloc[io[tr]], yo[tr])
        pred_o[va] = m.predict(X.iloc[io[va]])
        if want_proba:
            proba_o[va] = m.predict_proba(X.iloc[io[va]])
        rm = np.isin(pat_r, pat_o[va])
        if rm.any():
            pred_r[rm] = m.predict(X.iloc[ir[rm]])
    assert (pred_o >= 0).all()
    return pred_o, proba_o, pred_r


# ================================== metrics/report =================================
def summarize(y_true, y_pred, n_classes):
    labels = list(range(n_classes))
    p, r, f, s = precision_recall_fscore_support(y_true, y_pred, labels=labels, zero_division=0)
    return {
        "n": int(len(y_true)),
        "accuracy": float(accuracy_score(y_true, y_pred)),
        "balanced_accuracy": float(balanced_accuracy_score(y_true, y_pred)),
        "macro_f1": float(f1_score(y_true, y_pred, labels=labels, average="macro", zero_division=0)),
        "precision": p.tolist(), "recall": r.tolist(), "f1": f.tolist(), "support": s.tolist(),
        "confusion": confusion_matrix(y_true, y_pred, labels=labels).tolist(),
    }


def print_comparison(rows, classes):
    print(f"{'model':46s} {'acc':>6s} {'bal.acc':>8s} {'macroF1':>8s} |  recall: "
          + " ".join(f"{c:>7s}" for c in classes))
    for name, s in rows.items():
        print(f"{name:46s} {s['accuracy']:6.3f} {s['balanced_accuracy']:8.3f} {s['macro_f1']:8.3f} |"
              + " " * 10 + " ".join(f"{x:7.3f}" for x in s["recall"]))


def print_detail(name, s, classes):
    print(f"\n--- {name}  (n = {s['n']}) ---")
    print(f"accuracy {s['accuracy']:.3f} | balanced accuracy {s['balanced_accuracy']:.3f} "
          f"| macro F1 {s['macro_f1']:.3f}")
    print(f"{'subtype':10s} {'precision':>9s} {'recall':>7s} {'F1':>6s} {'n':>6s}")
    for i, c in enumerate(classes):
        print(f"{c:10s} {s['precision'][i]:9.3f} {s['recall'][i]:7.3f} {s['f1'][i]:6.3f} {s['support'][i]:6d}")
    print("confusion matrix (rows = algorithm label, columns = model prediction):")
    print(" " * 10 + " ".join(f"{c:>7s}" for c in classes))
    for i, c in enumerate(classes):
        print(f"{c:10s}" + " ".join(f"{v:7d}" for v in s["confusion"][i]))


def normalise(proba):
    proba = np.asarray(proba, dtype=float)
    return proba / proba.sum(axis=1, keepdims=True)       # float32 rounding: rows sum to exactly 1


def calibration_report(y, proba, n_classes):
    proba = normalise(proba)
    top, pred = proba.max(1), proba.argmax(1)
    onehot = np.eye(n_classes)[y]
    prior = np.bincount(y, minlength=n_classes) / len(y)
    out = {
        "brier": float(((proba - onehot) ** 2).sum(1).mean()),
        "brier_always_predict_class_frequencies": float(((prior - onehot) ** 2).sum(1).mean()),
        "log_loss": float(log_loss(y, proba, labels=list(range(n_classes)))),
        "bins": [],
    }
    edges = np.linspace(0.2, 1.0, 9)
    ece = 0.0
    for lo, hi in zip(edges[:-1], edges[1:]):
        m = (top >= lo) & ((top < hi) if hi < 1.0 else (top <= 1.0))
        if m.any():
            acc, conf = float((pred[m] == y[m]).mean()), float(top[m].mean())
            ece += m.mean() * abs(acc - conf)
            out["bins"].append({"lo": float(lo), "hi": float(hi), "n": int(m.sum()),
                                "mean_confidence": conf, "accuracy": acc})
    out["ece"] = float(ece)
    return out


def print_calibration(cal, title):
    print(f"\n{title}")
    print(f"  Brier score {cal['brier']:.4f}  (lower is better; always guessing class frequencies "
          f"would give {cal['brier_always_predict_class_frequencies']:.4f})")
    print(f"  log loss {cal['log_loss']:.4f} | expected calibration error (ECE) {cal['ece']:.4f} "
          "(0 = perfect; average gap between stated confidence and real accuracy)")
    print(f"  {'confidence bin':16s} {'n':>6s} {'mean conf.':>11s} {'accuracy':>9s}")
    for b in cal["bins"]:
        print(f"  {b['lo']:.1f} - {b['hi']:.1f}{'':6s} {b['n']:6d} {b['mean_confidence']:11.3f} {b['accuracy']:9.3f}")


def apply_temperature(proba, T):
    """Temperature scaling: p_k ** (1/T), renormalised. T > 1 softens, T < 1 sharpens."""
    z = np.log(np.clip(normalise(proba), 1e-12, 1.0)) / T
    z -= z.max(axis=1, keepdims=True)
    p = np.exp(z)
    return p / p.sum(axis=1, keepdims=True)


def fit_temperature(y, proba):
    def nll(T):
        p = apply_temperature(proba, T)
        return -np.log(p[np.arange(len(y)), y] + 1e-12).mean()
    return float(minimize_scalar(nll, bounds=(0.3, 5.0), method="bounded").x)


def threshold_table(y, proba, n_classes):
    proba = normalise(proba)
    top, pred = proba.max(1), proba.argmax(1)
    rows = []
    for t in THRESHOLD_GRID:
        m = top >= t
        rows.append({
            "threshold": t, "coverage": float(m.mean()), "n_answered": int(m.sum()),
            "accuracy_answered": float((pred[m] == y[m]).mean()) if m.any() else float("nan"),
            "macro_f1_answered": float(f1_score(y[m], pred[m], labels=list(range(n_classes)),
                                                average="macro", zero_division=0)) if m.any() else float("nan"),
        })
    return rows


def choose_threshold(rows):
    ok = [r for r in rows if r["accuracy_answered"] >= TARGET_ACC and r["coverage"] >= MIN_COVERAGE]
    if ok:
        return min(ok, key=lambda r: r["threshold"]), True
    cand = [r for r in rows if r["coverage"] >= MIN_COVERAGE] or rows
    return max(cand, key=lambda r: (round(r["accuracy_answered"], 6), -r["threshold"])), False


def print_threshold_table(rows, chosen=None):
    print(f"  {'threshold':>9s} {'answers':>8s} {'accuracy when it answers':>26s} {'macro F1 (answered)':>20s}")
    for r in rows:
        tag = ""
        if chosen is not None and r["threshold"] == chosen["threshold"]:
            tag = "  <- proposed"
        if r["threshold"] == PLACEHOLDER_THRESHOLD:
            tag += "  (your current placeholder)"
        print(f"  {r['threshold']:9.2f} {100 * r['coverage']:7.1f}% {r['accuracy_answered']:26.3f} "
              f"{r['macro_f1_answered']:20.3f}{tag}")


def get_pyplot():
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        return plt
    except ImportError:
        print("(matplotlib not installed: skipping plots)")
        return None


def save_calibration_plot(path, cal, rows, title):
    plt = get_pyplot()
    if plt is None:
        return
    fig, ax = plt.subplots(1, 2, figsize=(11, 4.2))
    conf = [b["mean_confidence"] for b in cal["bins"]]
    acc = [b["accuracy"] for b in cal["bins"]]
    ax[0].plot([0.2, 1], [0.2, 1], "--", color="gray", label="perfect calibration")
    ax[0].plot(conf, acc, "o-", label="model")
    ax[0].set_xlabel("stated confidence (top probability)")
    ax[0].set_ylabel("actual accuracy")
    ax[0].set_title(f"Reliability: {title}")
    ax[0].legend()
    ts = [r["threshold"] for r in rows]
    ax[1].plot(ts, [r["coverage"] for r in rows], "o-", label="share of samples answered")
    ax[1].plot(ts, [r["accuracy_answered"] for r in rows], "s-", label="accuracy when answered")
    ax[1].set_xlabel("'uncertain below' threshold")
    ax[1].set_title("Threshold trade-off")
    ax[1].legend()
    fig.tight_layout()
    fig.savefig(path, dpi=130)
    plt.close(fig)


def bootstrap_f1_diff(y, pred_a, pred_b, n_classes, n_boot=1000):
    """Macro-F1(a) - Macro-F1(b) with a 95% interval from resampling test patients."""
    rng = np.random.default_rng(SEED)
    labels = list(range(n_classes))
    diffs = []
    for _ in range(n_boot):
        i = rng.integers(0, len(y), len(y))
        diffs.append(f1_score(y[i], pred_a[i], labels=labels, average="macro", zero_division=0)
                     - f1_score(y[i], pred_b[i], labels=labels, average="macro", zero_division=0))
    return float(np.mean(diffs)), float(np.percentile(diffs, 2.5)), float(np.percentile(diffs, 97.5))


# ============================ replicates (reproducibility) =========================
def replicate_pairs(df, y, io, ir, pred_o, pred_r):
    """One row per replicate: label/prediction of the original and of the repeat of the same tumour."""
    pat, inst = df["patient"].to_numpy(), df["instrument"].to_numpy()
    pos = {p: i for i, p in enumerate(pat[io])}
    rows = []
    for j, r in enumerate(ir):
        i = pos.get(pat[r])
        if i is None:
            continue
        rows.append({"patient": pat[r], "label_o": y[io[i]], "label_r": y[r], "pred_o": pred_o[i],
                     "pred_r": pred_r[j], "inst_o": inst[io[i]], "inst_r": inst[r]})
    return pd.DataFrame(rows)


def print_replicates(p, title):
    print(f"\n{title}")
    if len(p) == 0:
        print("  no replicate pairs in this set")
        return {}
    out = {"n_pairs": int(len(p))}
    groups = {"all pairs": np.ones(len(p), bool),
              "same instrument": (p["inst_o"] == p["inst_r"]).to_numpy(),
              "different instruments": (p["inst_o"] != p["inst_r"]).to_numpy()}
    print(f"  {'pairs':24s} {'n':>4s} {'PAM50 labels agree':>19s} {'model predictions agree':>25s} "
          f"{'model = label (repeat)':>23s}")
    for name, m in groups.items():
        if not m.any():
            continue
        q = p[m]
        la, pa = (q["label_o"] == q["label_r"]).mean(), (q["pred_o"] == q["pred_r"]).mean()
        ma = (q["pred_r"] == q["label_r"]).mean()
        print(f"  {name:24s} {len(q):4d} {100 * la:18.1f}% {100 * pa:24.1f}% {100 * ma:22.1f}%")
        out[name] = {"n": int(len(q)), "label_agreement": float(la), "prediction_agreement": float(pa),
                     "model_matches_repeat_label": float(ma)}
    print("  Meaning: 'PAM50 labels agree' is how often the ALGORITHM gives the same subtype to two "
          "measurements of one tumour.")
    print("  It shows how many tumours sit near a subtype boundary (the label is a function of the 50 values, "
          "so this is not a hard cap on agreement). 'Model predictions agree' is the model's own reproducibility.")
    return out


# ============================ applicability domain =================================
def fit_domain(X, y, n_classes):
    """Class means + pooled within-class precision matrix (Ledoit-Wolf shrinkage)."""
    X = np.asarray(X, float)
    mu = np.vstack([X[y == k].mean(axis=0) for k in range(n_classes)])
    lw = LedoitWolf(assume_centered=True).fit(X - mu[y])
    return {"mu": mu, "prec": lw.precision_}


def domain_d2(dom, X):
    """Squared Mahalanobis distance from each sample to the NEAREST subtype centre."""
    X = np.asarray(X, float)
    d = [np.einsum("ij,jk,ik->i", X - m, dom["prec"], X - m) for m in dom["mu"]]
    return np.min(d, axis=0)


# ================================ explainability ===================================
def shap_report(model, X, classes, outdir):
    """Exact tree-SHAP from XGBoost. Per subtype and gene: mean |contribution| (importance) and the
    direction (+: higher expression pushes toward that subtype, -: pushes away)."""
    K = len(classes)
    dm = xgboost.DMatrix(X.to_numpy(), feature_names=list(X.columns))
    contrib = model.get_booster().predict(dm, pred_contribs=True)
    if contrib.ndim == 2:
        contrib = contrib.reshape(len(X), K, -1)
    contrib = contrib[:, :, :-1]                              # drop the bias column
    mean_abs = np.abs(contrib).mean(axis=0)                   # K x genes
    rows = []
    for k, c in enumerate(classes):
        for j, g in enumerate(X.columns):
            col = X.iloc[:, j].to_numpy()
            s = contrib[:, k, j]
            corr = float(np.corrcoef(col, s)[0, 1]) if col.std() > 0 and s.std() > 0 else 0.0
            rows.append({"subtype": c, "gene": g, "mean_abs_shap": float(mean_abs[k, j]), "direction_corr": corr})
    table = pd.DataFrame(rows)
    table.to_csv(os.path.join(outdir, "shap_importance.csv"), index=False)
    print("Most influential genes per subtype (mean |SHAP|; sign = direction of the effect of HIGH expression):")
    for c in classes:
        t = table[table["subtype"] == c].sort_values("mean_abs_shap", ascending=False).head(6)
        print(f"  {c:7s}: " + "  ".join(f"{r.gene}({'+' if r.direction_corr >= 0 else '-'})" for r in t.itertuples()))
    overall = table.groupby("gene")["mean_abs_shap"].sum().sort_values(ascending=False)
    print("Overall top 10 genes: " + ", ".join(overall.index[:10]))
    plt = get_pyplot()
    if plt is not None:
        top = overall.index[:20]
        mat = table.pivot(index="gene", columns="subtype", values="mean_abs_shap").loc[top, classes]
        fig, ax = plt.subplots(figsize=(6, 7))
        im = ax.imshow(mat.to_numpy(), aspect="auto", cmap="viridis")
        ax.set_xticks(range(K))
        ax.set_xticklabels(classes)
        ax.set_yticks(range(len(top)))
        ax.set_yticklabels(top)
        ax.set_title("Mean |SHAP| (top 20 genes)")
        fig.colorbar(im)
        fig.tight_layout()
        fig.savefig(os.path.join(outdir, "shap_importance.png"), dpi=130)
        plt.close(fig)
    return table


# ===================================== stages ======================================
def stage_cv(args, X, df, y, classes, idx, outdir):
    K = len(classes)
    io, ir = idx["dev_o"], idx["dev_r"]
    Xd, yd = X.iloc[io], y[io]
    inst_o = df["instrument"].to_numpy()[io]
    print(f"\nDevelopment set: {len(io)} patients (+ {len(ir)} replicate samples kept for the reproducibility check).")
    print("The TEST set is not used in this stage.")

    # ---------------------------------------------------------------- 1. tuning
    header("STEP 1: tune XGBoost and logistic regression (patient-level 5-fold CV, scored by macro F1)")
    folds = list(StratifiedKFold(n_splits=CV_FOLDS, shuffle=True, random_state=SEED).split(np.zeros(len(io)), yd))
    t0 = time.time()
    search = RandomizedSearchCV(make_xgb(), PARAM_DIST, n_iter=args.n_iter, scoring="f1_macro", cv=folds,
                                random_state=SEED, n_jobs=1, refit=True, verbose=1)
    search.fit(Xd, yd)
    print(f"XGBoost search finished in {(time.time() - t0) / 60:.1f} min. "
          f"Best cross-validated macro F1: {search.best_score_:.3f}")
    best = {k: (v.item() if isinstance(v, np.generic) else v) for k, v in search.best_params_.items()}
    print("Best XGBoost settings:", best)
    res = pd.DataFrame(search.cv_results_).sort_values("rank_test_score").head(5)
    print("Top 5 settings (mean macro F1 +/- std across folds):")
    for _, r in res.iterrows():
        print(f"  {r['mean_test_score']:.3f} +/- {r['std_test_score']:.3f}  rank {int(r['rank_test_score'])}")
    print("(If the top settings differ by less than their std, the choice among them is mostly luck.)")
    lr_search = GridSearchCV(make_lr(), {"logisticregression__C": LR_C_GRID}, scoring="f1_macro",
                             cv=folds, n_jobs=1).fit(Xd, yd)
    lr_C = float(lr_search.best_params_["logisticregression__C"])
    print(f"Logistic regression: best C = {lr_C:g} (macro F1 {lr_search.best_score_:.3f}); "
          "tuned the same way, so the comparison is fair.")
    xgb_full = search.best_estimator_          # refit on all development patients

    # ---------------------------------------------------------------- 2. comparison
    header("STEP 2: XGBoost vs baselines, same out-of-fold evaluation (development patients)")
    models = {"XGBoost (tuned)": make_xgb(**best)}
    models.update(make_baselines(lr_C))
    summaries, oof = {}, {}
    for name, model in models.items():
        want = name.startswith("XGBoost")
        po, pr_, prr = oof_predict(model, X, y, df, io, ir, K, want)
        summaries[name] = summarize(yd, po, K)
        oof[name] = (po, pr_, prr)
    print_comparison(summaries, classes)
    print("\nNote: XGBoost's and logistic regression's settings were chosen on these same patients, so their "
          "numbers are slightly optimistic. The one-time test comparison in 'final' is the fair one.")
    pred_o, proba_o, pred_r = oof["XGBoost (tuned)"]
    print_detail("XGBoost (tuned), out-of-fold", summaries["XGBoost (tuned)"], classes)

    # ---------------------------------------------------------------- 3. sanity control
    header("STEP 3: sanity control - can the pipeline 'learn' shuffled labels? (it must not)")
    perm = np.random.default_rng(SEED).permutation(yd)
    pp, _, _ = oof_predict(make_xgb(**best), X, y, df, io, ir, K, False, y_override=perm)
    s_perm = summarize(perm, pp, K)
    print(f"Macro F1 with labels shuffled among patients: {s_perm['macro_f1']:.3f} "
          f"(chance level is about 0.20; real labels gave {summaries['XGBoost (tuned)']['macro_f1']:.3f}).")
    print("If the shuffled score were high, something would be leaking information.")

    # ---------------------------------------------------------------- 4. calibration
    header("STEP 4: are the probabilities trustworthy? (XGBoost, out-of-fold)")
    cal = calibration_report(yd, proba_o, K)
    print_calibration(cal, "Calibration (out-of-fold, development patients)")
    T = fit_temperature(yd, proba_o)
    cal_T = calibration_report(yd, apply_temperature(proba_o, T), K)
    print(f"\nTemperature scaling (a one-number correction): T = {T:.2f} "
          f"({'softens over-confident' if T > 1 else 'sharpens under-confident'} probabilities).")
    if T <= 0.31 or T >= 4.99:
        print("  WARNING: T reached the edge of the allowed range (0.3 to 5), so it is NOT a reliable estimate. "
              "Do not use it; we will look at the reliability table instead.")
    print(f"  log loss {cal['log_loss']:.4f} -> {cal_T['log_loss']:.4f} | ECE {cal['ece']:.4f} -> {cal_T['ece']:.4f} "
          "(fitted on these same predictions, so slightly flattering).")
    rows = threshold_table(yd, proba_o, K)
    chosen, met = choose_threshold(rows)
    print(f"\nRule (fixed in advance): lowest threshold with accuracy >= {TARGET_ACC:.2f} on the samples "
          f"it answers, while answering >= {100 * MIN_COVERAGE:.0f}% of samples.")
    print_threshold_table(rows, chosen)
    if met:
        print(f"\nProposed 'uncertain below' = {chosen['threshold']:.2f}: the model answers "
              f"{100 * chosen['coverage']:.1f}% of patients and is right {100 * chosen['accuracy_answered']:.1f}% "
              "of the time when it answers.")
    else:
        print(f"\nNo threshold met the rule. Fallback = {chosen['threshold']:.2f} (best accuracy while answering "
              f">= {100 * MIN_COVERAGE:.0f}%). The target accuracy is NOT reached; discuss this before using it.")
    save_calibration_plot(os.path.join(outdir, "reliability_cv.png"), cal, rows, "XGBoost, out-of-fold")

    # ---------------------------------------------------------------- 5. replicates
    header("STEP 5: reproducibility - the same tumour measured twice (development pairs)")
    pairs = replicate_pairs(df, y, io, ir, pred_o, pred_r)
    rep_stats = print_replicates(pairs, "Replicate pairs (model predictions are out-of-fold):")
    if len(pairs):
        dis = pairs[pairs["label_o"] != pairs["label_r"]]
        print(f"  Pairs where the algorithm itself disagrees: {len(dis)}; kinds: "
              f"{dict(Counter('/'.join(sorted((classes[a], classes[b]))) for a, b in zip(dis['label_o'], dis['label_r'])))}")

    # ---------------------------------------------------------------- 6. platform transfer
    header("STEP 6: platform transfer - train on the main instrument only, test on the other")
    counts = Counter(inst_o)
    major = counts.most_common(1)[0][0]
    transfer = {}
    for other, n in counts.items():
        if other == major or n < 30:
            continue
        tr, te = np.where(inst_o == major)[0], np.where(inst_o == other)[0]
        m = make_xgb(**best).fit(Xd.iloc[tr], yd[tr])
        s_tr = summarize(yd[te], m.predict(Xd.iloc[te]), K)
        s_mix = summarize(yd[te], pred_o[te], K)
        transfer[other] = {"trained_on_main_only": s_tr, "trained_on_all_out_of_fold": s_mix}
        print_comparison({f"trained on {major} only -> {other} (n={len(te)})": s_tr,
                          f"trained on all (out-of-fold), same {other} patients": s_mix}, classes)
    if not transfer:
        print("Only one instrument with enough development patients; nothing to compare.")
    else:
        print("Small groups (especially Normal) make these numbers rough. Differences could also reflect "
              "time (the instruments were used in different periods), not only the machine.")

    # ---------------------------------------------------------------- 7. applicability domain
    header("STEP 7: applicability domain - does a new sample look like the data the model learned from?")
    d2_oof = np.empty(len(io))
    for tr, va in StratifiedKFold(n_splits=CV_FOLDS, shuffle=True, random_state=SEED + 1).split(np.zeros(len(io)), yd):
        d2_oof[va] = domain_d2(fit_domain(Xd.iloc[tr], yd[tr], K), Xd.iloc[va])
    d2_thr = float(np.percentile(d2_oof, DOMAIN_PERCENTILE))
    flagged = d2_oof > d2_thr
    print(f"Distance = how far a sample is from the nearest subtype centre, in units that account for gene "
          f"correlations (Mahalanobis).\nLimit = {DOMAIN_PERCENTILE}th percentile of out-of-fold distances = {d2_thr:.1f} "
          f"(so about {100 - DOMAIN_PERCENTILE}% of normal samples are flagged by design).")
    acc_in = float((pred_o[~flagged] == yd[~flagged]).mean())
    acc_out = float((pred_o[flagged] == yd[flagged]).mean()) if flagged.any() else float("nan")
    print(f"Model accuracy on in-domain patients: {acc_in:.3f} | on flagged patients: {acc_out:.3f} (n={int(flagged.sum())})")
    if len(set(inst_o)) > 1:
        for inst in sorted(set(inst_o)):
            print(f"  flagged share among {inst} patients: {100 * flagged[inst_o == inst].mean():.1f}%")
    dom_all = fit_domain(Xd, yd, K)
    fp = np.clip(np.power(2.0, Xd.to_numpy()) - 0.1, 0, None)          # back to raw FPKM
    stress = {"raw FPKM (not logged)": fp, "log2(FPKM + 1) instead of log2(FPKM + 0.1)": np.log2(fp + 1.0)}
    print("Stress test: what if a user gives the WRONG scale? (development patients, converted)")
    stress_res = {}
    for name, M in stress.items():
        Mdf = pd.DataFrame(M, columns=Xd.columns)
        fl = domain_d2(dom_all, Mdf) > d2_thr
        acc_w = float((xgb_full.predict(Mdf) == yd).mean())
        stress_res[name] = {"flagged": float(fl.mean()), "accuracy_if_used_anyway": acc_w}
        print(f"  {name:46s} flagged {100 * fl.mean():5.1f}% | accuracy if used anyway {acc_w:.3f}")
    print("Any scale that is NOT flagged 100% of the time must be prevented by clear instructions in the app.")

    # ---------------------------------------------------------------- 8. explainability
    header("STEP 8: explainability - which genes drive each prediction? (SHAP, model fitted on all development patients)")
    shap_report(xgb_full, Xd, classes, outdir)
    print("Check these against known biology together (e.g. ESR1/PGR/FOXA1 for luminal, ERBB2/GRB7 for HER2-enriched, "
          "KRT5/KRT14/KRT17/FOXC1 for basal-like, proliferation genes for LumB). Full table: shap_importance.csv")

    save_json(os.path.join(outdir, "cv_results.json"), {
        "best_params": best, "lr_C": lr_C, "search_best_macro_f1": search.best_score_, "n_iter": args.n_iter,
        "oof_summaries": summaries, "shuffled_label_macro_f1": s_perm["macro_f1"], "calibration": cal,
        "temperature": T, "calibration_after_temperature": cal_T, "threshold_table": rows,
        "chosen_threshold": chosen["threshold"], "threshold_rule_met": met,
        "rule": {"target_accuracy": TARGET_ACC, "min_coverage": MIN_COVERAGE},
        "replicates_dev": rep_stats, "platform_transfer": transfer,
        "domain": {"d2_threshold": d2_thr, "percentile": DOMAIN_PERCENTILE, "accuracy_in": acc_in,
                   "accuracy_flagged": acc_out, "stress_tests": stress_res},
        "seed": SEED, "classes": list(classes)})
    print(f"\nSaved in {outdir}/: cv_results.json, split.csv, shap_importance.csv/.png, reliability_cv.png, cv_report.txt")
    print("NEXT: paste this report to me. Do NOT run 'final' until we have talked it through.")


def stage_final(args, X, df, y, classes, idx, outdir, bundle_dir):
    K = len(classes)
    cv_path = os.path.join(outdir, "cv_results.json")
    if not os.path.exists(cv_path):
        raise SystemExit("Run 'python train.py cv' first (cv_results.json not found).")
    cvres = json.load(open(cv_path, encoding="utf-8"))
    assert cvres["classes"] == list(classes), "class order changed since the cv stage"
    lock = os.path.join(outdir, "TEST_SET_USED.txt")
    n_prev = count_test_looks(outdir)          # (a refusal for n_prev > 0 happens earlier, in main)
    best, lr_C = cvres["best_params"], float(cvres["lr_C"])
    thr, T, d2_thr = float(cvres["chosen_threshold"]), float(cvres["temperature"]), float(cvres["domain"]["d2_threshold"])

    io, ir, to, tr_ = idx["dev_o"], idx["dev_r"], idx["test_o"], idx["test_r"]
    Xd, yd, Xt, yt = X.iloc[io], y[io], X.iloc[to], y[to]
    te_df = df.iloc[to].reset_index(drop=True)

    header("SPLIT SIZES (patients; one sample per patient)")
    c_d, c_t = Counter(classes[i] for i in yd), Counter(classes[i] for i in yt)
    print(f"Development (training): {len(yd)} patients | Test: {len(yt)} patients | replicate samples: "
          f"{len(ir)} development, {len(tr_)} test")
    print(f"{'subtype':10s} {'dev':>7s} {'test':>6s}")
    for c in classes:
        print(f"{c:10s} {c_d[c]:7d} {c_t[c]:6d}")
    if n_prev:
        print(f"\n!!! WARNING: the test set has now been evaluated {n_prev + 1} times. Any model change made "
              "after an earlier look is NOT validated by this test set; treat the numbers as optimistic. !!!")

    header("FINAL FIT on all development patients, then ONE look at the test set")
    xgb_model = make_xgb(**best).fit(Xd, yd)
    fitted = {"XGBoost (tuned)": xgb_model}
    for name, m in make_baselines(lr_C).items():
        fitted[name] = clone(m).fit(Xd, yd)
    preds = {name: np.asarray(m.predict(Xt)) for name, m in fitted.items()}
    summaries = {name: summarize(yt, p, K) for name, p in preds.items()}
    print_comparison(summaries, classes)
    print_detail("XGBoost (tuned), TEST", summaries["XGBoost (tuned)"], classes)

    header("XGBoost vs baselines: is the difference real? (macro F1, 95% interval from 1000 resamples)")
    verdicts = {}
    for name in fitted:
        if name.startswith("XGBoost"):
            continue
        d, lo, hi = bootstrap_f1_diff(yt, preds["XGBoost (tuned)"], preds[name], K)
        verdict = ("XGBoost clearly better" if lo > 0 else
                   "baseline clearly better" if hi < 0 else "NO clear difference")
        verdicts[name] = {"diff": d, "lo": lo, "hi": hi, "verdict": verdict}
        print(f"  XGBoost minus {name:44s}: {d:+.3f}  [{lo:+.3f}, {hi:+.3f}]  -> {verdict}")

    header("CALIBRATION and 'uncertain' threshold on the TEST set")
    proba = normalise(xgb_model.predict_proba(Xt))
    cal = calibration_report(yt, proba, K)
    print_calibration(cal, "Calibration (test, raw model probabilities = what the app will see)")
    cal_T = calibration_report(yt, apply_temperature(proba, T), K)
    print(f"\nWith temperature scaling (T = {T:.2f}, fitted on development data only): "
          f"log loss {cal['log_loss']:.4f} -> {cal_T['log_loss']:.4f} | ECE {cal['ece']:.4f} -> {cal_T['ece']:.4f}")
    print("(Not applied to the exported model; whether to apply it is a decision for us to take together.)")
    top, pred = proba.max(1), proba.argmax(1)
    m = top >= thr
    acc_ans = float((pred[m] == yt[m]).mean()) if m.any() else float("nan")
    print(f"\nThreshold {thr:.2f} (chosen on development data before looking at test): the model answers "
          f"{100 * m.mean():.1f}% of test patients and is right {100 * acc_ans:.1f}% of the time when it answers.")
    print(f"Placeholder {PLACEHOLDER_THRESHOLD:.2f} would answer {100 * (top >= PLACEHOLDER_THRESHOLD).mean():.1f}%.")
    save_calibration_plot(os.path.join(outdir, "reliability_test.png"), cal, threshold_table(yt, proba, K),
                          "XGBoost, test")

    header("APPLICABILITY DOMAIN on the TEST set")
    dom = fit_domain(Xd, yd, K)
    d2_t = domain_d2(dom, Xt)
    fl = d2_t > d2_thr
    acc_in = float((pred[~fl] == yt[~fl]).mean())
    acc_out = float((pred[fl] == yt[fl]).mean()) if fl.any() else float("nan")
    print(f"Flagged as unusual (limit {d2_thr:.1f} from development data): {int(fl.sum())} of {len(fl)} "
          f"({100 * fl.mean():.1f}%; about {100 - DOMAIN_PERCENTILE}% expected).")
    print(f"Accuracy in-domain {acc_in:.3f} | flagged {acc_out:.3f}")

    insts = sorted(set(te_df["instrument"]))
    header("BY SEQUENCING INSTRUMENT (test, XGBoost)")
    by_inst = {}
    if len(insts) < 2:
        print(f"Only one instrument in the test set ({insts[0]}).")
    for inst in insts if len(insts) > 1 else []:
        mi = (te_df["instrument"] == inst).to_numpy()
        s = summarize(yt[mi], pred[mi], K)
        by_inst[inst] = s
        print(f"  {inst:14s} n={s['n']:4d} accuracy {s['accuracy']:.3f} macro F1 {s['macro_f1']:.3f} "
              "recall " + " ".join(f"{c}={r:.2f}" for c, r in zip(classes, s["recall"])))

    header("REPRODUCIBILITY on test replicate pairs")
    pred_r = np.asarray(xgb_model.predict(X.iloc[tr_])) if len(tr_) else np.array([], int)
    pairs = replicate_pairs(df, y, to, tr_, pred, pred_r)
    rep_stats = print_replicates(pairs, "Test replicate pairs:")

    # ---------- export the bundle (contract with the web app) ----------
    header(f"EXPORT: {bundle_dir}/ (XGBoost comparison model)")
    os.makedirs(bundle_dir, exist_ok=True)
    xgb_model.get_booster().save_model(os.path.join(bundle_dir, "model.json"))   # JSON only: no pickle, no joblib
    s = summaries["XGBoost (tuned)"]
    meta = {
        "classes": list(classes),
        "genes": list(PAM50),
        "input_scale": INPUT_SCALE,
        "uncertain_below": thr,
        "version": VERSION,
        "trained_on": f"GSE96058 (SCAN-B; {', '.join(sorted(set(df['instrument'])))}), "
                      f"trained {datetime.date.today().isoformat()}",
        "metrics": {"macro_f1": round(s["macro_f1"], 4),
                    "balanced_accuracy": round(s["balanced_accuracy"], 4),
                    "per_subtype_recall": {c: round(r, 4) for c, r in zip(classes, s["recall"])}},
        "n_train": int(len(yd)),
        "n_test": int(len(yt)),
        "label_note": LABEL_NOTE,
    }
    save_json(os.path.join(bundle_dir, "meta.json"), meta)
    # Extra OPTIONAL file (the app may ignore it; meta.json above follows the agreed contract exactly):
    save_json(os.path.join(bundle_dir, "applicability.json"), {
        "purpose": "Flag inputs that look unlike the training data. d2 = min over subtypes of "
                   "(x-mean)' * precision * (x-mean); if d2 > d2_threshold the sample is unusual.",
        "floor": LOG2_0_1, "genes": list(PAM50), "classes": list(classes),
        "class_means": dom["mu"], "precision": dom["prec"], "d2_threshold": d2_thr,
        "rule": "Values below 'floor' are impossible on the log2(FPKM+0.1) scale: reject as wrong scale."})

    # round-trip check: reload model.json with plain xgboost and compare to the in-memory model
    booster2 = xgboost.Booster()
    booster2.load_model(os.path.join(bundle_dir, "model.json"))
    p2 = booster2.predict(xgboost.DMatrix(Xt.to_numpy(), feature_names=list(PAM50)))
    diff = float(np.abs(p2 - proba).max())
    print(f"Reloaded model.json vs in-memory model, largest probability difference: {diff:.2e}")
    assert diff < 1e-5, "exported model does not reproduce the training-session predictions!"
    out = pd.DataFrame({"sample": te_df["sample"], "patient": te_df["patient"],
                        "true": [classes[i] for i in yt], "predicted": [classes[i] for i in pred],
                        "domain_d2": d2_t, "outside_domain": fl})
    for j, c in enumerate(classes):
        out[f"p_{c}"] = proba[:, j]
    out = pd.concat([out, Xt.reset_index(drop=True)], axis=1)      # keep the 50 inputs, for check_bundle.py
    out.to_csv(os.path.join(outdir, "test_predictions_xgboost.csv"), index=False)
    save_json(os.path.join(outdir, "final_results.json"), {
        "test_summaries": summaries, "bootstrap_vs_baselines": verdicts, "calibration_test": cal,
        "calibration_test_after_temperature": cal_T, "temperature": T,
        "threshold": thr, "threshold_coverage_test": float(m.mean()), "threshold_accuracy_test": acc_ans,
        "domain_flagged_test": float(fl.mean()), "by_instrument": by_inst, "replicates_test": rep_stats,
        "test_evaluations_including_this_one": n_prev + 1,
        "n_dev_patients": int(len(yd)), "n_test_patients": int(len(yt)),
        "versions": {"python": sys.version.split()[0], "numpy": np.__version__, "pandas": pd.__version__,
                     "sklearn": sklearn.__version__, "xgboost": xgboost.__version__}})
    with open(lock, "a", encoding="utf-8") as fh:
        fh.write(f"{datetime.datetime.now().isoformat(timespec='seconds')} macroF1={s['macro_f1']:.4f}\n")
    print(f"Saved: {bundle_dir}/model.json, meta.json, applicability.json; {outdir}/test_predictions_xgboost.csv, "
          "final_results.json")
    print("NOTE: this XGBoost bundle is the COMPARISON model. The shipped model is exported by "
          "'python train.py export-lr' (logistic regression).")
    print("NEXT: paste this report to me.")


# ============================ logistic regression (shipped) ========================
def lr_to_dict(model, classes, genes):
    """Plain-numbers description of the fitted pipeline StandardScaler -> LogisticRegression."""
    scaler, lr = model.named_steps["standardscaler"], model.named_steps["logisticregression"]
    assert list(lr.classes_) == list(range(len(classes))), "class order mismatch"
    assert lr.coef_.shape == (len(classes), len(genes))
    return {
        "model_type": "logistic_regression",
        "classes": list(classes),                       # order of the probability columns
        "genes": list(genes),                           # order of the 50 input columns
        "coef": lr.coef_.tolist(),                      # 5 x 50, applies to the SCALED input
        "intercept": lr.intercept_.tolist(),            # 5
        "mean": scaler.mean_.tolist(),                  # 50, per-gene mean of the development patients
        "scale": scaler.scale_.tolist(),                # 50, per-gene standard deviation
        "how_to_predict": "z = (x - mean) / scale ; logits = coef @ z + intercept ; "
                          "probabilities = softmax(logits)",
    }


def lr_numpy_proba(d, X):
    """The prediction rule using only numpy and the numbers in model.json."""
    z = (np.asarray(X, float) - np.asarray(d["mean"])) / np.asarray(d["scale"])
    logits = z @ np.asarray(d["coef"]).T + np.asarray(d["intercept"])
    logits = logits - logits.max(axis=1, keepdims=True)
    e = np.exp(logits)
    return e / e.sum(axis=1, keepdims=True)


def stage_export_lr(args, X, df, y, classes, idx, outdir, bundle_dir):
    """Refit logistic regression on the development patients with the C chosen in 'cv' (nothing is
    re-tuned), choose its 'uncertain' threshold from DEVELOPMENT cross-validation, score the test
    set (already used once before) and export the plain-JSON bundle."""
    K = len(classes)
    cv_path = os.path.join(outdir, "cv_results.json")
    if not os.path.exists(cv_path):
        raise SystemExit("Run 'python train.py cv' first (cv_results.json not found).")
    cvres = json.load(open(cv_path, encoding="utf-8"))
    assert cvres["classes"] == list(classes), "class order changed since the cv stage"
    lr_C, d2_thr = float(cvres["lr_C"]), float(cvres["domain"]["d2_threshold"])
    n_prev = count_test_looks(outdir)
    io, ir, to, tr_ = idx["dev_o"], idx["dev_r"], idx["test_o"], idx["test_r"]
    Xd, yd, Xt, yt = X.iloc[io], y[io], X.iloc[to], y[to]
    te_df = df.iloc[to].reset_index(drop=True)

    header("DECISION: the shipped model is LOGISTIC REGRESSION")
    oofs = cvres.get("oof_summaries", {})
    f_x = next((v["macro_f1"] for k, v in oofs.items() if k.startswith("XGBoost")), None)
    f_l = next((v["macro_f1"] for k, v in oofs.items() if k.startswith("Logistic")), None)
    if f_x is not None and f_l is not None:
        print(f"Development cross-validation macro F1: XGBoost {f_x:.3f}, logistic regression {f_l:.3f}.")
    print("Why: the two models perform the same within noise (see the bootstrap line below). With equal accuracy the "
          "simpler model wins: it is just 5 x 50 weights, readable, needs no machine-learning library to run, "
          "and each gene's effect can be read directly.")
    if n_prev:
        print(f"TEST SET STATUS: the test set was already evaluated {n_prev} time(s) in 'final', where logistic "
              "regression was scored as a comparison model. It is looked at again below only to report THIS model's "
              "numbers. Nothing (C, threshold, calibration) is tuned on it, so the numbers are honest but they are "
              "not a fresh, untouched estimate: the model was chosen after the test set had been seen.")
    else:
        print("TEST SET STATUS: 'final' has not been run, so this is the first time the test set is used.")
    print(f"Regularisation strength C = {lr_C:g} was chosen by cross-validation in the 'cv' stage (not re-tuned).")

    # ------------------------------------------------ development-only decisions
    header("STEP 1: threshold and calibration from DEVELOPMENT cross-validation only")
    po, proba_o, _ = oof_predict(make_lr(lr_C), X, y, df, io, ir, K, True)
    s_dev = summarize(yd, po, K)
    print_comparison({f"Logistic regression, out-of-fold (n={len(yd)})": s_dev}, classes)
    cal_dev = calibration_report(yd, proba_o, K)
    print_calibration(cal_dev, "Calibration (out-of-fold, development patients)")
    T = fit_temperature(yd, proba_o)
    cal_dev_T = calibration_report(yd, apply_temperature(proba_o, T), K)
    print(f"\nTemperature scaling check (development only): T = {T:.2f}; log loss {cal_dev['log_loss']:.4f} -> "
          f"{cal_dev_T['log_loss']:.4f}, ECE {cal_dev['ece']:.4f} -> {cal_dev_T['ece']:.4f}. "
          "NOT applied: the app uses the model's raw probabilities.")
    if T <= 0.31 or T >= 4.99:
        print("  WARNING: T reached the edge of the allowed range (0.3 to 5): these probabilities are far from "
              "calibrated and T is not a reliable estimate. Read the reliability table above before trusting "
              "the probabilities.")
    elif abs(cal_dev["ece"]) > 0.05:
        print(f"  NOTE: ECE {cal_dev['ece']:.3f} is above 0.05, so the stated probabilities are not well calibrated "
              "(for balanced, regularised logistic regression this is usually under-confidence). "
              "The uncertain-threshold is still valid as a ranking cut-off, but do not read 0.8 as '80% right'.")
    rows = threshold_table(yd, proba_o, K)
    chosen, met = choose_threshold(rows)
    thr = float(chosen["threshold"])
    print(f"\nRule (fixed in advance, same as for XGBoost): lowest threshold with accuracy >= {TARGET_ACC:.2f} on the "
          f"samples it answers while answering >= {100 * MIN_COVERAGE:.0f}% of samples.")
    print_threshold_table(rows, chosen)
    if met:
        print(f"\n'uncertain_below' = {thr:.2f}: out-of-fold it answers {100 * chosen['coverage']:.1f}% of patients "
              f"and is right {100 * chosen['accuracy_answered']:.1f}% of the time when it answers.")
        if thr <= min(THRESHOLD_GRID) + 1e-9:
            print(f"  NOTE: the rule is already met at the LOWEST grid value ({thr:.2f}), so the 'uncertain' flag "
                  "would rarely trigger; the true cut-off could be lower. Discuss before shipping.")
    else:
        print(f"\nNo threshold met the rule. Fallback = {thr:.2f} (best accuracy while answering >= "
              f"{100 * MIN_COVERAGE:.0f}%). The target accuracy is NOT reached; discuss this before using it.")

    # ------------------------------------------------ final fit and the test report
    header("FINAL FIT on all development patients, then report on the (already used) test set")
    lr = make_lr(lr_C).fit(Xd, yd)
    pred = np.asarray(lr.predict(Xt))
    proba = normalise(lr.predict_proba(Xt))
    s = summarize(yt, pred, K)
    print_detail("Logistic regression, TEST", s, classes)
    fr_path = os.path.join(outdir, "final_results.json")
    first = json.load(open(fr_path, encoding="utf-8")) if os.path.exists(fr_path) else None
    prev_lr = None
    if first:
        for name, sm in first["test_summaries"].items():
            if name.startswith("Logistic regression"):
                prev_lr = sm
        xg = first["test_summaries"].get("XGBoost (tuned)")
        if prev_lr:
            same = abs(prev_lr["macro_f1"] - s["macro_f1"]) < 1e-9
            print(f"\nCheck against the first look: logistic regression macro F1 was {prev_lr['macro_f1']:.4f} in "
                  f"final_report.txt, now {s['macro_f1']:.4f} -> {'IDENTICAL (same refit, nothing changed)' if same else 'DIFFERENT: investigate before shipping'}.")
        if xg:
            print_comparison({"XGBoost (tuned), test, from first look": xg, "Logistic regression, test": s}, classes)
            vs = first.get("bootstrap_vs_baselines", {})
            for name, v in vs.items():
                if name.startswith("Logistic regression"):
                    print(f"XGBoost minus logistic regression (macro F1, from the first look): {v['diff']:+.3f} "
                          f"[{v['lo']:+.3f}, {v['hi']:+.3f}] -> {v['verdict']}")

    header("CALIBRATION and threshold on the test set (reported only; nothing is changed because of it)")
    cal = calibration_report(yt, proba, K)
    print_calibration(cal, "Calibration (test, raw model probabilities = what the app will see)")
    top, ptop = proba.max(1), proba.argmax(1)
    ans = top >= thr
    acc_ans = float((ptop[ans] == yt[ans]).mean()) if ans.any() else float("nan")
    print(f"\nThreshold {thr:.2f} (chosen on development data): answers {100 * ans.mean():.1f}% of test patients and "
          f"is right {100 * acc_ans:.1f}% of the time when it answers; {int((~ans).sum())} of {len(yt)} are 'uncertain'.")

    header("APPLICABILITY DOMAIN on the test set (unchanged: it depends on the genes, not on the model)")
    dom = fit_domain(Xd, yd, K)
    d2_t = domain_d2(dom, Xt)
    fl = d2_t > d2_thr
    print(f"Flagged as unusual: {int(fl.sum())} of {len(fl)} ({100 * fl.mean():.1f}%).")

    insts = sorted(set(te_df["instrument"]))
    header("BY SEQUENCING INSTRUMENT (test)")
    by_inst = {}
    for inst in insts if len(insts) > 1 else []:
        mi = (te_df["instrument"] == inst).to_numpy()
        si = summarize(yt[mi], pred[mi], K)
        by_inst[inst] = si
        print(f"  {inst:14s} n={si['n']:4d} accuracy {si['accuracy']:.3f} macro F1 {si['macro_f1']:.3f}")

    header("REPRODUCIBILITY on test replicate pairs")
    pred_r = np.asarray(lr.predict(X.iloc[tr_])) if len(tr_) else np.array([], int)
    pairs = replicate_pairs(df, y, to, tr_, pred, pred_r)
    rep_stats = print_replicates(pairs, "Test replicate pairs:")

    header("EXPLAINABILITY: what the weights say (standardised genes, so weights are comparable)")
    coef = lr.named_steps["logisticregression"].coef_
    crow = [{"subtype": c, "gene": g, "coef": float(coef[k, j])} for k, c in enumerate(classes) for j, g in enumerate(PAM50)]
    pd.DataFrame(crow).to_csv(os.path.join(outdir, "lr_coefficients.csv"), index=False)
    for k, c in enumerate(classes):
        order = np.argsort(-np.abs(coef[k]))[:6]
        print(f"  {c:7s}: " + "  ".join(f"{PAM50[j]}({'+' if coef[k, j] >= 0 else '-'}{abs(coef[k, j]):.2f})" for j in order))
    print("(+ = higher expression pushes toward that subtype, - = away. Check against known biology. "
          "Full table: lr_coefficients.csv)")

    # ------------------------------------------------ export
    header("EXPORT: model_bundle/ (logistic regression, plain JSON)")
    old_meta = os.path.join(bundle_dir, "meta.json")
    if os.path.exists(old_meta) and "model_type" not in json.load(open(old_meta, encoding="utf-8")):
        if os.path.exists(XGB_ARCHIVE):
            print(f"The previous XGBoost bundle is already kept in {XGB_ARCHIVE}/ ; it will be overwritten here.")
        else:
            shutil.copytree(bundle_dir, XGB_ARCHIVE)
            print(f"Previous XGBoost bundle copied to {XGB_ARCHIVE}/ (kept as the comparison model).")
    old_pred = os.path.join(outdir, "test_predictions.csv")
    if os.path.exists(old_pred) and not os.path.exists(os.path.join(outdir, "test_predictions_xgboost.csv")):
        os.replace(old_pred, os.path.join(outdir, "test_predictions_xgboost.csv"))
        print("outputs/test_predictions.csv (XGBoost) renamed to test_predictions_xgboost.csv")
    os.makedirs(bundle_dir, exist_ok=True)
    model_dict = lr_to_dict(lr, classes, PAM50)
    with open(os.path.join(bundle_dir, "model.json"), "w", encoding="utf-8") as fh:
        json.dump(model_dict, fh, indent=1)                 # repr() of a float round-trips exactly
    meta = {
        "classes": list(classes),
        "genes": list(PAM50),
        "input_scale": INPUT_SCALE,
        "uncertain_below": thr,
        "version": LR_VERSION,
        "trained_on": f"GSE96058 (SCAN-B; {', '.join(sorted(set(df['instrument'])))}), "
                      f"trained {datetime.date.today().isoformat()}; logistic regression chosen after the test set "
                      "had already been used once, so test metrics are not a fresh untouched estimate",
        "metrics": {"macro_f1": round(s["macro_f1"], 4),
                    "balanced_accuracy": round(s["balanced_accuracy"], 4),
                    "per_subtype_recall": {c: round(r, 4) for c, r in zip(classes, s["recall"])}},
        "n_train": int(len(yd)),
        "n_test": int(len(yt)),
        "label_note": LABEL_NOTE,
        "model_type": "logistic_regression",
    }
    save_json(os.path.join(bundle_dir, "meta.json"), meta)
    save_json(os.path.join(bundle_dir, "applicability.json"), {
        "purpose": "Flag inputs that look unlike the training data. d2 = min over subtypes of "
                   "(x-mean)' * precision * (x-mean); if d2 > d2_threshold the sample is unusual.",
        "floor": LOG2_0_1, "genes": list(PAM50), "classes": list(classes),
        "class_means": dom["mu"], "precision": dom["prec"], "d2_threshold": d2_thr,
        "rule": "Values below 'floor' are impossible on the log2(FPKM+0.1) scale: reject as wrong scale."})

    # round trip: reload model.json and predict with numpy only; must equal sklearn's predict_proba
    reloaded = json.load(open(os.path.join(bundle_dir, "model.json"), encoding="utf-8"))
    p_np = lr_numpy_proba(reloaded, Xt.to_numpy())
    diff = float(np.abs(p_np - lr.predict_proba(Xt)).max())
    diff_dev = float(np.abs(lr_numpy_proba(reloaded, Xd.to_numpy()) - lr.predict_proba(Xd)).max())
    same_class = int((p_np.argmax(1) == lr.predict_proba(Xt).argmax(1)).sum())
    print(f"numpy-only prediction from model.json vs scikit-learn predict_proba: largest difference "
          f"{diff:.2e} (test), {diff_dev:.2e} (development); same class on {same_class} of {len(yt)} test patients")
    assert diff < 1e-9 and diff_dev < 1e-9 and same_class == len(yt), "export does not reproduce scikit-learn!"
    assert (lr.predict(Xt) == lr.predict_proba(Xt).argmax(1)).all()

    out = pd.DataFrame({"sample": te_df["sample"], "patient": te_df["patient"],
                        "true": [classes[i] for i in yt], "predicted": [classes[i] for i in pred],
                        "domain_d2": d2_t, "outside_domain": fl})
    for j, c in enumerate(classes):
        out[f"p_{c}"] = proba[:, j]                      # scikit-learn's predict_proba, for check_bundle.py
    out = pd.concat([out, Xt.reset_index(drop=True)], axis=1)
    out.to_csv(os.path.join(outdir, "test_predictions.csv"), index=False)
    save_json(os.path.join(outdir, "final_results_lr.json"), {
        "model": "logistic_regression", "lr_C": lr_C, "test_summary": s, "oof_dev_summary": s_dev,
        "calibration_dev_oof": cal_dev, "calibration_test": cal, "threshold": thr, "threshold_rule_met": met,
        "threshold_table_dev": rows, "threshold_coverage_test": float(ans.mean()),
        "threshold_accuracy_test": acc_ans, "domain_flagged_test": float(fl.mean()),
        "by_instrument": by_inst, "replicates_test": rep_stats,
        "numpy_vs_sklearn_max_diff_test": diff, "test_looks_before_this": n_prev,
        "n_dev_patients": int(len(yd)), "n_test_patients": int(len(yt)),
        "versions": {"python": sys.version.split()[0], "numpy": np.__version__, "pandas": pd.__version__,
                     "sklearn": sklearn.__version__}})
    with open(os.path.join(outdir, "TEST_SET_USED.txt"), "a", encoding="utf-8") as fh:
        fh.write(f"export-lr {datetime.datetime.now().isoformat(timespec='seconds')} "
                 f"macroF1={s['macro_f1']:.4f} (report only; nothing tuned on the test set)\n")
    print(f"Saved: {bundle_dir}/model.json, meta.json, applicability.json; {outdir}/test_predictions.csv, "
          "final_results_lr.json, lr_coefficients.csv")
    print("NEXT: run  python check_bundle.py  and paste its output.")


# ======================================= main ======================================
def main():
    ap = argparse.ArgumentParser(description="PAM50 model training (see top of file)")
    ap.add_argument("stage", choices=["cv", "final", "export-lr"])
    ap.add_argument("--expr", help="expression CSV (genes in rows, samples in columns)")
    ap.add_argument("--meta", nargs="+", help="one or more GEO series_matrix files")
    ap.add_argument("--n-iter", type=int, default=DEFAULT_N_ITER, help="random-search settings to try")
    ap.add_argument("--outdir", default="outputs")
    ap.add_argument("--bundle-dir", default=None,
                    help="default: model_bundle for export-lr (the shipped model), "
                         f"{XGB_ARCHIVE} for final (the XGBoost comparison model)")
    ap.add_argument("--force", action="store_true", help="allow a second look at the test set")
    args = ap.parse_args()

    if not args.expr:
        found = sorted(glob.glob("*gene_expression*.csv") + glob.glob("*gene_expression*.csv.gz"))
        if len(found) != 1:
            raise SystemExit("Give --expr EXPRESSION.csv (could not find exactly one in this folder).")
        args.expr = found[0]
    if not args.meta:
        args.meta = sorted(glob.glob("*series_matrix*.txt") + glob.glob("*series_matrix*.txt.gz"))
        if not args.meta:
            raise SystemExit("Give --meta SERIES_MATRIX.txt [...] (none found in this folder).")

    os.makedirs(args.outdir, exist_ok=True)
    n_prev = count_test_looks(args.outdir)
    if args.stage == "final" and n_prev and not args.force:
        # refuse BEFORE opening any report file, so the first report is never overwritten
        raise SystemExit(f"The test set was already evaluated {n_prev} time(s) (see {args.outdir}/TEST_SET_USED.txt). "
                         "Looking again and then changing the model makes the test numbers optimistic. "
                         "If you really must, run again with --force; the new report will say so.")
    if args.bundle_dir is None:
        args.bundle_dir = XGB_ARCHIVE if args.stage == "final" else "model_bundle"
    if args.stage == "cv":
        report = "cv_report.txt"
    elif args.stage == "export-lr":
        report = "export_lr_report.txt"
    else:
        report = "final_report.txt" if n_prev == 0 else f"final_report_look{n_prev + 1}.txt"
    sys.stdout = Tee(os.path.join(args.outdir, report))
    np.random.seed(SEED)
    print(f"PAM50 training v2, stage '{args.stage}'   {datetime.datetime.now():%Y-%m-%d %H:%M}")
    print(f"Versions: python {sys.version.split()[0]}, numpy {np.__version__}, pandas {pd.__version__}, "
          f"scikit-learn {sklearn.__version__}, xgboost {xgboost.__version__}; seed {SEED}")
    print("LABEL NOTE:", LABEL_NOTE)
    print(f"Expression file: {args.expr}\nMetadata files : {args.meta}")

    try:
        X, df = build_dataset(args.expr, args.meta)
        le = LabelEncoder().fit(df["label"])
        classes = list(le.classes_)                  # order of the model's output columns
        y = le.transform(df["label"])
        idx = make_split(df, args.outdir)
        header("SPLIT (by patient, stratified by subtype)")
        print(f"Classes (model output order): {classes}")
        print(f"Development: {len(idx['dev_o'])} patients | Test: {len(idx['test_o'])} patients "
              "(held out; not touched until 'final')")
        if args.stage == "cv":
            stage_cv(args, X, df, y, classes, idx, args.outdir)
        elif args.stage == "final":
            stage_final(args, X, df, y, classes, idx, args.outdir, args.bundle_dir)
        else:
            stage_export_lr(args, X, df, y, classes, idx, args.outdir, args.bundle_dir)
    except SystemExit:
        raise
    except Exception:
        import traceback
        print("\n!!! THE SCRIPT STOPPED WITH AN ERROR !!!")
        print(traceback.format_exc())
        sys.exit(1)


if __name__ == "__main__":
    main()