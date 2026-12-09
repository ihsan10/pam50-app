import json
import math
from pathlib import Path

import numpy as np

BUNDLE = Path(__file__).resolve().parent.parent / "model_bundle"

with open(BUNDLE / "meta.json", encoding="utf-8") as f:
    meta = json.load(f)
with open(BUNDLE / "model.json", encoding="utf-8") as f:
    model = json.load(f)

GENES = meta["genes"]
CLASSES = meta["classes"]
UNCERTAIN_BELOW = meta["uncertain_below"]
INPUT_SCALE = meta["input_scale"]
FLOOR = math.log2(0.1)  # zero FPKM on this scale: -3.3219

coef = np.array(model["coef"])
intercept = np.array(model["intercept"])
mean = np.array(model["mean"])
scale = np.array(model["scale"])


def predict(values: dict[str, float]) -> dict:
    """values maps gene name -> number. Returns subtype and probabilities."""
    x = np.array([values[g] for g in GENES], dtype=float)
    z = (x - mean) / scale
    logits = coef @ z + intercept
    e = np.exp(logits - logits.max())
    probs = e / e.sum()
    top = int(probs.argmax())
    return {
        "subtype": CLASSES[top],
        "probabilities": dict(zip(CLASSES, probs.tolist())),
        "uncertain": bool(probs[top] < UNCERTAIN_BELOW),
    }