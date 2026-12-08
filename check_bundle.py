"""
check_bundle.py -- proves that model_bundle/ works on its own, with NUMPY ONLY.

It loads ONLY  model_bundle/model.json  and  model_bundle/meta.json  (no training code, no pandas,
no scikit-learn, no xgboost, no pickle). The model is logistic regression, so prediction is:

    z      = (x - mean) / scale          # scale each gene the way the training data was scaled
    logits = coef @ z + intercept        # one score per subtype
    p      = softmax(logits)             # scores -> probabilities that add up to 1

The script
  1. validates meta.json and model.json against the agreed contract,
  2. predicts ONE sample (genes given by name, so their order cannot matter) and prints the class
     probabilities and which genes pushed the result: this is what the web app has to do,
  3. re-predicts all saved test patients and compares with scikit-learn's predict_proba from the
     training session (largest difference, and how many patients get the same class).

Usage (from the folder that contains model_bundle/ and outputs/):
  python check_bundle.py                                   # one-sample demo + reproduction check
  python check_bundle.py --sample-json my_sample.json      # your own sample: {"ESR1": 7.1, ...} (50 genes)
  python check_bundle.py --with-domain                     # also use the OPTIONAL applicability.json

Needs only: numpy.
"""
import argparse
import csv
import json
import math
import os
import sys

import numpy as np

REQUIRED_KEYS = ["classes", "genes", "input_scale", "uncertain_below", "version", "trained_on",
                 "metrics", "n_train", "n_test", "label_note", "model_type"]
FLOOR = math.log2(0.1)       # a zero FPKM becomes log2(0.1) = -3.3219 on the log2(FPKM+0.1) scale
TOLERANCE = 1e-9             # numpy vs scikit-learn: both are float64, so they should agree to ~1e-15


def load_bundle(folder):
    meta_path, model_path = os.path.join(folder, "meta.json"), os.path.join(folder, "model.json")
    for p in (meta_path, model_path):
        if not os.path.exists(p):
            raise SystemExit(f"missing file: {p}")
    with open(meta_path, encoding="utf-8") as fh:
        meta = json.load(fh)
    with open(model_path, encoding="utf-8") as fh:
        model = json.load(fh)
    missing = [k for k in REQUIRED_KEYS if k not in meta]
    if missing:
        raise SystemExit(f"meta.json is missing required keys: {missing}")
    extra = [k for k in meta if k not in REQUIRED_KEYS]
    if extra:
        print(f"note: meta.json has extra keys not in the contract: {extra}")
    if meta["model_type"] != "logistic_regression" or model.get("model_type") != "logistic_regression":
        raise SystemExit("this checker is for model_type 'logistic_regression' "
                         f"(meta: {meta['model_type']!r}, model.json: {model.get('model_type')!r})")
    genes, classes = meta["genes"], meta["classes"]
    assert len(genes) == 50 and len(set(genes)) == 50, "meta.genes must be 50 distinct genes"
    assert len(classes) == len(set(classes)) and len(classes) >= 2, "meta.classes invalid"
    assert isinstance(meta["uncertain_below"], (int, float)) and 0 < meta["uncertain_below"] < 1
    if model["classes"] != classes:
        raise SystemExit("class order in model.json differs from meta.classes -> probabilities would be mislabelled")
    if model["genes"] != genes:
        raise SystemExit("gene order in model.json differs from meta.genes -> predictions would be wrong")
    p = {k: np.asarray(model[k], dtype=float) for k in ("coef", "intercept", "mean", "scale")}
    K, G = len(classes), len(genes)
    shapes = {"coef": (K, G), "intercept": (K,), "mean": (G,), "scale": (G,)}
    for k, shp in shapes.items():
        if p[k].shape != shp:
            raise SystemExit(f"model.json '{k}' has shape {p[k].shape}, expected {shp}")
        if not np.isfinite(p[k]).all():
            raise SystemExit(f"model.json '{k}' contains NaN or infinite numbers")
    if (p["scale"] <= 0).any():
        raise SystemExit("model.json 'scale' must be > 0 (it is a standard deviation)")
    return p, meta


def softmax_rows(logits):
    e = np.exp(logits - logits.max(axis=1, keepdims=True))     # subtracting the max avoids overflow
    return e / e.sum(axis=1, keepdims=True)


def predict_matrix(p, X):
    """X: samples x genes, columns already in meta['genes'] order -> samples x classes probabilities."""
    z = (X - p["mean"]) / p["scale"]
    return softmax_rows(z @ p["coef"].T + p["intercept"])


def predict_one(p, meta, values):
    """values: dict {gene symbol: log2(FPKM+0.1) value}. The order of the dict does not matter."""
    genes = meta["genes"]
    missing = [g for g in genes if g not in values]
    if missing:
        raise ValueError(f"input is missing genes: {missing}")
    x = np.array([float(values[g]) for g in genes], dtype=float)          # the model's column order
    if not np.isfinite(x).all():
        raise ValueError("input contains NaN or infinite values")
    if meta["input_scale"] == "log2(FPKM+0.1)" and (x < FLOOR - 1e-4).any():
        raise ValueError(f"values below {FLOOR:.4f} are impossible on {meta['input_scale']}: wrong scale?")
    pr = predict_matrix(p, x.reshape(1, -1))[0]
    top = int(pr.argmax())
    z = (x - p["mean"]) / p["scale"]
    push = p["coef"][top] * z                                              # each gene's share of the winning score
    order = np.argsort(-np.abs(push))[:5]
    return {"probabilities": dict(zip(meta["classes"], pr.tolist())), "predicted": meta["classes"][top],
            "top_probability": float(pr[top]), "uncertain": bool(pr[top] < meta["uncertain_below"]),
            "x": x, "drivers": [(genes[j], float(push[j])) for j in order]}


def domain_distance(path, x):
    with open(path, encoding="utf-8") as fh:
        dom = json.load(fh)
    prec, thr = np.array(dom["precision"]), float(dom["d2_threshold"])
    d2 = min(float((x - np.array(m)) @ prec @ (x - np.array(m))) for m in dom["class_means"])
    return d2, d2 > thr, thr


def show(result, meta, title):
    print(f"\n{title}")
    for c, pr in sorted(result["probabilities"].items(), key=lambda kv: -kv[1]):
        print(f"  {c:8s} {pr:7.4f}  {'#' * int(round(40 * pr))}")
    verdict = "UNCERTAIN" if result["uncertain"] else result["predicted"]
    print(f"  -> top class {result['predicted']} ({result['top_probability']:.3f}); app should show: {verdict}"
          f"   [uncertain if top probability < {meta['uncertain_below']}]")
    print("  genes that pushed hardest toward the top class (weight x scaled value; + toward, - away): "
          + ", ".join(f"{g} {v:+.2f}" for g, v in result["drivers"]))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bundle", default="model_bundle")
    ap.add_argument("--reference", default=os.path.join("outputs", "test_predictions.csv"),
                    help="CSV from train.py with the 50 inputs and scikit-learn's probabilities from training")
    ap.add_argument("--sample-json", help='your own sample as {"GENE": value, ...}')
    ap.add_argument("--row", type=int, default=0, help="which reference row to use as the one-sample demo")
    ap.add_argument("--with-domain", action="store_true", help="also check the optional applicability.json")
    args = ap.parse_args()

    p, meta = load_bundle(args.bundle)
    print(f"Loaded {args.bundle}/model.json + meta.json | {meta['model_type']} | version {meta['version']}")
    print(f"Trained on            : {meta['trained_on']}")
    print(f"Classes (output order): {meta['classes']}")
    print(f"Expected input scale  : {meta['input_scale']}   | uncertain below {meta['uncertain_below']}")
    print(f"Labels                : {meta['label_note']}")
    m = meta["metrics"]
    print(f"Test metrics in meta  : macro F1 {m['macro_f1']}, balanced accuracy {m['balanced_accuracy']}, "
          f"recall {m['per_subtype_recall']}  (n_train={meta['n_train']}, n_test={meta['n_test']})")

    rows = []
    if os.path.exists(args.reference):
        with open(args.reference, encoding="utf-8", newline="") as fh:
            rows = list(csv.DictReader(fh))

    # ---- 1. one-sample demo -------------------------------------------------------------------
    if args.sample_json:
        with open(args.sample_json, encoding="utf-8") as fh:
            values = json.load(fh)
        label = f"ONE SAMPLE from {args.sample_json}"
    elif rows:
        r = rows[args.row]
        values = {g: float(r[g]) for g in meta["genes"]}
        label = f"ONE SAMPLE: {r['sample']} (reference row {args.row}; algorithm label {r['true']})"
    else:
        raise SystemExit(f"no sample to predict: give --sample-json, or make sure {args.reference} exists")
    shuffled = {g: values[g] for g in sorted(values, reverse=True)}      # order must not matter, only names
    try:
        res = predict_one(p, meta, shuffled)
    except ValueError as err:
        raise SystemExit(f"REJECTED INPUT: {err}")
    show(res, meta, label)
    if args.with_domain:
        d2, flagged, thr = domain_distance(os.path.join(args.bundle, "applicability.json"), res["x"])
        print(f"  applicability: distance {d2:.1f} vs limit {thr:.1f} -> "
              f"{'OUTSIDE the training domain: warn the user' if flagged else 'inside the training domain'}")

    # ---- 2. reproduction of scikit-learn --------------------------------------------------------
    if not rows:
        print(f"\n(no {args.reference}: reproduction check skipped)")
        return
    print(f"\nREPRODUCTION CHECK on {len(rows)} saved test patients: numpy + model.json vs scikit-learn predict_proba")
    X = np.array([[float(r[g]) for g in meta["genes"]] for r in rows])
    expected = np.array([[float(r[f"p_{c}"]) for c in meta["classes"]] for r in rows])
    got = predict_matrix(p, X)
    worst = float(np.abs(got - expected).max())
    same = int((got.argmax(1) == expected.argmax(1)).sum())
    named = int(sum(meta["classes"][i] == r["predicted"] for i, r in zip(got.argmax(1), rows)))
    unc = int((got.max(1) < meta["uncertain_below"]).sum())
    print(f"  largest probability difference : {worst:.2e}  (both are float64; anything below {TOLERANCE:.0e} is rounding)")
    print(f"  same class as scikit-learn     : {same} of {len(rows)}")
    print(f"  same class as the saved report : {named} of {len(rows)}")
    print(f"  would be shown as 'uncertain'  : {unc} of {len(rows)} ({100 * unc / len(rows):.1f}%)")
    ok = worst < TOLERANCE and same == len(rows) and named == len(rows)
    print("  RESULT: " + ("PASS - numpy and model.json alone reproduce scikit-learn." if ok else
                          "FAIL - do not ship this bundle; send me this output."))
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()