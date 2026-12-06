"""Contrato, autenticação e integração com o artefato real do TP4."""
import time

import joblib
import jwt
import pytest

from security.auth_helpers import ALGORITHM, SECRET_KEY
from services.classifier import MODEL_PATH


def test_classify_matches_saved_pipeline(client, auth_headers):
    text = 'I need a refund for my purchase'
    response = client.post('/classify', json={'text': text},
                           headers=auth_headers(('admin', 'admin')))
    assert response.status_code == 200
    model = joblib.load(MODEL_PATH)
    probabilities = model.predict_proba([text])[0]
    index = probabilities.argmax()
    assert response.json() == {
        'intent': model.classes_[index],
        'probability': pytest.approx(float(probabilities[index])),
    }
    assert 0 <= response.json()['probability'] <= 1


@pytest.mark.parametrize('token', [None, 'invalid', jwt.encode(
    {'sub': 'admin', 'exp': time.time() - 60}, SECRET_KEY, ALGORITHM),
    jwt.encode({'sub': 'admin', 'exp': time.time() + 600}, 'wrong-key' * 4, ALGORITHM)])
def test_classify_requires_valid_jwt(client, token):
    headers = {'Authorization': f'Bearer {token}'} if token else {}
    response = client.post('/classify', json={'text': 'hello'}, headers=headers)
    assert response.status_code == 401


@pytest.mark.parametrize('body', [{}, {'text': ''}, {'text': '   '},
    {'text': 'a' * 2001}, {'text': None}, {'text': 123},
    {'text': 'hello', 'owner_id': 1}])
def test_classify_rejects_invalid_body(client, auth_headers, body):
    response = client.post('/classify', json=body,
                           headers=auth_headers(('admin', 'admin')))
    assert response.status_code == 422


def test_classify_does_not_create_prediction(client, auth_headers):
    headers = auth_headers(('cliente', 'cliente123'))
    before = client.get('/predictions', headers=headers).json()
    response = client.post('/classify', json={'text': 'unseenwordxyz'}, headers=headers)
    assert response.status_code == 200
    assert client.get('/predictions', headers=headers).json() == before
