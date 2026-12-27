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
