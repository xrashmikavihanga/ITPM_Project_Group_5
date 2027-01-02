"""Creates SYNTHETIC data, trains the tree and saves it. Run: python -m ai.train_model"""
from pathlib import Path
import joblib, numpy as np, pandas as pd
from sklearn.model_selection import train_test_split
from ai.recommendation_model import *
from ai.model_evaluation import evaluate

DATA_PATH = Path(__file__).parents[1] / "dataset" / "maintenance_training.csv"
# Invented (km, months) used only to label synthetic rows.
DEMO = dict(zip(SERVICES, [(5000, 6), (6000, 8), (15000, 12), (10000, 8), (12000, 12), (18000, 14), (30000, 20), (25000, 12)]))

def make_dataset(rows=4000, seed=42):
    rng, data = np.random.default_rng(seed), []
    for _ in range(rows):
        age = int(rng.integers(0, 16))
        km, months = int(rng.integers(0, 45000)), int(rng.integers(0, 36))
        row = dict(mileage=km + age * int(rng.integers(3000, 15000)), vehicle_age=age,
                   km_since_service=km, months_since_service=months,
                   driving_pattern=str(rng.choice(["City", "Highway", "Mixed"])),
                   fuel_type=str(rng.choice(["Petrol", "Diesel", "Hybrid", "Electric"])),
                   previous_category=str(rng.choice(SERVICES + ["None"])))
        scores = {}
        for name, (i_km, i_months) in DEMO.items():
            if row["fuel_type"] == "Electric" and name in ENGINE_ONLY:
                continue
            score = max(km / i_km, months / i_months) + rng.normal(0, 0.15)
            if row["driving_pattern"] == "City" and name == "Brake Inspection": score *= 1.3
            if row["driving_pattern"] == "Highway" and name == "Tire Rotation": score *= 1.3
            if age > 7 and name in ("Battery Inspection", "Coolant Inspection"): score *= 1.4
            if name == row["previous_category"]: score *= 0.7
            scores[name] = score
        data.append({**row, "service_category": max(scores, key=scores.get), "is_synthetic": 1})
    return pd.DataFrame(data)

def train(model_path=MODEL_PATH, data_path=DATA_PATH):
    frame = make_dataset()
    data_path.parent.mkdir(exist_ok=True)
    frame.to_csv(data_path, index=False)
    x_train, x_test, y_train, y_test = train_test_split(
        frame[FEATURES], frame.service_category, test_size=0.25, stratify=frame.service_category, random_state=42)
    model = build_pipeline().fit(x_train, y_train)
    evaluate(model, x_train, y_train, x_test, y_test)
    model_path.parent.mkdir(exist_ok=True)
    joblib.dump(model, model_path)
    return model

if __name__ == "__main__":
    train()
    print("Model saved. These scores describe SYNTHETIC data only, not real-world accuracy.")
