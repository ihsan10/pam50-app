"""
check_bundle.py -- proves that model_bundle/ works on its own.

It loads ONLY  model_bundle/model.json  and  model_bundle/meta.json  (no training code, no pandas,
no scikit-learn, no pickle). It then:
  1. validates meta.json against the agreed contract,
  2. builds a ONE-sample input in the exact gene order the model expects, predicts, and prints the
     class probabilities (this is exactly what the web app has to do),
  3. optionally re-predicts the test patients saved by train.py and compares with the probabilities
     from the training session ("does the bundle reproduce training?").

Usage (from the folder that contains model_bundle/ and outputs/):
  python check_bundle.py                                   # one-sample demo + reproduction check
  python check_bundle.py --sample-json my_sample.json      # your own sample: {"ESR1": 7.1, ...} (50 genes)
  python check_bundle.py --with-domain                     # also use the OPTIONAL applicability.json

Needs only: numpy, xgboost.
"""
import argparse
import csv
import json
import math
import os
import sys

import numpy as np
import xgboost as xgb

REQUIRED_KEYS = ["classes", "genes", "input_scale", "uncertain_below", "version", "trained_on",
                 "metrics", "n_train", "n_test", "label_note"]
FLOOR = math.log2(0.1)       # a zero FPKM becomes log2(0.1) = -3.3219 on the log2(FPKM+0.1) scale


def load_bundle(folder):
    meta_path, model_path = os.path.join(folder, "meta.json"), os.path.join(folder, "model.json")
    for p in (meta_path, model_path):
        if not os.path.exists(p):
            raise SystemExit(f"missing file: {p}")
    with open(meta_path, encoding="utf-8") as fh:
        meta = json.load(fh)
    missing = [k for k in REQUIRED_KEYS if k not in meta]
    if missing:
        raise SystemExit(f"meta.json is missing required keys: {missing}")
    extra = [k for k in meta if k not in REQUIRED_KEYS]
    if extra:
        print(f"note: meta.json has extra keys not in the contract: {extra}")
    genes, classes = meta["genes"], meta["classes"]
    assert len(genes) == 50 and len(set(genes)) == 50, "meta.genes must be 50 distinct genes"
    assert len(classes) == len(set(classes)) and len(classes) >= 2, "meta.classes invalid"
    assert isinstance(meta["uncertain_below"], (int, float)) and 0 < meta["uncertain_below"] < 1
    booster = xgb.Booster()
    booster.load_model(model_path)
    if booster.num_features() != len(genes):
        raise SystemExit(f"model expects {booster.num_features()} features but meta.genes has {len(genes)}")
    if booster.feature_names is not None and list(booster.feature_names) != list(genes):
        raise SystemExit("gene order in model.json differs from meta.genes -> predictions would be wrong")
    probe = booster.predict(xgb.DMatrix(np.zeros((1, len(genes)), dtype=np.float32), feature_names=genes))
    if probe.shape[1] != len(classes):
        raise SystemExit(f"model outputs {probe.shape[1]} columns but meta.classes has {len(classes)}")
    return booster, meta


def predict_one(booster, meta, values):
    """values: dict {gene symbol: log2(FPKM+0.1) value}. Order of the dict does not matter."""
    genes = meta["genes"]
    missing = [g for g in genes if g not in values]
    if missing:
        raise ValueError(f"input is missing genes: {missing}")
    x = np.array([float(values[g]) for g in genes], dtype=np.float32).reshape(1, -1)   # model's column order
    if not np.isfinite(x).all():
        raise ValueError("input contains NaN or infinite values")
    if meta["input_scale"] == "log2(FPKM+0.1)" and (x < FLOOR - 1e-4).any():
        raise ValueError(f"values below {FLOOR:.4f} are impossible on {meta['input_scale']}: wrong scale?")
    p = booster.predict(xgb.DMatrix(x, feature_names=genes))[0].astype(float)
    top = int(p.argmax())
    return {"probabilities": dict(zip(meta["classes"], p.tolist())), "predicted": meta["classes"][top],
            "top_probability": float(p[top]), "uncertain": bool(p[top] < meta["uncertain_below"]), "x": x[0]}


def domain_distance(path, x):
    with open(path, encoding="utf-8") as fh:
        dom = json.load(fh)
    prec, thr = np.array(dom["precision"]), float(dom["d2_threshold"])
    d2 = min(float((x - np.array(m)) @ prec @ (x - np.array(m))) for m in dom["class_means"])
    return d2, d2 > thr, thr


def show(result, meta, title):
    print(f"\n{title}")
    for c, p in sorted(result["probabilities"].items(), key=lambda kv: -kv[1]):
        print(f"  {c:8s} {p:7.4f}  {'#' * int(round(40 * p))}")
    verdict = "UNCERTAIN" if result["uncertain"] else result["predicted"]
    print(f"  -> top class {result['predicted']} ({result['top_probability']:.3f}); app should show: {verdict}"
          f"   [uncertain if top probability < {meta['uncertain_below']}]")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bundle", default="model_bundle")
    ap.add_argument("--reference", default=os.path.join("outputs", "test_predictions.csv"),
                    help="CSV from train.py final with the 50 inputs and the training-session probabilities")
    ap.add_argument("--sample-json", help='your own sample as {"GENE": value, ...}')
    ap.add_argument("--row", type=int, default=0, help="which reference row to use as the one-sample demo")
    ap.add_argument("--with-domain", action="store_true", help="also check the optional applicability.json")
    args = ap.parse_args()

    booster, meta = load_bundle(args.bundle)
    print(f"Loaded {args.bundle}/model.json + meta.json | version {meta['version']} | {meta['trained_on']}")
    print(f"Classes (output order): {meta['classes']}")
    print(f"Expected input scale  : {meta['input_scale']}   | uncertain below {meta['uncertain_below']}")
    print(f"Labels                : {meta['label_note']}")
    m = meta["metrics"]
    print(f"Test metrics in meta  : macro F1 {m['macro_f1']}, balanced accuracy {m['balanced_accuracy']}, "
          f"recall {m['per_subtype_recall']}  (n_train={meta['n_train']}, n_test={meta['n_test']})")

    have_ref = os.path.exists(args.reference)
    rows = []
    if have_ref:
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
    # shuffle the dict order on purpose: the result must not depend on it, only on the gene NAMES
    shuffled = {g: values[g] for g in sorted(values, reverse=True)}
    try:
        res = predict_one(booster, meta, shuffled)
    except ValueError as err:
        raise SystemExit(f"REJECTED INPUT: {err}")
    show(res, meta, label)
    if args.with_domain:
        d2, flagged, thr = domain_distance(os.path.join(args.bundle, "applicability.json"), res["x"].astype(float))
        print(f"  applicability: distance {d2:.1f} vs limit {thr:.1f} -> "
              f"{'OUTSIDE the training domain: warn the user' if flagged else 'inside the training domain'}")

    # ---- 2. reproduction of the training session -----------------------------------------------
    if not rows:
        print(f"\n(no {args.reference}: reproduction check skipped)")
        return
    print(f"\nREPRODUCTION CHECK on {len(rows)} saved test patients (bundle files only vs the training session)")
    worst, mismatches, uncertain = 0.0, 0, 0
    for r in rows:
        values = {g: float(r[g]) for g in meta["genes"]}
        got = predict_one(booster, meta, values)
        expected = np.array([float(r[f"p_{c}"]) for c in meta["classes"]])
        pred = np.array([got["probabilities"][c] for c in meta["classes"]])
        worst = max(worst, float(np.abs(pred - expected).max()))
        mismatches += got["predicted"] != r["predicted"]
        uncertain += got["uncertain"]
    print(f"  largest probability difference : {worst:.2e}  (float32 rounding is about 1e-7)")
    print(f"  predicted class differs        : {mismatches} of {len(rows)}")
    print(f"  would be shown as 'uncertain'  : {uncertain} of {len(rows)} ({100 * uncertain / len(rows):.1f}%)")
    ok = worst < 1e-5 and mismatches == 0
    print("  RESULT: " + ("PASS - the bundle reproduces the training-session predictions." if ok else
                          "FAIL - do not ship this bundle; send me this output."))
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
