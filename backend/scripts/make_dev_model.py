"""Build a DEVELOPMENT model on synthetic PAM50-like data.

This exists only so the app can be built before the real model is fixed.
Replace it with `export_bundle.py` run on the real merged dataset.
"""
import json, sys
from pathlib import Path
import numpy as np
from sklearn.model_selection import train_test_split
from xgboost import XGBClassifier

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.genes import PAM50, GROUPS
from bundle import build_bundle  # noqa: E402

CLASSES = ["Basal", "Her2", "LumA", "LumB", "Normal"]
PRIOR = np.array([0.105, 0.10, 0.50, 0.225, 0.07])
FLOOR = -3.321928  # log2(0.1)


def synth(n=3000, seed=7):
    r = np.random.default_rng(seed)
    y = r.choice(len(CLASSES), size=n, p=PRIOR)
    base = r.normal(2.5, 1.6, size=len(PAM50))
    eff = {  # per-group mean shift for each class
        "Luminal / ER": [-2.2, -0.8, 1.6, 1.0, 0.9],
        "Proliferation": [1.6, 1.0, -0.7, 0.7, -0.9],
        "HER2": [-0.4, 2.4, -0.2, 0.1, -0.3],
        "Basal": [1.7, 0.2, -0.6, -0.3, 0.1],
    }
    mu = np.tile(base, (len(CLASSES), 1))
    for grp, genes in GROUPS.items():
        for g in genes:
            j = PAM50.index(g)
            w = r.uniform(0.6, 1.4)
            mu[:, j] += np.array(eff[grp]) * w
    patient = r.normal(0, 0.7, size=(n, 1))  # shared per-sample offset
    X = mu[y] + patient + r.normal(0, 2.0, size=(n, len(PAM50)))
    return np.clip(X, FLOOR, 14.0), y


if __name__ == "__main__":
    X, y = synth()
    Xtr, Xte, ytr, yte = train_test_split(X, y, test_size=0.2, stratify=y, random_state=42)
    from sklearn.utils.class_weight import compute_sample_weight
    model = XGBClassifier(n_estimators=200, max_depth=4, learning_rate=0.1, subsample=0.8,
                          colsample_bytree=0.8, eval_metric="mlogloss", random_state=42)
    model.fit(Xtr, ytr, sample_weight=compute_sample_weight("balanced", ytr))
    out = Path(__file__).resolve().parents[1] / "artifacts"
    build_bundle(model, PAM50, CLASSES, Xtr, ytr, Xte, yte, out,
                 version="0.0.1-dev", is_dev=True,
                 note="Synthetic data. Not a real result.")
    print("wrote", out)
