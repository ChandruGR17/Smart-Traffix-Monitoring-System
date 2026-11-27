"""
Standalone model training script.
Run with: python ml/train_risk_model.py
"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import numpy as np
import pickle
from pathlib import Path
from datetime import datetime

MODEL_DIR = Path(__file__).parent / "models"
MODEL_DIR.mkdir(parents=True, exist_ok=True)

FEATURES = [
    "near_miss_count", "violation_count", "vehicle_count",
    "avg_ttc", "critical_nm_count", "hour_of_day",
    "day_of_week", "is_rush_hour", "historical_avg_risk",
]
LABELS = ["Low", "Medium", "High"]


def generate_data(n=5000, seed=42):
    """Generate realistic synthetic training data."""
    rng = np.random.default_rng(seed)
    X, y = [], []

    for _ in range(n):
        hour = rng.integers(0, 24)
        dow  = rng.integers(0, 7)
        rush = 1 if hour in (7, 8, 9, 17, 18, 19) else 0

        # Rush hour → more vehicles and near misses
        base_nm = rng.integers(0, 8) + (rng.integers(5, 15) if rush else 0)
        nm   = int(base_nm)
        vc   = rng.integers(0, max(nm//2, 1) + 1)
        veh  = rng.integers(20, 300)
        avg_ttc = (
            rng.uniform(0.3, 1.2) if nm > 5 else
            rng.uniform(0.8, 2.0) if nm > 2 else
            rng.uniform(1.5, 3.0)
        )
        crit = rng.integers(0, max(nm, 1))
        hist = rng.uniform(0.0, 1.0)

        # Score = weighted combination
        score = (
            nm * 0.5
            + vc * 0.25
            + (3.0 - avg_ttc) * 0.6
            + crit * 1.5
            + rush * 2.5
            + hist * 3.5
        )

        label = 0 if score < 4 else (1 if score < 9 else 2)
        X.append([nm, vc, veh, avg_ttc, crit, hour, dow, rush, hist])
        y.append(label)

    return np.array(X, dtype=float), np.array(y, dtype=int)


def train():
    print(f"Traffix Risk Model Training — {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    print(f"Generating {5000} training samples …")
    X, y = generate_data(n=5000)

    # Split
    split = int(0.8 * len(X))
    X_train, X_test = X[:split], X[split:]
    y_train, y_test = y[:split], y[split:]

    try:
        from xgboost import XGBClassifier
        model = XGBClassifier(
            n_estimators=300,
            max_depth=5,
            learning_rate=0.08,
            subsample=0.8,
            colsample_bytree=0.8,
            use_label_encoder=False,
            eval_metric="mlogloss",
            verbosity=0,
            random_state=42,
        )
        model_name = "XGBoostClassifier"
    except ImportError:
        from sklearn.ensemble import GradientBoostingClassifier
        model = GradientBoostingClassifier(
            n_estimators=200, max_depth=4, learning_rate=0.1, random_state=42
        )
        model_name = "GradientBoostingClassifier"

    print(f"Training {model_name} …")
    model.fit(X_train, y_train)

    from sklearn.metrics import classification_report, accuracy_score
    y_pred = model.predict(X_test)
    acc = accuracy_score(y_test, y_pred)
    print(f"\nAccuracy: {acc:.4f}")
    print("\nClassification Report:")
    print(classification_report(y_test, y_pred, target_names=LABELS))

    # Feature importance
    print("\nFeature Importances:")
    for feat, imp in sorted(
        zip(FEATURES, model.feature_importances_),
        key=lambda x: -x[1]
    ):
        bar = "█" * int(imp * 40)
        print(f"  {feat:30s} {imp:.4f}  {bar}")

    # Save
    model_path = MODEL_DIR / "risk_model.pkl"
    with open(model_path, "wb") as f:
        pickle.dump(model, f)
    print(f"\n✅ Model saved → {model_path}")


if __name__ == "__main__":
    train()
