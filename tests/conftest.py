"""Fixtures compartilhadas pelos testes de seguranca.

Cada teste recebe:
  * um banco SQLite temporario e novo (copia de um banco-modelo recriado com
    sqlite_database.create_db), entao o database.db versionado nunca e alterado
    e os testes nao dependem da ordem de execucao;
  * o rate limiter zerado, para que o limite de 10/min de /auth/token acumulado
    em um teste nao cause 429 em outro.
"""
import os
import shutil
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "fastapi"))

from fastapi.testclient import TestClient  # noqa: E402
from sqlmodel import Session, create_engine  # noqa: E402

import sqlite_database  # noqa: E402
from database import get_session  # noqa: E402
from main import app  # noqa: E402
from security.rate_limit import limiter  # noqa: E402

# Dados semeados por sqlite_populate.py
ADMIN = ("admin", "admin")
CLIENTE = ("cliente", "cliente123")
ADMIN_PREDICTION_IDS = (1, 2)
CLIENTE_PREDICTION_ID = 3


@pytest.fixture(scope="session")
def template_db(tmp_path_factory):
    """Cria uma unica vez (bcrypt e lento) um banco limpo e populado."""
    path = tmp_path_factory.mktemp("db") / "template.db"
    original = sqlite_database.DB_PATH
    sqlite_database.DB_PATH = str(path)
    try:
        sqlite_database.create_db()
    finally:
        sqlite_database.DB_PATH = original
    return path


@pytest.fixture(autouse=True)
def client(template_db, tmp_path):
    """TestClient apontando para uma copia descartavel do banco."""
    db_file = tmp_path / "test.db"
    shutil.copy(template_db, db_file)
    engine = create_engine(f"sqlite:///{db_file}", connect_args={"check_same_thread": False})

    def override_get_session():
        with Session(engine) as session:
            yield session

    app.dependency_overrides[get_session] = override_get_session
    limiter.reset()
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
    limiter.reset()
    engine.dispose()


@pytest.fixture
def login(client):
    """Faz login pelo endpoint real e devolve o access_token."""

    def _login(credentials):
        username, password = credentials
        response = client.post("/auth/token", data={"username": username, "password": password})
        assert response.status_code == 200, response.text
        return response.json()["access_token"]

    return _login


@pytest.fixture
def auth_headers(login):
    """Devolve o header Authorization de um usuario ja autenticado."""

    def _headers(credentials):
        return {"Authorization": f"Bearer {login(credentials)}"}

    return _headers
