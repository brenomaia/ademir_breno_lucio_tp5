"""Autenticacao: credenciais validas e invalidas em POST /auth/token."""
import jwt
import pytest

from conftest import ADMIN
from security.auth_helpers import ALGORITHM, SECRET_KEY


def test_login_valid_credentials_returns_bearer_token(client):
    response = client.post("/auth/token", data={"username": ADMIN[0], "password": ADMIN[1]})

    assert response.status_code == 200
    body = response.json()
    assert body["token_type"] == "bearer"
    # o token precisa ser um JWT valido, assinado pela API, para o usuario certo e com expiracao
    payload = jwt.decode(body["access_token"], SECRET_KEY, algorithms=[ALGORITHM])
    assert payload["sub"] == "admin"
    assert "exp" in payload


def test_login_wrong_password_is_rejected(client):
    response = client.post("/auth/token", data={"username": "admin", "password": "senha-errada"})

    assert response.status_code == 401
    assert response.json() == {"detail": "Invalid credentials"}
    assert response.headers["www-authenticate"] == "Bearer"
    assert "access_token" not in response.json()


def test_login_unknown_user_is_rejected(client):
    response = client.post("/auth/token", data={"username": "inexistente", "password": "qualquer"})

    assert response.status_code == 401
    assert response.json() == {"detail": "Invalid credentials"}


def test_login_error_does_not_reveal_whether_user_exists(client):
    """Usuario inexistente e senha errada devem ser indistinguiveis (sem enumeracao de usuarios)."""
    wrong_password = client.post("/auth/token", data={"username": "admin", "password": "errada"})
    unknown_user = client.post("/auth/token", data={"username": "fantasma", "password": "errada"})

    assert wrong_password.status_code == unknown_user.status_code == 401
    assert wrong_password.json() == unknown_user.json()


@pytest.mark.parametrize(
    "form",
    [
        {},  # sem nenhum campo
        {"username": "admin"},  # sem senha
        {"password": "admin"},  # sem usuario
    ],
)
def test_login_with_missing_fields_is_rejected(client, form):
    response = client.post("/auth/token", data=form)

    assert response.status_code == 422
    assert "access_token" not in response.json()


def test_login_sql_injection_payload_is_rejected(client):
    response = client.post("/auth/token", data={"username": "admin' OR '1'='1", "password": "' OR '1'='1"})

    assert response.status_code == 401
    assert "access_token" not in response.json()
