import pytest
from app import app


@pytest.fixture
def client():
    app.config["TESTING"] = True
    with app.test_client() as c:
        yield c


def test_index(client):
    r = client.get("/")
    assert r.status_code == 200
    assert "message" in r.get_json()


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.get_json()["status"] == "ok"


def test_list_items(client):
    r = client.get("/api/items")
    assert r.status_code == 200
    assert len(r.get_json()) >= 3


def test_add_item(client):
    r = client.post("/api/items", json={"name": "Grafana"})
    assert r.status_code == 201
    assert r.get_json()["name"] == "Grafana"


def test_add_item_validation(client):
    r = client.post("/api/items", json={})
    assert r.status_code == 400


def test_metrics_endpoint(client):
    client.get("/")
    r = client.get("/metrics")
    assert r.status_code == 200
    assert b"app_requests_total" in r.data
