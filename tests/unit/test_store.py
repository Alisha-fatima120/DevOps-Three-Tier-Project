"""Unit tests for the shop pages. Calls to the backend are replaced by a mock."""
from unittest.mock import MagicMock

import pytest
import requests

NEW_CUSTOMER = {"name": "Hina Khan", "email": "hina@example.com"}


@pytest.fixture
def store(load_app):
    module = load_app("frontend")
    module.app.config["WTF_CSRF_ENABLED"] = False  # CSRF has its own tests in test_security.py
    return module


@pytest.fixture
def client(store):
    return store.app.test_client()


@pytest.fixture
def backend(store, monkeypatch):
    """Answers as if the customer was saved."""
    saved = MagicMock(return_value=({"username": "Hina Khan", "email": "hina@example.com"}, 201))
    monkeypatch.setattr(store, "send", saved)
    return saved


def text(response):
    return response.get_data(as_text=True)


@pytest.mark.parametrize("path, expected", [
    ("/", "Pack your bag"), ("/shop", "All products"), ("/product/backpack", "Campus backpack"),
    ("/cart", "Your cart is empty"), ("/account", "Create your account"),
    ("/about", "How this website works"), ("/help", "Help and delivery"),
])
def test_page(client, path, expected):
    response = client.get(path)
    assert response.status_code == 200
    assert expected in text(response)


@pytest.mark.parametrize("path", ["/missing", "/product/missing", "/shop?category=missing", "/order/ABC123"])
def test_missing_page(client, path):
    response = client.get(path)
    assert response.status_code == 404
    assert "This page is not in the bag" in text(response)


def test_missing_api_address_returns_json(client):
    assert client.get("/api/missing").get_json() == {"error": "Not found"}


def test_every_product_has_a_page_and_a_picture(store, client):
    for slug in store.PRODUCTS:
        assert client.get(f"/product/{slug}").status_code == 200
        assert client.get(f"/static/products/{slug}.svg").status_code == 200


def test_search_and_category(client):
    page = text(client.get("/shop?q=PENS"))
    assert "Gel pens" in page
    assert "Chai mug" not in page
    page = text(client.get("/shop?category=bags"))
    assert "Canvas tote" in page
    assert "Chai mug" not in page
    assert "Nothing matches" in text(client.get("/shop?q=helicopter"))


@pytest.mark.parametrize("sort, first, second", [
    ("low", "Sticky notes", "Wireless headphones"), ("high", "Wireless headphones", "Sticky notes"),
    ("name", "Campus backpack", "Wireless headphones"), ("unknown", "Campus backpack", "Canvas tote"),
])
def test_sorting(client, sort, first, second):
    page = text(client.get(f"/shop?sort={sort}"))
    assert page.index(f"<h3>{first}") < page.index(f"<h3>{second}")


def test_cart_adds_changes_and_removes(client):
    page = text(client.post("/cart/add/mug", data={"quantity": "2"}, follow_redirects=True))
    assert "Chai mug is in your cart" in page
    assert "Cart (2)" in page
    assert "Rs 1,580" in page  # two mugs and Rs 200 delivery
    page = text(client.post("/cart/change/mug", data={"quantity": "5"}, follow_redirects=True))
    assert "Rs 3,450" in page  # delivery is free from Rs 3,000
    page = text(client.post("/cart/change/mug", data={"quantity": "0"}, follow_redirects=True))
    assert "Your cart is empty" in page


@pytest.mark.parametrize("quantity, expected", [("99", 10), ("-4", 1), ("many", 1)])
def test_cart_limits_the_quantity(client, quantity, expected):
    client.post("/cart/add/mug", data={"quantity": quantity})
    assert f"Cart ({expected})" in text(client.get("/"))


def test_unknown_product_cannot_be_added(client):
    assert client.post("/cart/add/missing").status_code == 404
    client.post("/cart/change/missing", data={"quantity": "2"})
    assert "Cart (0)" in text(client.get("/"))


def test_order_from_cart_to_account(client, backend):
    assert client.get("/checkout").location == "/cart"
    client.post("/cart/add/mug", data={"quantity": "2"})
    assert client.get("/checkout").location == "/account"

    assert client.post("/account", data=NEW_CUSTOMER).location == "/checkout"
    backend.assert_called_once_with("POST", "users", {"username": "Hina Khan", "email": "hina@example.com"})
    assert "Hina Khan" in text(client.get("/checkout"))

    page = text(client.post("/checkout", follow_redirects=True))
    assert "is placed" in page
    assert "Rs 1,580" in page
    assert "Cart (0)" in page
    assert "Rs 1,580" in text(client.get("/account"))


def test_leaving_an_account(client, backend):
    assert client.post("/account", data=NEW_CUSTOMER).location == "/account"
    assert "You have not ordered anything yet" in text(client.get("/account"))
    client.post("/account/leave")
    assert "Create your account" in text(client.get("/account"))


def test_account_shows_the_message_of_the_backend(client, backend):
    backend.return_value = ({"error": "This email address is already used"}, 409)
    response = client.post("/account", data=NEW_CUSTOMER)
    assert response.status_code == 400
    assert "This email address is already used" in text(response)


def test_shop_stays_open_without_the_backend(client, backend):
    backend.side_effect = requests.ConnectionError
    response = client.post("/account", data=NEW_CUSTOMER)
    assert response.status_code == 400
    assert "Accounts are not available right now" in text(response)
    assert client.get("/shop").status_code == 200


def test_names_are_shown_as_text(client, backend):
    backend.return_value = ({"username": "<script>x</script>", "email": "x@example.com"}, 201)
    page = text(client.post("/account", data=NEW_CUSTOMER, follow_redirects=True))
    assert "<script>x" not in page
