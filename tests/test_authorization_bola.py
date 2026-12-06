"""Autorizacao / BOLA: um usuario autenticado so enxerga os proprios recursos."""
from conftest import ADMIN, ADMIN_PREDICTION_IDS, CLIENTE, CLIENTE_PREDICTION_ID


def test_user_cannot_read_prediction_owned_by_another_user(client, auth_headers):
    # a predicao 3 pertence a "cliente"; "admin" esta autenticado, mas nao e o dono
    response = client.get(f"/predictions/{CLIENTE_PREDICTION_ID}", headers=auth_headers(ADMIN))

    assert response.status_code == 404
    assert response.json() == {"detail": "Prediction not found"}
    # a resposta nao pode vazar o conteudo do recurso alheio
    assert "cancel my subscription" not in response.text


def test_bola_is_enforced_in_both_directions(client, auth_headers):
    headers = auth_headers(CLIENTE)

    for prediction_id in ADMIN_PREDICTION_IDS:
        response = client.get(f"/predictions/{prediction_id}", headers=headers)
        assert response.status_code == 404
        assert response.json() == {"detail": "Prediction not found"}


def test_foreign_and_nonexistent_predictions_are_indistinguishable(client, auth_headers):
    """404 identico evita que o atacante descubra quais IDs existem (enumeracao)."""
    headers = auth_headers(ADMIN)

    foreign = client.get(f"/predictions/{CLIENTE_PREDICTION_ID}", headers=headers)
    missing = client.get("/predictions/9999", headers=headers)

    assert foreign.status_code == missing.status_code == 404
    assert foreign.json() == missing.json()


def test_user_can_read_own_prediction(client, auth_headers):
    response = client.get(f"/predictions/{ADMIN_PREDICTION_IDS[0]}", headers=auth_headers(ADMIN))

    assert response.status_code == 200
    body = response.json()
    assert body["id"] == ADMIN_PREDICTION_IDS[0]
    assert body["text"] == "My laptop does not turn on after the last update."


def test_listing_returns_only_own_predictions(client, auth_headers):
    admin_list = client.get("/predictions", headers=auth_headers(ADMIN))
    cliente_list = client.get("/predictions", headers=auth_headers(CLIENTE))

    assert admin_list.status_code == cliente_list.status_code == 200
    assert sorted(p["id"] for p in admin_list.json()) == list(ADMIN_PREDICTION_IDS)
    assert [p["id"] for p in cliente_list.json()] == [CLIENTE_PREDICTION_ID]


def test_newly_created_prediction_is_not_visible_to_other_users(client, auth_headers):
    created = client.post("/predict", json={"text": "segredo do admin"}, headers=auth_headers(ADMIN))
    assert created.status_code == 201
    new_id = created.json()["id"]

    # dono acessa normalmente
    own = client.get(f"/predictions/{new_id}", headers=auth_headers(ADMIN))
    assert own.status_code == 200
    # outro usuario nao acessa nem por ID direto nem pela listagem
    other = client.get(f"/predictions/{new_id}", headers=auth_headers(CLIENTE))
    assert other.status_code == 404
    other_list = client.get("/predictions", headers=auth_headers(CLIENTE))
    assert new_id not in [p["id"] for p in other_list.json()]


def test_client_cannot_choose_the_owner_of_a_prediction(client, auth_headers):
    """Tentativa de mass assignment: forcar owner_id no body e rejeitada e nada e gravado."""
    response = client.post(
        "/predict",
        json={"text": "tentando criar em nome do admin", "owner_id": 1},
        headers=auth_headers(CLIENTE),
    )

    assert response.status_code == 422
    admin_list = client.get("/predictions", headers=auth_headers(ADMIN))
    assert all(p["text"] != "tentando criar em nome do admin" for p in admin_list.json())
