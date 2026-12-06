"""Rate limiting: /auth/token permite 10 requisicoes por minuto por IP."""
from conftest import ADMIN

LIMIT = 10  # deve acompanhar @limiter.limit("10/minute") em routes/auth.py


def _bad_login(client):
    return client.post("/auth/token", data={"username": "admin", "password": "errada"})


def test_requests_within_limit_are_not_blocked(client):
    statuses = [_bad_login(client).status_code for _ in range(LIMIT)]

    assert statuses == [401] * LIMIT  # processadas normalmente (credencial errada), nunca 429


def test_request_over_limit_is_blocked_with_429(client):
    for _ in range(LIMIT):
        assert _bad_login(client).status_code == 401

    blocked = _bad_login(client)

    assert blocked.status_code == 429
    body = blocked.json()
    assert "Rate limit exceeded" in body["error"]
    assert "10 per 1 minute" in body["error"]
    assert "access_token" not in body


def test_correct_credentials_are_also_blocked_once_limit_is_exceeded(client):
    """Forca bruta: depois do limite nem a senha certa passa, entao adivinhar senhas fica inviavel."""
    for _ in range(LIMIT):
        _bad_login(client)

    blocked = client.post("/auth/token", data={"username": ADMIN[0], "password": ADMIN[1]})

    assert blocked.status_code == 429
    assert "access_token" not in blocked.json()


def test_block_persists_for_subsequent_requests(client):
    for _ in range(LIMIT + 1):
        _bad_login(client)

    assert _bad_login(client).status_code == 429
    assert _bad_login(client).status_code == 429


def test_rate_limit_on_login_does_not_block_other_routes(client):
    for _ in range(LIMIT + 1):
        _bad_login(client)

    assert client.get("/health").status_code == 200
