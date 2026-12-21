from fastapi.testclient import TestClient

import importlib
import math
import sys
from pathlib import Path

import numpy as np

import main
import model
from main import app, parse_origins

client = TestClient(app)

def test_value_below_floor_rejected():
    values = mean_sample()
    values["ESR1"] = -5
    r = client.post("/api/predict", json={"values": values})
    assert r.status_code == 422
    assert "ESR1" in r.text
    assert "log2(FPKM+0.1)" in r.text


def test_value_at_floor_accepted():
    values = mean_sample()
    values["ESR1"] = math.log2(0.1)  # zero FPKM is a valid value
    r = client.post("/api/predict", json={"values": values})
    assert r.status_code == 200


def mean_sample():
    # "average" sample: every gene at the training mean
    return dict(zip(model.GENES, model.mean.tolist()))


def test_valid_sample():
    r = client.post("/api/predict", json={"values": mean_sample()})
    assert r.status_code == 200
    body = r.json()
    assert body["subtype"] in model.CLASSES
    assert abs(sum(body["probabilities"].values()) - 1) < 1e-9
    assert body["uncertain"] is False


def test_missing_gene_names_the_gene():
    values = mean_sample()
    del values["ESR1"]
    r = client.post("/api/predict", json={"values": values})
    assert r.status_code == 422
    assert "ESR1" in r.text


def test_non_numeric_value_rejected():
    values = mean_sample()
    values["ESR1"] = "abc"
    r = client.post("/api/predict", json={"values": values})
    assert r.status_code == 422
    assert "ESR1" in r.text


def test_infinite_value_rejected():
    values = mean_sample()
    values["MKI67"] = "inf"
    r = client.post("/api/predict", json={"values": values})
    assert r.status_code == 422
    assert "MKI67" in r.text


def test_uncertain_flag(monkeypatch):
    # raise the threshold above this sample's top probability (~0.99)
    monkeypatch.setattr(model, "UNCERTAIN_BELOW", 0.999)
    r = client.post("/api/predict", json={"values": mean_sample()})
    assert r.json()["uncertain"] is True

def test_model_info():
    r = client.get("/api/model")
    assert r.status_code == 200
    body = r.json()
    assert len(body["genes"]) == 50
    assert len(body["classes"]) == 5
    assert body["uncertain_below"] == model.meta["uncertain_below"]
    for secret in ("coef", "intercept", "mean", "scale"):
        assert secret not in body


def test_parse_origins():
    assert parse_origins("") == []
    assert parse_origins(" https://a.com/ , https://b.com,, ") == ["https://a.com", "https://b.com"]


def test_cors_only_for_listed_origins(monkeypatch):
    monkeypatch.setenv("PAM50_ORIGINS", "https://pam50.example.com/")
    reloaded = importlib.reload(main)
    try:
        c = TestClient(reloaded.app)
        ok = c.get("/api/health", headers={"Origin": "https://pam50.example.com"})
        assert ok.headers["access-control-allow-origin"] == "https://pam50.example.com"
        bad = c.get("/api/health", headers={"Origin": "https://evil.example.com"})
        assert "access-control-allow-origin" not in bad.headers
    finally:
        monkeypatch.delenv("PAM50_ORIGINS")
        importlib.reload(reloaded)


def test_no_cors_headers_by_default():
    r = client.get("/api/health", headers={"Origin": "https://pam50.example.com"})
    assert "access-control-allow-origin" not in r.headers


# ---- /api/explain -------------------------------------------------------------------------

def varied_sample():
    # a reproducible sample away from the mean (at the mean every contribution would be 0)
    rng = np.random.default_rng(0)
    x = model.mean + rng.normal(0, 1.5, len(model.GENES)) * model.scale
    return dict(zip(model.GENES, np.maximum(x, model.FLOOR).tolist()))


def test_explain_returns_top_ten_genes_with_their_numbers():
    values = varied_sample()
    r = client.post("/api/explain", json={"values": values})
    assert r.status_code == 200
    body = r.json()
    assert body["subtype"] == client.post("/api/predict", json={"values": values}).json()["subtype"]
    assert len(body["genes"]) == 10
    sizes = [abs(g["contribution"]) for g in body["genes"]]
    assert sizes == sorted(sizes, reverse=True)
    for g in body["genes"]:
        i = model.GENES.index(g["gene"])
        assert g["value"] == values[g["gene"]]
        assert g["training_mean"] == model.mean[i]


def test_explain_matches_check_bundle():
    # the "genes that pushed hardest" list printed by check_bundle.py (it prints the top 5)
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    import check_bundle

    p, meta = check_bundle.load_bundle(model.BUNDLE)
    values = varied_sample()
    expected = check_bundle.predict_one(p, meta, values)
    body = client.post("/api/explain", json={"values": values}).json()
    assert body["subtype"] == expected["predicted"]
    got = [(g["gene"], g["contribution"]) for g in body["genes"][:5]]
    assert [name for name, _ in got] == [name for name, _ in expected["drivers"]]
    for (_, a), (_, b) in zip(got, expected["drivers"]):
        assert abs(a - b) < 1e-9


def explain_and_predict_agree(values):
    a = client.post("/api/explain", json={"values": values})
    b = client.post("/api/predict", json={"values": values})
    assert a.status_code == b.status_code == 422
    assert a.json() == b.json()


def test_explain_rejects_missing_gene_like_predict():
    values = mean_sample()
    del values["ESR1"]
    explain_and_predict_agree(values)


def test_explain_rejects_wrong_scale_like_predict():
    values = mean_sample()
    values["ESR1"] = -5
    explain_and_predict_agree(values)


def test_explain_rejects_non_numeric_like_predict():
    values = mean_sample()
    values["ESR1"] = "abc"
    explain_and_predict_agree(values)


def test_explain_rejects_infinite_like_predict():
    values = mean_sample()
    values["MKI67"] = "inf"
    explain_and_predict_agree(values)


def batch_sample(name, **changes):
    values = mean_sample()
    values.update(changes)
    return {"name": name, "values": values}


def test_batch_checks_each_sample_on_its_own():
    bad = batch_sample("bad", **{model.GENES[0]: model.FLOOR - 1})
    missing = {"name": "short", "values": {model.GENES[0]: 1.0}}
    samples = [batch_sample("a"), bad, batch_sample("b"), missing]
    r = client.post("/api/batch", json={"samples": samples})
    assert r.status_code == 200
    results = r.json()["results"]
    assert [x["name"] for x in results] == ["a", "bad", "b", "short"]
    assert [x["ok"] for x in results] == [True, False, True, False]
    assert "impossible" in results[1]["error"]
    assert "Missing genes" in results[3]["error"]
    # a good sample in a batch gets the same answer as on its own
    single = client.post("/api/predict", json={"values": mean_sample()}).json()
    assert results[0]["result"] == single


def test_batch_accepts_exactly_200_samples():
    r = client.post("/api/batch", json={"samples": [batch_sample(f"s{i}") for i in range(200)]})
    assert r.status_code == 200
    assert len(r.json()["results"]) == 200


def test_batch_rejects_the_201st_sample():
    r = client.post("/api/batch", json={"samples": [batch_sample(f"s{i}") for i in range(201)]})
    assert r.status_code == 422
    assert "At most 200" in r.json()["detail"]["message"]


def test_batch_rejects_an_empty_list():
    r = client.post("/api/batch", json={"samples": []})
    assert r.status_code == 422
    assert "no samples" in r.json()["detail"]["message"]
