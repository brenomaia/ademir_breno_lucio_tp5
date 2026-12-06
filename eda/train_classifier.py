"""Reproduz o treinamento de eda_tp4.ipynb e exporta o pipeline da API."""
import hashlib
import json
from pathlib import Path

import joblib
import pandas as pd
import sklearn
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GroupShuffleSplit
from sklearn.pipeline import Pipeline

ROOT = Path(__file__).resolve().parents[1]


def main():
    data_path = ROOT / 'data/customer_support_tickets.csv'
    df = pd.read_csv(data_path).drop_duplicates().copy()
    text = df['Ticket Description'].astype('string')
    label = df['Ticket Type'].astype('string').str.lower().str.strip()
    valid = (text.notna() & text.str.strip().ne('').fillna(False)
             & label.notna() & label.ne('').fillna(False))
    X, y = text.loc[valid].astype(str), label.loc[valid].astype(str)
    emails = df.loc[valid, 'Customer Email'].astype('string').str.strip().str.lower()
    groups = pd.Series([
        'email:' + email if pd.notna(email) and email else f'sem-email:{position}'
        for position, email in enumerate(emails)
    ], index=X.index)
    train_idx, test_idx = next(GroupShuffleSplit(
        n_splits=1, test_size=0.20, random_state=42).split(X, y, groups))
    model = Pipeline([
        ('tfidf', TfidfVectorizer(ngram_range=(1, 2), min_df=2, sublinear_tf=True)),
        ('classifier', LogisticRegression(C=1.0, max_iter=1000, random_state=42)),
    ])
    model.fit(X.iloc[train_idx], y.iloc[train_idx])
    output = ROOT / 'fastapi/artifacts'
    output.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, output / 'intent_classifier.joblib', compress=3)
    metadata = {
        'source': 'eda/eda_tp4.ipynb', 'seed': 42,
        'dataset_sha256': hashlib.sha256(data_path.read_bytes()).hexdigest(),
        'scikit-learn': sklearn.__version__, 'joblib': joblib.__version__,
        'train_samples': len(train_idx), 'test_samples': len(test_idx),
        'classes': model.classes_.tolist(),
        'test_accuracy': model.score(X.iloc[test_idx], y.iloc[test_idx]),
    }
    (output / 'intent_classifier.json').write_text(
        json.dumps(metadata, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(metadata, indent=2))


if __name__ == '__main__':
    main()
