"""
Writes three demo samples (Basal, LumA, Her2) as one-row CSV files for the web app.

It reads outputs/test_predictions.csv (made by train.py, NOT committed) and picks, for each
subtype, a held-out test patient that
  - the PAM50 algorithm labelled with that subtype,
  - the model also predicts as that subtype with a top probability of at least 0.95,
  - is not flagged as unusual (outside_domain).
Among the candidates it takes the first one in sample-name order, so the choice is repeatable
and is not simply the single most extreme sample.

The output files contain ONLY the 50 gene values (header = gene names). No sample or patient
names are written. The chosen sample names are printed to the screen only.

Needs only: numpy. Run from the repository root:
    python scripts/make_demo_samples.py
"""
import argparse
import csv
import json
import os
import sys

import numpy as np

TARGETS = {"basal": "Basal", "luma": "LumA", "her2": "Her2"}
MIN_TOP = 0.95        # how confident the model must be about the picked sample
MIN_SHOWN = 0.90      # after rounding the file, the app must still say "High"


def load_bundle(folder):
    with open(os.path.join(folder, "meta.json"), encoding="utf-8") as fh:
        meta = json.load(fh)
    with open(os.path.join(folder, "model.json"), encoding="utf-8") as fh:
        model = json.load(fh)
    return meta, {k: np.asarray(model[k], dtype=float) for k in ("coef", "intercept", "mean", "scale")}


def probabilities(p, x):
    z = (x - p["mean"]) / p["scale"]
    logits = p["coef"] @ z + p["intercept"]
    e = np.exp(logits - logits.max())
    return e / e.sum()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--predictions", default=os.path.join("outputs", "test_predictions.csv"))
    ap.add_argument("--bundle", default="model_bundle")
    ap.add_argument("--out", default=os.path.join("frontend", "public", "demo"))
    args = ap.parse_args()

    if not os.path.exists(args.predictions):
        sys.exit(f"missing {args.predictions}. Run train.py first (it writes this file).")
    meta, p = load_bundle(args.bundle)
    genes, classes = meta["genes"], meta["classes"]

    with open(args.predictions, newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    missing = [g for g in genes if g not in rows[0]]
    if missing:
        sys.exit(f"{args.predictions} has no columns for these genes: {missing}")
    rows.sort(key=lambda r: r["sample"])
    os.makedirs(args.out, exist_ok=True)

    for key, subtype in TARGETS.items():
        chosen = None
        for r in rows:
            if r["true"] != subtype or r["predicted"] != subtype:
                continue
            if r.get("outside_domain", "False").strip().lower() == "true":
                continue
            x = np.array([float(r[g]) for g in genes])
            pr = probabilities(p, x)
            if classes[int(pr.argmax())] == subtype and pr.max() >= MIN_TOP:
                chosen = (r["sample"], x)
                break
        if chosen is None:
            sys.exit(f"no {subtype} sample with top probability >= {MIN_TOP} found")

        sample, x = chosen
        path = os.path.join(args.out, f"demo-{key}.csv")
        with open(path, "w", encoding="utf-8", newline="") as fh:
            fh.write(",".join(genes) + "\n")
            fh.write(",".join(f"{v:.4f}" for v in x) + "\n")

        # read the file back and check what the app will see
        with open(path, encoding="utf-8") as fh:
            header, values = [ln.strip().split(",") for ln in fh.read().strip().splitlines()]
        assert header == genes and len(values) == 50
        pr = probabilities(p, np.array([float(v) for v in values]))
        top = classes[int(pr.argmax())]
        assert top == subtype and pr.max() >= MIN_SHOWN, f"{path}: {top} {pr.max():.3f}"
        print(f"{path}: {top} with top probability {pr.max():.3f}   (source sample {sample}, not stored in the file)")


if __name__ == "__main__":
    main()