"""Rotas protegidas: nao podem ser acessadas sem um token valido."""
import time

import jwt
import pytest

from security.auth_helpers import ALGORITHM, SECRET_KEY

PROTECTED_ROUTES = [
    ("GET", "/predictions"),
    ("GET", "/predictions/1"),
    ("POST", "/predict"),
]


def _request(client, method, path, headers=None):
    kwargs = {"headers": headers or {}}
    if method == "POST":
        kwargs["json"] = {"text": "hello"}
    return client.request(method, path, **kwargs)


@pytest.mark.parametrize("method,path", PROTECTED_ROUTES)
def test_protected_route_without_token_returns_401(client, method, path):
    response = _request(client, method, path)

    assert response.status_code == 401
    assert response.json() == {"detail": "Not authenticated"}
    assert response.headers["www-authenticate"] == "Bearer"


@pytest.mark.parametrize("method,path", PROTECTED_ROUTES)
def test_protected_route_with_garbage_token_returns_401(client, method, path):
    response = _request(client, method, path, {"Authorization": "Bearer isto.nao.e-um-jwt"})

    assert response.status_code == 401
    assert response.json() == {"detail": "Invalid credentials"}


def test_protected_route_with_wrong_auth_scheme_returns_401(client, login):
    token = login(("admin", "admin"))

    response = client.get("/predictions", headers={"Authorization": f"Basic {token}"})

    assert response.status_code == 401


def test_token_signed_with_wrong_key_is_rejected(client):
    forged = jwt.encode({"sub": "admin", "exp": time.time() + 600}, "outra-chave-de-assinatura-com-32-bytes-ou-mais", ALGORITHM)

    response = client.get("/predictions", headers={"Authorization": f"Bearer {forged}"})

    assert response.status_code == 401
    assert response.json() == {"detail": "Invalid credentials"}


def test_expired_token_is_rejected(client):
    expired = jwt.encode({"sub": "admin", "exp": time.time() - 60}, SECRET_KEY, ALGORITHM)

    response = client.get("/predictions", headers={"Authorization": f"Bearer {expired}"})

    assert response.status_code == 401
    assert response.json() == {"detail": "Invalid credentials"}


def test_unsigned_alg_none_token_is_rejected(client):
    unsigned = jwt.encode({"sub": "admin", "exp": time.time() + 600}, key=None, algorithm="none")

    response = client.get("/predictions", headers={"Authorization": f"Bearer {unsigned}"})

    assert response.status_code == 401


def test_valid_token_for_deleted_user_is_rejected(client):
    """Token corretamente assinado, mas cujo usuario nao existe mais, nao da acesso."""
    ghost = jwt.encode({"sub": "usuario-removido", "exp": time.time() + 600}, SECRET_KEY, ALGORITHM)

    response = client.get("/predictions", headers={"Authorization": f"Bearer {ghost}"})

    assert response.status_code == 401


def test_protected_route_with_valid_token_returns_200(client, auth_headers):
    response = client.get("/predictions", headers=auth_headers(("admin", "admin")))

    assert response.status_code == 200


def test_public_health_route_does_not_require_token(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"message": "Api is healthy!"}
