import os
import numpy as np
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from .genes import GROUP_OF, GROUPS
from .schemas import (Contribution, ExplainRequest, ExplainResponse, Prediction, ProjectResponse, SamplesRequest,
                      ValidationReport)
from .store import get_store
from .validation import validate_sample

app = FastAPI(title="PAM50 subtype API", version="1.0.0")
origins = [o for o in os.environ.get("PAM50_ORIGINS", "http://localhost:5173").split(",") if o]
app.add_middleware(CORSMiddleware, allow_origins=origins, allow_methods=["GET", "POST"], allow_headers=["Content-Type"])


def _check(req_scale: str, sample_id: str, genes_raw: dict):
    s = get_store()
    ok = req_scale == s.meta["input_scale"]
    return validate_sample(sample_id, genes_raw, s.genes, s.meta["training"], ok, req_scale, s.meta["input_scale"])


@app.get("/api/health")
def health():
    return {"status": "ok", "model_version": get_store().meta["version"]}


@app.get("/api/model")
def model_info():
    m = get_store().meta
    return {**m, "groups": GROUPS}


@app.get("/api/reference")
def reference():
    return get_store().reference


@app.get("/api/demos")
def demos():
    return get_store().reference["demos"]


@app.post("/api/validate", response_model=list[ValidationReport])
def validate(req: SamplesRequest):
    return [_check(req.input_scale, s.id, s.genes)[0] for s in req.samples]


@app.post("/api/predict", response_model=list[Prediction])
def predict(req: SamplesRequest):
    st = get_store()
    reports, rows, idx = [], [], []
    for i, s in enumerate(req.samples):
        rep, vals = _check(req.input_scale, s.id, s.genes)
        reports.append(rep)
        if rep.ok:
            rows.append(vals); idx.append(i)
    probs = st.predict_proba(st.matrix(rows)) if rows else np.zeros((0, len(st.classes)))
    out: list[Prediction] = [Prediction(sample_id=r.sample_id, subtype=None, probabilities=None, confidence=None,
                                        uncertain=None, runner_up=None, validation=r) for r in reports]
    thr = st.meta["uncertain_below"]
    for k, i in enumerate(idx):
        p = probs[k]; order = np.argsort(-p)
        out[i] = Prediction(sample_id=reports[i].sample_id, subtype=st.classes[order[0]],
                            probabilities={c: float(p[j]) for j, c in enumerate(st.classes)},
                            confidence=float(p[order[0]]), uncertain=bool(p[order[0]] < thr),
                            runner_up=st.classes[order[1]], validation=reports[i])
    return out


@app.post("/api/explain", response_model=ExplainResponse)
def explain(req: ExplainRequest):
    st = get_store()
    rep, vals = _check(req.input_scale, req.sample.id, req.sample.genes)
    if not rep.ok:
        raise HTTPException(422, detail=[i.model_dump() for i in rep.issues if i.level == "error"])
    X = st.matrix([vals])
    p = st.predict_proba(X)[0]
    target = req.target or st.classes[int(p.argmax())]
    if target not in st.classes:
        raise HTTPException(422, detail=f"Unknown class {target}")
    c = st.contribs(X)[0, st.classes.index(target)]
    ov = st.reference["overall"]
    items = [Contribution(gene=g, value=float(X[0, j]), contribution=float(c[j]), group=GROUP_OF[g],
                          cohort_median=float(ov[g]["median"]))
             for j, g in enumerate(st.genes)]
    items.sort(key=lambda r: -abs(r.contribution))
    return ExplainResponse(sample_id=req.sample.id, target=target, base_value=float(c[-1]), contributions=items)


@app.post("/api/project", response_model=list[ProjectResponse])
def project(req: SamplesRequest):
    st = get_store()
    out = []
    for s in req.samples:
        rep, vals = _check(req.input_scale, s.id, s.genes)
        if not rep.ok:
            continue
        xy = st.project(st.matrix([vals]))[0]
        out.append(ProjectResponse(sample_id=s.id, x=float(xy[0]), y=float(xy[1])))
    return out
