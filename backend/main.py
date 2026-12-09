import math

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from model import FLOOR, GENES, INPUT_SCALE, meta, predict

TOLERANCE = 1e-4
PUBLIC_FIELDS = [
    "version", "model_type", "classes", "genes", "input_scale", "uncertain_below",
    "metrics", "trained_on", "n_train", "n_test", "label_note",
]

app = FastAPI()


class PredictRequest(BaseModel):
    values: dict[str, float]


@app.get("/api/health")
def health():
    return {"status": "ok"}

@app.get("/api/model")
def model_info():
    return {k: meta[k] for k in PUBLIC_FIELDS}


@app.post("/api/predict")
def predict_sample(req: PredictRequest):
    missing = [g for g in GENES if g not in req.values]
    if missing:
        raise HTTPException(
            status_code=422,
            detail={"message": f"Missing genes: {', '.join(missing)}", "missing_genes": missing},
        )
    not_finite = [g for g in GENES if not math.isfinite(req.values[g])]
    if not_finite:
        raise HTTPException(
            status_code=422,
            detail={"message": f"Non-finite values for: {', '.join(not_finite)}"},
        )
    
    too_low = [g for g in GENES if req.values[g] < FLOOR - TOLERANCE]
    if too_low:
        raise HTTPException(
            status_code=422,
            detail={
                "message": (
                    f"Values below {FLOOR:.4f} are impossible on {INPUT_SCALE}: "
                    f"{', '.join(too_low)}. Is your data on a different scale?"
                ),
                "genes": too_low,
            },
        )
    return predict(req.values)