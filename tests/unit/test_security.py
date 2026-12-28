"""Checks the CSRF protection of both applications."""
import pytest


@pytest.mark.parametrize("tier", ["backend", "frontend"])
def test_post_without_csrf_token_is_rejected(load_app, tier):
    app = load_app(tier).app
    app.add_url_rule("/form", "form", lambda: "saved", methods=["POST"])
    response = app.test_client().post("/form")
    assert response.status_code == 400
    assert b"CSRF token is missing" in response.data


@pytest.mark.parametrize("tier", ["backend", "frontend"])
def test_secret_key_is_random(load_app, tier):
    first = load_app(tier).app.config["SECRET_KEY"]
    second = load_app(tier).app.config["SECRET_KEY"]
    assert len(first) == 64
    assert first != second


@pytest.mark.parametrize("tier", ["backend", "frontend"])
@pytest.mark.parametrize("method, path", [
    ("POST", "/api/users"), ("PUT", "/api/users/4"), ("DELETE", "/api/users/4")])
def test_users_cannot_be_changed_without_a_token(load_app, tier, method, path):
    response = load_app(tier).app.test_client().open(path, method=method, json={})
    assert response.status_code == 400
    assert b"CSRF token is missing" in response.data


def test_token_works_on_another_copy_with_the_same_key(load_app, monkeypatch):
    monkeypatch.setenv("SECRET_KEY", "key-for-this-test-only")
    first, second = (load_app("backend").app.test_client() for _ in range(2))
    token = first.get("/api/csrf").get_json()["token"]
    second.set_cookie("session", first.get_cookie("session").value)
    response = second.post("/api/users", json={}, headers={"X-CSRFToken": token})
    assert response.get_json() == {"error": "The name must have 2 to 50 characters"}
