"""Unit tests for the frontend. Calls to the backend are replaced by a mock."""
from unittest.mock import MagicMock

import pytest
import requests

USERS = [{"id": 3, "username": "Sara", "email": "sara@example.com"}]


@pytest.fixture
def client(load_app):
    return load_app("frontend").app.test_client()


def test_dashboard_page(client):
    response = client.get("/admin")
    assert response.status_code == 200
    assert b"DevOps Dashboard" in response.data


def test_users_are_passed_on_from_the_backend(client, monkeypatch):
    backend = MagicMock(status_code=200)
    backend.json.return_value = USERS
    monkeypatch.setattr(requests, "get", MagicMock(return_value=backend))

    response = client.get("/api/users")

    assert response.status_code == 200
    assert response.get_json() == USERS


def test_backend_failure_returns_unavailable(client, monkeypatch):
    monkeypatch.setattr(requests, "get", MagicMock(side_effect=requests.ConnectionError))
    response = client.get("/api/users")
    assert response.status_code == 503
    assert response.get_json() == {"error": "Backend unavailable"}


def test_health_is_passed_on_from_the_backend(client, monkeypatch):
    backend = MagicMock(status_code=200)
    backend.json.return_value = {"backend": "online"}
    monkeypatch.setattr(requests, "get", MagicMock(return_value=backend))
    assert client.get("/api/health").get_json() == {"backend": "online"}


@pytest.mark.parametrize("method, path, data", [
    ("POST", "/api/users", {"username": "Hina", "email": "hina@example.com"}),
    ("PUT", "/api/users/4", {"username": "Hina", "email": "hina@example.com"}),
    ("DELETE", "/api/users/4", None),
])
def test_changes_are_sent_with_a_backend_token(client, monkeypatch, method, path, data):
    client.application.config["WTF_CSRF_ENABLED"] = False
    session = MagicMock()
    session.get.return_value.json.return_value = {"token": "backend-token"}
    session.request.return_value = MagicMock(status_code=200, json=lambda: {"id": 4})
    monkeypatch.setattr(requests.Session, "__enter__", lambda _: session)

    response = client.open(path, method=method, json=data)

    assert response.status_code == 200
    sent = session.request.call_args
    assert sent.args == (method, "http://backend" + path)
    assert sent.kwargs["json"] == data
    assert sent.kwargs["headers"] == {"X-CSRFToken": "backend-token"}
