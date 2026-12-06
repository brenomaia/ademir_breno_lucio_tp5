"""Inferência com o pipeline local, carregado uma vez por processo."""
from functools import lru_cache
from pathlib import Path

import joblib

MODEL_PATH = Path(__file__).resolve().parents[1] / 'artifacts/intent_classifier.joblib'


@lru_cache(maxsize=1)
def get_classifier():
    return joblib.load(MODEL_PATH)


def classify_text(text: str) -> dict:
    model = get_classifier()
    probabilities = model.predict_proba([text])[0]
    index = int(probabilities.argmax())
    return {'intent': str(model.classes_[index]), 'probability': float(probabilities[index])}
