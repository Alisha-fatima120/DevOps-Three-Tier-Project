"""Unit tests for the backend API. The database is replaced by a mock."""
from unittest.mock import MagicMock

import mysql.connector
import pytest

USERS = [
    {"id": 1, "username": "Alisha", "email": "alisha@example.com"},
    {"id": 2, "username": "Ahmed", "email": "ahmed@example.com"},
]


@pytest.fixture
def client(load_app):
    return load_app("backend").app.test_client()


@pytest.fixture
def connect(monkeypatch):
    for name in ("DB_HOST", "DB_USER", "DB_PASSWORD", "DB_NAME"):
        monkeypatch.setenv(name, f"test-{name}")
    mock = MagicMock()
    monkeypatch.setattr(mysql.connector, "connect", mock)
    return mock


def test_status_message(client):
    response = client.get("/api")
    assert response.status_code == 200
    assert response.get_json() == {"message": "Backend API is working!"}


def test_users_are_read_from_the_database(client, connect):
    connection = connect.return_value
    connection.cursor.return_value.fetchall.return_value = USERS

    response = client.get("/api/users")

    assert response.status_code == 200
    assert response.get_json() == USERS
    connection.close.assert_called_once()


def test_connection_uses_the_environment_settings(client, connect):
    connect.return_value.cursor.return_value.fetchall.return_value = []
    client.get("/api/users")
    settings = connect.call_args.kwargs
    assert settings["host"] == "test-DB_HOST"
    assert settings["database"] == "test-DB_NAME"


def test_database_failure_returns_an_error(client, connect):
    connect.side_effect = mysql.connector.Error("database is down")
    response = client.get("/api/users")
    assert response.status_code == 500
    assert "database is down" in response.get_json()["error"]
