"""
Risk Predictor Service
-----------------------
Trains (or loads) an XGBoost classifier that predicts 15-minute traffic-conflict
risk levels (Low / Medium / High) for a given junction.

Feature vector:
  - near_miss_count      : near misses in current window
  - violation_count      : violations in current window
  - vehicle_count        : total vehicle detections
  - avg_ttc              : average TTC of near misses (lower = riskier)
  - critical_nm_count    : near misses with severity=critical
  - hour_of_day          : 0-23
  - day_of_week          : 0-6
  - is_rush_hour         : binary
  - historical_avg_risk  : rolling average risk score for this junction/hour
"""
from __future__ import annotations

import logging
import pickle
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import numpy as np

logger = logging.getLogger(__name__)

RISK_LABELS = ["Low", "Medium", "High"]
FEATURES = [
    "near_miss_count",
    "violation_count",
    "vehicle_count",
    "avg_ttc",
    "critical_nm_count",
    "hour_of_day",
    "day_of_week",
    "is_rush_hour",
    "historical_avg_risk",
]


class RiskPredictor:
    """
    Wraps an XGBoost (or sklearn fallback) model for junction risk prediction.
    If no saved model is found, it trains on synthetic data automatically.
    """

    def __init__(self, model_path: Optional[Path] = None):
        self.model_path = model_path
        self._model = None
        self._feature_importances: Dict[str, float] = {}
        self._load_or_train()

    # ── Public API ────────────────────────────────────────────────────────────

    def predict(self, features: Dict[str, float]) -> Dict:
        """
        Predict risk for the next RISK_WINDOW_MINUTES minutes.

        Parameters
        ----------
        features : dict  with keys matching FEATURES

        Returns
        -------
        dict with:
          risk_level   : "Low" | "Medium" | "High"
          risk_score   : float 0-1
          probabilities: {Low: p, Medium: p, High: p}
          feature_importance: {feature: importance}
          contributing_factors: [str]
        """
        x = self._build_feature_vector(features)
        proba = self._model.predict_proba([x])[0]
        risk_idx = int(np.argmax(proba))
        risk_level = RISK_LABELS[risk_idx]
        risk_score = float(proba[risk_idx])

        contributing = self._explain(features)

        return {
            "risk_level": risk_level,
            "risk_score": round(risk_score, 4),
            "probabilities": {
                RISK_LABELS[i]: round(float(p), 4) for i, p in enumerate(proba)
            },
            "feature_importance": self._feature_importances,
            "contributing_factors": contributing,
        }

    def retrain(self, training_data: List[Dict]) -> None:
        """Retrain on new labeled data."""
        X, y = self._prepare_training_data(training_data)
        self._fit(X, y)
        if self.model_path:
            self._save()

    # ── Internal ──────────────────────────────────────────────────────────────

    def _build_feature_vector(self, features: Dict[str, float]) -> List[float]:
        return [float(features.get(f, 0.0)) for f in FEATURES]

    def _load_or_train(self):
        if self.model_path and Path(self.model_path).exists():
            try:
                with open(self.model_path, "rb") as fh:
                    self._model = pickle.load(fh)
                logger.info(f"Loaded risk model from {self.model_path}")
                self._extract_importances()
                return
            except Exception as exc:
                logger.warning(f"Failed to load model ({exc}); retraining")

        logger.info("Training risk model on synthetic data …")
        X, y = self._generate_synthetic_data(n=3000)
        self._fit(X, y)
        if self.model_path:
            self._save()

    def _fit(self, X: np.ndarray, y: np.ndarray):
        try:
            from xgboost import XGBClassifier
            self._model = XGBClassifier(
                n_estimators=200,
                max_depth=4,
                learning_rate=0.1,
                use_label_encoder=False,
                eval_metric="mlogloss",
                verbosity=0,
            )
        except ImportError:
            logger.warning("xgboost not installed; falling back to RandomForest")
            from sklearn.ensemble import RandomForestClassifier
            self._model = RandomForestClassifier(n_estimators=200, random_state=42)

        self._model.fit(X, y)
        self._extract_importances()

    def _extract_importances(self):
        try:
            imps = self._model.feature_importances_
            self._feature_importances = {
                FEATURES[i]: round(float(imps[i]), 4) for i in range(len(FEATURES))
            }
        except Exception:
            self._feature_importances = {}

    def _save(self):
        Path(self.model_path).parent.mkdir(parents=True, exist_ok=True)
        with open(self.model_path, "wb") as fh:
            pickle.dump(self._model, fh)
        logger.info(f"Saved risk model → {self.model_path}")

    # ── Synthetic Training Data ───────────────────────────────────────────────

    def _generate_synthetic_data(
        self, n: int = 3000, seed: int = 42
    ) -> Tuple[np.ndarray, np.ndarray]:
        rng = np.random.default_rng(seed)
        rows = []
        labels = []

        for _ in range(n):
            nm  = rng.integers(0, 20)
            vc  = rng.integers(0, 15)
            veh = rng.integers(10, 200)
            avg_ttc = rng.uniform(0.3, 3.0) if nm > 0 else 3.0
            crit = rng.integers(0, max(nm, 1))
            hour = rng.integers(0, 24)
            dow  = rng.integers(0, 7)
            rush = 1 if hour in (7, 8, 9, 17, 18, 19) else 0
            hist = rng.uniform(0.0, 1.0)

            # Synthetic rule-based label
            score = (
                nm * 0.4
                + vc * 0.2
                + (3.0 - avg_ttc) * 0.5
                + crit * 1.2
                + rush * 2.0
                + hist * 3.0
            )
            if score < 3:
                label = 0   # Low
            elif score < 7:
                label = 1   # Medium
            else:
                label = 2   # High

            rows.append([nm, vc, veh, avg_ttc, crit, hour, dow, rush, hist])
            labels.append(label)

        return np.array(rows, dtype=float), np.array(labels, dtype=int)

    def _prepare_training_data(
        self, records: List[Dict]
    ) -> Tuple[np.ndarray, np.ndarray]:
        X, y = [], []
        label_map = {"Low": 0, "Medium": 1, "High": 2}
        for rec in records:
            X.append(self._build_feature_vector(rec))
            y.append(label_map.get(rec.get("risk_level", "Low"), 0))
        return np.array(X, dtype=float), np.array(y, dtype=int)

    # ── Explanation ───────────────────────────────────────────────────────────

    def _explain(self, features: Dict[str, float]) -> List[str]:
        factors = []
        nm = features.get("near_miss_count", 0)
        vc = features.get("violation_count", 0)
        crit = features.get("critical_nm_count", 0)
        rush = features.get("is_rush_hour", 0)
        hist = features.get("historical_avg_risk", 0)
        avg_ttc = features.get("avg_ttc", 3.0)

        if crit > 0:
            factors.append(f"{int(crit)} critical near-miss event(s) detected")
        if nm > 5:
            factors.append(f"High near-miss frequency ({int(nm)} events)")
        elif nm > 2:
            factors.append(f"Moderate near-miss frequency ({int(nm)} events)")
        if avg_ttc < 1.0:
            factors.append(f"Very low average TTC ({avg_ttc:.2f}s)")
        if vc > 3:
            factors.append(f"{int(vc)} traffic violations detected")
        if rush:
            factors.append("Peak rush-hour period")
        if hist > 0.6:
            factors.append(f"Junction historically risky at this time (avg risk {hist:.2f})")
        if not factors:
            factors.append("Normal traffic conditions")
        return factors
