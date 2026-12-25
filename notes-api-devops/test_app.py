import pytest

import app as notes_app


@pytest.fixture
def client():
    notes_app.notes.clear()
    return notes_app.app.test_client()


def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json["status"] == "ok"


def test_create_list_and_delete(client):
    note = client.post("/notes", json={"text": "buy milk"}).json
    assert client.get("/notes").json == [note]
    assert client.delete(f"/notes/{note['id']}").status_code == 204
    assert client.get("/notes").json == []


def test_note_needs_text(client):
    assert client.post("/notes", json={}).status_code == 400


def test_delete_missing_note(client):
    assert client.delete("/notes/999").status_code == 404


def test_error_returns_500(client):
    assert client.get("/demo?type=error").status_code == 500


def test_metrics(client):
    client.get("/demo?type=error")
    response = client.get("/metrics")
    assert response.status_code == 200
    assert 'http_requests_total{method="GET",status="500"}' in response.text
