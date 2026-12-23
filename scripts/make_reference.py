"""
Writes model_bundle/reference.json: the 2D map behind the "where the sample sits" plot.

It uses development patients only (never test patients) and scales their 50 genes the same way
the model does. Linear discriminant analysis (LDA), fitted on all of them, finds the two
directions that best separate the five PAM50 labels. The file holds those directions and about
700 patients as points with their label. No sample or patient names are written.

Needs only: numpy. Run from the repository root:
    python scripts/make_reference.py --expr PATH/TO/EXPRESSION.csv

The split comes from outputs/split.csv (made by train.py, NOT committed).
"""
import argparse
import csv
import gzip
import json
import math
import os
import sys

import numpy as np

SEED = 42
N_POINTS = 700
MAX_BYTES = 300 * 1024
NEIGHBOURS = 25
FLOOR = math.log2(0.1)


def open_text(path):
    opener = gzip.open if path.endswith(".gz") else open
    return opener(path, "rt", encoding="utf-8", newline="")


def read_json(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def read_dev_patients(path):
    """[(sample name, label)] for development patients, one sample each (no replicates)."""
    with open(path, newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    return sorted((r["sample"], r["label"]) for r in rows
                  if r["set"] == "dev" and r["is_repl"].strip().lower() == "false")


def pick(patients, n):
    """About n patients, with each subtype keeping its share. The same seed gives the same pick."""
    if len(patients) <= n:
        return patients
    rng = np.random.default_rng(SEED)
    chosen = []
    for label in sorted({label for _, label in patients}):
        group = [p for p in patients if p[1] == label]
        take = round(n * len(group) / len(patients))
        chosen += [group[i] for i in sorted(rng.choice(len(group), take, replace=False))]
    return chosen


def read_expression(path, samples, genes):
    """samples x genes matrix from the big CSV (genes in rows), read one line at a time."""
    with open_text(path) as fh:
        reader = csv.reader(fh)
        header = next(reader)
        column = {name: i for i, name in enumerate(header)}
        unknown = [s for s in samples if s not in column]
        if unknown:
            sys.exit(f"{path} has no column for {len(unknown)} samples, for example {unknown[:3]}")
        wanted = set(genes)
        found = {}
        for row in reader:
            gene = row[0].strip()
            if gene in wanted:
                found[gene] = [float(row[column[s]]) for s in samples]
    missing = [g for g in genes if g not in found]
    if missing:
        sys.exit(f"{path} is missing these genes: {missing}")
    matrix = np.array([found[g] for g in genes]).T
    if not np.isfinite(matrix).all() or matrix.min() < FLOOR - 1e-4:
        sys.exit("The values are not on the log2(FPKM+0.1) scale, or some are missing.")
    return matrix


def fit_map(z, labels):
    """LDA: the two directions that pull the subtypes furthest apart, compared with the spread
    inside each subtype. Also returns each direction's share of that separation."""
    center = z.mean(axis=0)
    within = np.zeros((z.shape[1], z.shape[1]))
    between = np.zeros_like(within)
    for label in np.unique(labels):
        group = z[labels == label]
        mean = group.mean(axis=0)
        within += (group - mean).T @ (group - mean)
        between += len(group) * np.outer(mean - center, mean - center)
    within /= len(z) - len(np.unique(labels))
    between /= len(z)
    # rescale so that the spread inside a subtype is 1 in every direction, then take the two
    # directions along which the subtype centres differ the most
    values, vectors = np.linalg.eigh(within + 1e-6 * np.eye(len(within)))
    whiten = vectors / np.sqrt(values)
    strength, directions = np.linalg.eigh(whiten.T @ between @ whiten)
    components = (whiten @ directions[:, ::-1][:, :2]).T
    # a direction's sign is arbitrary: fix it so that repeated runs draw the same picture
    for row in components:
        if row[np.abs(row).argmax()] < 0:
            row *= -1
    strength = np.clip(strength[::-1], 0, None)
    return center, components, strength[:2] / strength.sum()


def check_demos(reference, mean, scale, folder):
    """Prints which subtypes surround each demo sample on the map."""
    for name in ("basal", "luma", "her2"):
        path = os.path.join(folder, f"demo-{name}.csv")
        if not os.path.exists(path):
            continue
        with open(path, newline="", encoding="utf-8") as fh:
            row = next(csv.DictReader(fh))
        z = (np.array([float(row[g]) for g in reference["genes"]]) - mean) / scale
        position = np.array(reference["components"]) @ (z - np.array(reference["center"]))
        points = np.array(reference["points"])
        near = np.argsort(np.linalg.norm(points[:, :2] - position, axis=1))[:NEIGHBOURS]
        labels = [reference["classes"][int(k)] for k in points[near, 2]]
        counts = {c: labels.count(c) for c in reference["classes"] if c in labels}
        print(f"demo-{name}: the {len(labels)} nearest reference patients are {counts}")


def main():
    ap = argparse.ArgumentParser(description="Make model_bundle/reference.json")
    ap.add_argument("--expr", required=True, help="the expression CSV used for training")
    ap.add_argument("--split", default=os.path.join("outputs", "split.csv"))
    ap.add_argument("--bundle", default="model_bundle")
    ap.add_argument("--demos", default=os.path.join("frontend", "public", "demo"))
    args = ap.parse_args()

    for path in (args.expr, args.split):
        if not os.path.exists(path):
            sys.exit(f"missing {path}")
    meta = read_json(os.path.join(args.bundle, "meta.json"))
    model = read_json(os.path.join(args.bundle, "model.json"))
    genes, classes = meta["genes"], meta["classes"]
    mean, scale = np.array(model["mean"]), np.array(model["scale"])

    patients = read_dev_patients(args.split)
    matrix = read_expression(args.expr, [s for s, _ in patients], genes)
    z = (matrix - mean) / scale
    center, components, explained = fit_map(z, np.array([label for _, label in patients]))
    xy = (z - center) @ components.T
    position = dict(zip(patients, xy))
    shown = pick(patients, N_POINTS)

    reference = {
        "genes": genes,
        "classes": classes,
        "center": center.tolist(),
        "components": components.tolist(),
        "explained": explained.tolist(),
        "points": [[round(float(x), 3), round(float(y), 3), classes.index(label)]
                   for (x, y), label in ((position[p], p[1]) for p in shown)],
    }
    text = json.dumps(reference, separators=(",", ":"))
    if len(text.encode()) >= MAX_BYTES:
        sys.exit(f"reference.json would be {len(text) // 1024} KB; the limit is 300 KB")
    path = os.path.join(args.bundle, "reference.json")
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text + "\n")

    print(f"{path}: {len(shown)} points, {len(text) // 1024} KB, "
          f"directions fitted on {len(patients)} development patients")
    check_demos(reference, mean, scale, args.demos)


if __name__ == "__main__":
    main()
