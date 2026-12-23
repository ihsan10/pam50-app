"""Where a sample sits in the 2D map of reference patients.

model_bundle/reference.json is written by scripts/make_reference.py from local training data.
It holds a 2D view (LDA) of the scaled 50 genes: the centre, two directions and the reference points.
"""
import json

import numpy as np

from model import BUNDLE, GENES, mean, scale

REFERENCE_PATH = BUNDLE / "reference.json"


def load_reference(path=REFERENCE_PATH) -> dict | None:
    """None when the file has not been made yet: the rest of the app works without it."""
    if not path.exists():
        return None
    with open(path, encoding="utf-8") as f:
        reference = json.load(f)
    # a map made for another gene order would place every sample wrongly, so stop at start-up
    if reference["genes"] != GENES:
        raise ValueError(f"{path.name} does not match the model's genes. Make it again.")
    return reference


reference = load_reference()


def project(values: dict[str, float], ref: dict) -> dict:
    """The sample's position, plus the reference points to draw around it."""
    x = np.array([values[g] for g in GENES], dtype=float)
    z = (x - mean) / scale
    position = np.array(ref["components"]) @ (z - np.array(ref["center"]))
    return {
        "sample": {"x": float(position[0]), "y": float(position[1])},
        "classes": ref["classes"],
        "points": ref["points"],  # [x, y, index into classes]
        "explained": ref["explained"],
    }
