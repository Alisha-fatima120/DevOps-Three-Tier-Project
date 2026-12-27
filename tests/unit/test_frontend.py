"""Unit tests for the frontend. Calls to the backend are replaced by a mock."""
from unittest.mock import MagicMock

import pytest
import requests

USERS = [{"id": 3, "username": "Sara", "email": "sara@example.com"}]


@pytest.fixture
def client(load_app):
    return load_app("frontend").app.test_client()


def test_dashboard_page(client):
    response = client.get("/")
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
