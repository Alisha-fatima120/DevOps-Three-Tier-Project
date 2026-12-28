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
    assert response.get_json() == {"error": "Database unavailable"}


NEW_USER = {"username": " Hina ", "email": "Hina@Example.com"}


@pytest.fixture
def cursor(client, connect):
    """The mocked database cursor. CSRF has its own tests in test_security.py."""
    client.application.config["WTF_CSRF_ENABLED"] = False
    return connect.return_value.cursor.return_value


def test_health_reports_the_database(client, connect):
    health = client.get("/api/health").get_json()
    assert (health["backend"], health["database"]) == ("online", "online")
    assert health["server"]


def test_health_reports_a_database_failure(client, connect):
    connect.side_effect = mysql.connector.Error("database is down")
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.get_json()["database"] == "offline"


def test_user_is_added(client, connect, cursor):
    cursor.fetchall.side_effect = [[{"total": 3}], []]
    cursor.lastrowid = 4
    response = client.post("/api/users", json=NEW_USER)
    assert response.status_code == 201
    assert response.get_json() == {"id": 4, "username": "Hina", "email": "hina@example.com"}
    connect.return_value.commit.assert_called_once()


@pytest.mark.parametrize("data", [
    None, [], {}, {"username": "H", "email": "hina@example.com"},
    {"username": "x" * 51, "email": "hina@example.com"},
    {"username": "Hina", "email": "not-an-email"}, {"username": "Hina", "email": "a@b..com"},
])
def test_invalid_user_is_rejected(client, connect, cursor, data):
    assert client.post("/api/users", json=data).status_code == 400
    connect.assert_not_called()


def test_duplicate_email_is_rejected(client, connect, cursor):
    cursor.fetchall.side_effect = [[{"total": 3}], [{"id": 9}]]
    assert client.post("/api/users", json=NEW_USER).status_code == 409
    connect.return_value.commit.assert_not_called()
    connect.return_value.close.assert_called_once()


def test_number_of_users_is_limited(client, cursor):
    cursor.fetchall.return_value = [{"total": 200}]
    assert client.post("/api/users", json=NEW_USER).status_code == 409


def test_user_is_updated(client, cursor):
    cursor.fetchall.side_effect = [[{"email": "old@example.com"}], []]
    response = client.put("/api/users/4", json=NEW_USER)
    assert response.get_json() == {"id": 4, "username": "Hina", "email": "hina@example.com"}


def test_user_is_deleted(client, cursor):
    cursor.fetchall.return_value = [{"email": "hina@example.com"}]
    assert client.delete("/api/users/4").get_json() == {"deleted": 4}


@pytest.mark.parametrize("rows, status", [([], 404), ([{"email": "sara@example.com"}], 403)])
def test_missing_and_sample_users_are_not_deleted(client, cursor, rows, status):
    cursor.fetchall.return_value = rows
    assert client.delete("/api/users/3").status_code == status
