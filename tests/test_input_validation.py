"""Validacao de entrada: modelos Pydantic rejeitam dados invalidos e campos extras."""
import pytest

from conftest import ADMIN
from models.prediction import MAX_TEXT_LENGTH


@pytest.fixture
def headers(auth_headers):
    return auth_headers(ADMIN)


def test_valid_payload_is_accepted(client, headers):
    response = client.post("/predict", json={"text": "My order never arrived."}, headers=headers)

    assert response.status_code == 201
    body = response.json()
    assert body["text"] == "My order never arrived."
    assert set(body) == {"id", "text", "intent", "created_at"}  # nao expoe owner_id


@pytest.mark.parametrize(
    "extra",
    [{"is_admin": True}, {"owner_id": 2}, {"id": 999}, {"intent": "Billing inquiry"}],
)
def test_extra_fields_are_rejected(client, headers, extra):
    response = client.post("/predict", json={"text": "My order never arrived.", **extra}, headers=headers)

    assert response.status_code == 422
    errors = response.json()["detail"]
    assert errors[0]["type"] == "extra_forbidden"
    assert errors[0]["loc"] == ["body", next(iter(extra))]


def test_missing_required_field_is_rejected(client, headers):
    response = client.post("/predict", json={}, headers=headers)

    assert response.status_code == 422
    assert response.json()["detail"][0]["type"] == "missing"


@pytest.mark.parametrize("bad_text", [123, None, ["a", "b"], {"k": "v"}, True])
def test_wrong_type_for_text_is_rejected(client, headers, bad_text):
    response = client.post("/predict", json={"text": bad_text}, headers=headers)

    assert response.status_code == 422


def test_empty_text_is_rejected(client, headers):
    response = client.post("/predict", json={"text": ""}, headers=headers)

    assert response.status_code == 422
    assert response.json()["detail"][0]["type"] == "string_too_short"


def test_oversized_text_is_rejected(client, headers):
    response = client.post("/predict", json={"text": "A" * (MAX_TEXT_LENGTH + 1)}, headers=headers)

    assert response.status_code == 422
    assert response.json()["detail"][0]["type"] == "string_too_long"


def test_text_at_max_length_is_accepted(client, headers):
    response = client.post("/predict", json={"text": "A" * MAX_TEXT_LENGTH}, headers=headers)

    assert response.status_code == 201


def test_malformed_json_is_rejected(client, headers):
    response = client.post(
        "/predict",
        content='{"text": "sem fechar',
        headers={**headers, "Content-Type": "application/json"},
    )

    assert response.status_code == 422


def test_non_integer_path_parameter_is_rejected(client, headers):
    response = client.get("/predictions/abc", headers=headers)

    assert response.status_code == 422
    assert response.json()["detail"][0]["type"] == "int_parsing"


def test_rejected_input_is_not_persisted(client, headers):
    before = client.get("/predictions", headers=headers).json()

    client.post("/predict", json={"text": "ok", "is_admin": True}, headers=headers)
    client.post("/predict", json={"text": ""}, headers=headers)

    assert client.get("/predictions", headers=headers).json() == before
