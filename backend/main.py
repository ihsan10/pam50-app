import math

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from model import GENES, predict

app = FastAPI()


class PredictRequest(BaseModel):
    values: dict[str, float]


@app.get("/api/health")
def health():
    return {"status": "ok"}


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
    return predict(req.values)