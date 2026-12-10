from fastapi.testclient import TestClient

import importlib
import math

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
