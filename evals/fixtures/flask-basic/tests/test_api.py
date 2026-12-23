"""Fixture tests. One of them fails on purpose (missing input validation)."""

import pytest

from app import app


@pytest.fixture()
def client():
    app.config["TESTING"] = True
    return app.test_client()


def test_get_existing_order(client):
    response = client.get("/orders/1")
    assert response.status_code == 200
    assert response.get_json()["owner"] == "alice"


def test_get_missing_order(client):
    assert client.get("/orders/999").status_code == 404


def test_rejects_negative_total(client):
    response = client.post("/orders", json={"owner": "bob", "total": -5})
    assert response.status_code == 400
