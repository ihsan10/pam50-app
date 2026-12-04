"""Loads the model bundle once at startup."""
import json, os
from pathlib import Path
import numpy as np
import xgboost as xgb

ART = Path(os.environ.get("PAM50_ARTIFACTS", Path(__file__).resolve().parents[1] / "artifacts"))


class ModelStore:
    def __init__(self, path: Path = ART):
        self.meta = json.loads((path / "meta.json").read_text())
        self.reference = json.loads((path / "reference.json").read_text())
        self.booster = xgb.Booster()
        self.booster.load_model(str(path / "model.json"))
        self.genes: list[str] = self.meta["genes"]
        self.classes: list[str] = self.meta["classes"]
        pca = self.reference["pca"]
        self._mean = np.array(pca["mean"]); self._std = np.array(pca["std"]); self._comp = np.array(pca["components"])

    def matrix(self, rows: list[dict[str, float]]) -> np.ndarray:
        return np.array([[r[g] for g in self.genes] for r in rows], dtype=float)

    def predict_proba(self, X: np.ndarray) -> np.ndarray:
        d = xgb.DMatrix(X, feature_names=self.genes)
        p = self.booster.predict(d)
        return p.reshape(len(X), len(self.classes))

    def contribs(self, X: np.ndarray) -> np.ndarray:
        """(n, classes, genes+1) in log-odds; last column is the bias."""
        d = xgb.DMatrix(X, feature_names=self.genes)
        c = self.booster.predict(d, pred_contribs=True)
        return c.reshape(len(X), len(self.classes), len(self.genes) + 1)

    def project(self, X: np.ndarray) -> np.ndarray:
        return ((X - self._mean) / self._std) @ self._comp.T


_store: ModelStore | None = None


def get_store() -> ModelStore:
    global _store
    if _store is None:
        _store = ModelStore()
    return _store
