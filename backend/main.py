import math
import os

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

import projection
from model import FLOOR, GENES, INPUT_SCALE, explain, meta, predict

TOLERANCE = 1e-4
MAX_BATCH = 200
PUBLIC_FIELDS = [
    "version", "model_type", "classes", "genes", "input_scale", "uncertain_below",
    "metrics", "trained_on", "n_train", "n_test", "label_note",
]



def parse_origins(raw: str) -> list[str]:
    """'https://a.com, https://b.com/' -> ['https://a.com', 'https://b.com'] (browsers send no trailing slash)."""
    return [o.strip().rstrip("/") for o in raw.split(",") if o.strip()]


app = FastAPI()

# Sites that may call this API from a browser. Empty (the default) means none:
# locally the Vite dev proxy makes the calls look like they come from the same site.
app.add_middleware(
    CORSMiddleware,
    allow_origins=parse_origins(os.environ.get("PAM50_ORIGINS", "")),
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)


class PredictRequest(BaseModel):
    values: dict[str, float]


@app.get("/api/health")
def health():
    return {"status": "ok"}

@app.get("/api/model")
def model_info():
    return {k: meta[k] for k in PUBLIC_FIELDS}


def validate_values(values: dict[str, float]) -> None:
    """The input checks shared by /api/predict and /api/explain. Order: missing, non-finite, too low."""
    missing = [g for g in GENES if g not in values]
    if missing:
        raise HTTPException(
            status_code=422,
            detail={"message": f"Missing genes: {', '.join(missing)}", "missing_genes": missing},
        )
    not_finite = [g for g in GENES if not math.isfinite(values[g])]
    if not_finite:
        raise HTTPException(
            status_code=422,
            detail={"message": f"Non-finite values for: {', '.join(not_finite)}"},
        )

    too_low = [g for g in GENES if values[g] < FLOOR - TOLERANCE]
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


@app.post("/api/predict")
def predict_sample(req: PredictRequest):
    validate_values(req.values)
    return predict(req.values)


@app.post("/api/explain")
def explain_sample(req: PredictRequest):
    validate_values(req.values)
    return explain(req.values)


@app.post("/api/project")
def project_sample(req: PredictRequest):
    validate_values(req.values)
    if projection.reference is None:
        raise HTTPException(status_code=404, detail={"message": "The sample map is not available."})
    return projection.project(req.values, projection.reference)


class BatchSample(BaseModel):
    name: str
    values: dict[str, float]


class BatchRequest(BaseModel):
    samples: list[BatchSample]


@app.post("/api/batch")
def predict_batch(req: BatchRequest):
    """Up to MAX_BATCH samples. Each one is checked on its own: a bad sample gets an error
    and the others still get their result. Same order as the request."""
    if not req.samples:
        raise HTTPException(status_code=422, detail={"message": "The request has no samples."})
    if len(req.samples) > MAX_BATCH:
        raise HTTPException(
            status_code=422,
            detail={
                "message": (
                    f"Too many samples: {len(req.samples)}. "
                    f"At most {MAX_BATCH} samples can be analysed at once."
                )
            },
        )
    results = []
    for sample in req.samples:
        try:
            validate_values(sample.values)
        except HTTPException as e:
            results.append({"name": sample.name, "ok": False, "error": e.detail["message"]})
            continue
        results.append({"name": sample.name, "ok": True, "result": predict(sample.values)})
    return {"results": results}
