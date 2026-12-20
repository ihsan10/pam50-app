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


def _score(values: dict[str, float]):
    """Shared maths for predict and explain: raw values x, scaled values z, probabilities."""
    x = np.array([values[g] for g in GENES], dtype=float)
    z = (x - mean) / scale
    logits = coef @ z + intercept
    e = np.exp(logits - logits.max())
    return x, z, e / e.sum()


def predict(values: dict[str, float]) -> dict:
    """values maps gene name -> number. Returns subtype and probabilities."""
    _, _, probs = _score(values)
    top = int(probs.argmax())
    return {
        "subtype": CLASSES[top],
        "probabilities": dict(zip(CLASSES, probs.tolist())),
        "uncertain": bool(probs[top] < UNCERTAIN_BELOW),
    }


def explain(values: dict[str, float], top_n: int = 10) -> dict:
    """The genes that moved the top subtype's score the most.

    contribution = weight of the gene for the top subtype x its scaled value (same as
    check_bundle.py). Positive pushes toward the subtype, negative pushes away from it.
    """
    x, z, probs = _score(values)
    top = int(probs.argmax())
    push = coef[top] * z
    order = np.argsort(-np.abs(push), kind="stable")[:top_n]
    return {
        "subtype": CLASSES[top],
        "genes": [
            {
                "gene": GENES[j],
                "contribution": float(push[j]),
                "value": float(x[j]),
                "training_mean": float(mean[j]),
            }
            for j in order
        ],
    }
