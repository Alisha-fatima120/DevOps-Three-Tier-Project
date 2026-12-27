"""Checks of the backend API, which the frontend passes on under /api/users."""
import requests
from selenium.webdriver.common.by import By


def get_users(base_url):
    response = requests.get(base_url + "/api/users", timeout=10)
    assert response.status_code == 200, response.text[:200]
    assert response.headers["Content-Type"].startswith("application/json")
    return response.json()


def test_api_returns_users(base_url):
    users = get_users(base_url)
    assert all({"id", "username", "email"} <= user.keys() for user in users)
    assert {"Alisha", "Ahmed", "Sara"} <= {user["username"] for user in users}


def test_table_matches_api(dashboard, base_url):
    rows = dashboard.find_elements(By.CSS_SELECTOR, "#userTable tr")
    shown = [[cell.text for cell in row.find_elements(By.TAG_NAME, "td")][:3] for row in rows]
    assert shown == [[str(user["id"]), user["username"], user["email"]] for user in get_users(base_url)]
