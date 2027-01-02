"""Features, preprocessing, loading and prediction for the decision tree."""
from pathlib import Path
import joblib, pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder
from sklearn.tree import DecisionTreeClassifier

MODEL_PATH = Path(__file__).parent / "artifacts" / "model.joblib"
SERVICES = ["Engine Oil Change", "Oil Filter Replacement", "Air Filter Replacement", "Tire Rotation",
            "Brake Inspection", "Battery Inspection", "Coolant Inspection", "Full Vehicle Inspection"]
ENGINE_ONLY = {"Engine Oil Change", "Oil Filter Replacement", "Air Filter Replacement"}
NUMERIC = ["mileage", "vehicle_age", "km_since_service", "months_since_service"]
CATEGORICAL = ["driving_pattern", "fuel_type", "previous_category"]
FEATURES = NUMERIC + CATEGORICAL

def build_pipeline():
    encode = ColumnTransformer([("categories", OneHotEncoder(handle_unknown="ignore"), CATEGORICAL)],
                               remainder="passthrough")  # trees need no scaling
    return Pipeline([("encode", encode),
                     ("tree", DecisionTreeClassifier(max_depth=9, min_samples_leaf=15, random_state=42))])

def load_model(path=MODEL_PATH):
    """Returns None if the file is missing or unreadable. Only load files you trained: joblib can run code."""
    try:
        return joblib.load(path)
    except Exception:
        return None

def predict(model, features):
    """Probability per service category, or {} when no usable model exists."""
    if model is None:
        return {}
    try:
        probabilities = model.predict_proba(pd.DataFrame([features])[FEATURES])[0]
        return dict(zip(model.classes_, map(float, probabilities)))
    except Exception:
        return {}
