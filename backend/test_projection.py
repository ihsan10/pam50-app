import csv
import importlib.util
import json
import sys
from pathlib import Path

import numpy as np
import pytest
from fastapi.testclient import TestClient

import model
import projection
from main import app

client = TestClient(app)
ROOT = Path(__file__).resolve().parent.parent

spec = importlib.util.spec_from_file_location("make_reference", ROOT / "scripts" / "make_reference.py")
make_reference = importlib.util.module_from_spec(spec)
spec.loader.exec_module(make_reference)


def mean_sample():
    return dict(zip(model.GENES, model.mean.tolist()))


def tiny_reference():
    # the two directions are simply "the first gene" and "the second gene"
    components = np.zeros((2, len(model.GENES)))
    components[0, 0] = components[1, 1] = 1
    return {
        "genes": model.GENES,
        "classes": model.CLASSES,
        "center": [0.0] * len(model.GENES),
        "components": components.tolist(),
        "explained": [0.3, 0.2],
        "points": [[1.0, 2.0, 0]],
    }


def test_project_returns_position_and_points(monkeypatch):
    monkeypatch.setattr(projection, "reference", tiny_reference())
    values = mean_sample()
    values[model.GENES[0]] = float(model.mean[0] + 2 * model.scale[0])  # two steps along x
    r = client.post("/api/project", json={"values": values})
    assert r.status_code == 200
    body = r.json()
    assert body["sample"] == pytest.approx({"x": 2.0, "y": 0.0})
    assert body["points"] == [[1.0, 2.0, 0]]
    assert body["classes"] == model.CLASSES


def test_project_checks_the_input_like_predict(monkeypatch):
    monkeypatch.setattr(projection, "reference", tiny_reference())
    values = mean_sample()
    del values["ESR1"]
    r = client.post("/api/project", json={"values": values})
    assert r.status_code == 422
    assert "ESR1" in r.text


def test_project_without_reference_file_is_404(monkeypatch):
    monkeypatch.setattr(projection, "reference", None)
    r = client.post("/api/project", json={"values": mean_sample()})
    assert r.status_code == 404


def test_reference_with_other_genes_is_refused(tmp_path):
    path = tmp_path / "reference.json"
    path.write_text(json.dumps({"genes": ["ESR1"]}))
    with pytest.raises(ValueError):
        projection.load_reference(path)


def test_script_writes_a_usable_file_from_dev_patients_only(tmp_path, monkeypatch, capsys):
    rng = np.random.default_rng(0)
    names = [f"S{i}" for i in range(1000)]
    with open(tmp_path / "expr.csv", "w", newline="") as fh:
        out = csv.writer(fh)
        out.writerow(["", *names])
        for gene in [*model.GENES, "OTHER"]:
            out.writerow([gene, *rng.uniform(0, 8, len(names)).round(4)])
    with open(tmp_path / "split.csv", "w", newline="") as fh:
        out = csv.writer(fh)
        out.writerow(["sample", "label", "is_repl", "set"])
        for i, name in enumerate(names):
            out.writerow([name, model.CLASSES[i % 5], "False", "test" if i < 100 else "dev"])
    for bundle_file in ("meta.json", "model.json"):
        (tmp_path / bundle_file).write_bytes((ROOT / "model_bundle" / bundle_file).read_bytes())

    args = ["x", "--expr", str(tmp_path / "expr.csv"), "--split", str(tmp_path / "split.csv"),
            "--bundle", str(tmp_path), "--demos", str(tmp_path)]
    monkeypatch.setattr(sys, "argv", args)
    make_reference.main()

    ref = projection.load_reference(tmp_path / "reference.json")
    assert len(ref["points"]) == 700
    assert (tmp_path / "reference.json").stat().st_size < 300 * 1024
    assert "S150" not in (tmp_path / "reference.json").read_text()  # no sample names
    dev = make_reference.read_dev_patients(tmp_path / "split.csv")
    assert len(dev) == 900 and ("S0", "Basal") not in dev


# The two tests below check the real file. They are skipped until it has been made and committed.
needs_reference = pytest.mark.skipif(
    not projection.REFERENCE_PATH.exists(), reason="model_bundle/reference.json not made yet"
)


@needs_reference
def test_real_reference_is_under_300_kb():
    assert projection.REFERENCE_PATH.stat().st_size < 300 * 1024


def real_map_for_demo(demo):
    with open(ROOT / "frontend" / "public" / "demo" / f"demo-{demo}.csv", newline="") as fh:
        values = {g: float(v) for g, v in next(csv.DictReader(fh)).items()}
    body = projection.project(values, projection.load_reference())
    position = np.array([body["sample"]["x"], body["sample"]["y"]])
    return body["classes"], np.array(body["points"]), position


@needs_reference
@pytest.mark.parametrize("demo,subtype", [("basal", "Basal"), ("luma", "LumA")])
def test_demo_lands_among_its_own_subtype(demo, subtype):
    classes, points, position = real_map_for_demo(demo)
    near = np.argsort(np.linalg.norm(points[:, :2] - position, axis=1))[:25]
    labels = [classes[int(k)] for k in points[near, 2]]
    assert max(set(labels), key=labels.count) == subtype


# Her2 overlaps LumA on the map, and LumA has about five times as many patients, so a count of
# neighbours favours LumA. The weaker check: the Her2 demo is closest to the centre of the Her2 group.
@needs_reference
def test_her2_demo_is_closest_to_the_her2_centre():
    classes, points, position = real_map_for_demo("her2")
    distance = {
        name: np.linalg.norm(points[points[:, 2] == k, :2].mean(axis=0) - position)
        for k, name in enumerate(classes)
    }
    assert min(distance, key=distance.get) == "Her2"
