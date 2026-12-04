import numpy as np
from fastapi.testclient import TestClient
from app.main import app
from app.store import get_store

c = TestClient(app)
SCALE = "log2(FPKM+0.1)"


def demo(i=0):
    return c.get("/api/demos").json()[i]


def body(samples, scale=SCALE):
    return {"input_scale": scale, "samples": [{"id": s["id"], "genes": s["genes"]} for s in samples]}


def test_model_info():
    m = c.get("/api/model").json()
    assert len(m["genes"]) == 50 and len(m["classes"]) == 5 and m["input_scale"] == SCALE


def test_predict_matches_offline():
    st = get_store(); d = [demo(i) for i in range(6)]
    got = c.post("/api/predict", json=body(d)).json()
    X = np.array([[s["genes"][g] for g in st.genes] for s in d])
    ref = st.predict_proba(X)
    for r, p in zip(got, ref):
        assert abs(sum(r["probabilities"].values()) - 1) < 1e-5
        assert r["subtype"] == st.classes[int(p.argmax())]


def test_missing_gene_blocks():
    d = demo(); del d["genes"]["ESR1"]
    r = c.post("/api/predict", json=body([d])).json()[0]
    assert r["subtype"] is None and not r["validation"]["ok"]
    assert any(i["code"] == "missing_gene" and i["gene"] == "ESR1" for i in r["validation"]["issues"])


def test_alias_and_case():
    d = demo(); d["genes"]["ndc80_old"] = 0; d["genes"]["KNTC2"] = d["genes"].pop("NDC80"); d["genes"]["esr1"] = d["genes"].pop("ESR1")
    del d["genes"]["ndc80_old"]
    r = c.post("/api/predict", json=body([d])).json()[0]
    assert r["validation"]["ok"] and any(i["code"] == "alias" for i in r["validation"]["issues"])


def test_raw_counts_rejected():
    d = demo(); d["genes"] = {g: v * 400 + 500 for g, v in d["genes"].items()}
    r = c.post("/api/predict", json=body([d])).json()[0]
    assert not r["validation"]["ok"] and r["subtype"] is None


def test_wrong_scale_rejected():
    r = c.post("/api/predict", json=body([demo()], scale="TPM")).json()[0]
    assert any(i["code"] == "unsupported_scale" for i in r["validation"]["issues"])


def test_non_numeric():
    d = demo(); d["genes"]["MKI67"] = "abc"
    r = c.post("/api/validate", json=body([d])).json()[0]
    assert any(i["code"] == "not_numeric" for i in r["issues"])


def test_batch_mixed():
    good, bad = demo(0), demo(1); del bad["genes"]["PGR"]
    r = c.post("/api/predict", json=body([good, bad])).json()
    assert r[0]["subtype"] and r[1]["subtype"] is None


def test_explain_sums_to_logit():
    st = get_store(); d = demo(2)
    e = c.post("/api/explain", json={"input_scale": SCALE, "sample": {"id": d["id"], "genes": d["genes"]}}).json()
    assert len(e["contributions"]) == 50
    # contributions are sorted by absolute size
    a = [abs(x["contribution"]) for x in e["contributions"]]
    assert a == sorted(a, reverse=True)


def test_explain_invalid_422():
    d = demo(); del d["genes"]["ESR1"]
    r = c.post("/api/explain", json={"input_scale": SCALE, "sample": {"id": "x", "genes": d["genes"]}})
    assert r.status_code == 422


def test_project_returns_xy():
    r = c.post("/api/project", json=body([demo()])).json()
    assert len(r) == 1 and isinstance(r[0]["x"], float)


def test_too_many_samples():
    s = demo()
    r = c.post("/api/predict", json=body([s] * 1001))
    assert r.status_code == 422
