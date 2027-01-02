from sklearn.dummy import DummyClassifier
from sklearn.metrics import accuracy_score, classification_report
from sklearn.model_selection import cross_val_score

def evaluate(model, x_train, y_train, x_test, y_test):
    baseline = DummyClassifier(strategy="most_frequent").fit(x_train, y_train)
    scores = {"accuracy": accuracy_score(y_test, model.predict(x_test)),
              "baseline": baseline.score(x_test, y_test),
              "cross_validation": cross_val_score(model, x_train, y_train, cv=5).mean()}
    print("SYNTHETIC DATA EVALUATION", {k: round(float(v), 3) for k, v in scores.items()})
    print(classification_report(y_test, model.predict(x_test), zero_division=0))
    return scores
