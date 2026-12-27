"""Browser tests for the dashboard of the deployed application. They only read data."""
import pytest
from selenium.webdriver.common.by import By

USERS = {
    "Alisha": "alisha@example.com",
    "Ahmed": "ahmed@example.com",
    "Sara": "sara@example.com",
}


def texts(root, selector):
    return [element.text.strip() for element in root.find_elements(By.CSS_SELECTOR, selector)]


def user_rows(page):
    """The table as a list of rows: [id, username, email, status]."""
    return [texts(row, "td") for row in page.find_elements(By.CSS_SELECTOR, "#userTable tr")]


def test_homepage_loads(dashboard, base_url):
    assert dashboard.current_url == base_url + "/"
    assert dashboard.execute_script("return document.readyState") == "complete"


def test_page_title(dashboard):
    assert dashboard.title == "DevOps Dashboard"


def test_main_heading(dashboard):
    assert dashboard.find_element(By.CSS_SELECTOR, ".header h1").text == "Dashboard Overview"


def test_frontend_layout(dashboard):
    assert dashboard.find_element(By.CSS_SELECTOR, "aside.sidebar").is_displayed()
    assert texts(dashboard, ".cards .card p") == ["Total Users", "Backend Status", "Database Status"]
    assert texts(dashboard, "#users th") == ["ID", "Username", "Email", "Status"]
    assert texts(dashboard, ".service h3") == ["Frontend", "Backend", "Database"]


def test_user_records_displayed(dashboard):
    rows = user_rows(dashboard)
    assert rows and all(len(row) == 4 for row in rows), f"No user records in the table: {rows}"
    assert dashboard.find_element(By.ID, "totalUsers").text == str(len(rows))


@pytest.mark.parametrize("name", USERS)
def test_user_is_listed(dashboard, name):
    listed = {row[1]: row[2] for row in user_rows(dashboard) if len(row) == 4}
    assert listed.get(name) == USERS[name]


@pytest.mark.parametrize("link, target", [
    ("Dashboard", None),
    ("User Management", "users"),
    ("Infrastructure", "services"),
    ("Database", "database"),
])
def test_navigation(dashboard, wait, link, target):
    if target is None:  # the first link leads back to the top of the page
        dashboard.execute_script("window.scrollTo(0, document.body.scrollHeight)")
    dashboard.find_element(By.CSS_SELECTOR, "aside.sidebar").find_element(By.LINK_TEXT, link).click()
    if target is None:
        wait.until(lambda page: page.execute_script("return window.scrollY") == 0, "Not back at the top")
        return
    wait.until(lambda page: page.current_url.endswith("#" + target), f"The address never changed to #{target}")
    wait.until(lambda page: page.execute_script(
        "const box = document.getElementById(arguments[0]).getBoundingClientRect();"
        "return box.top >= -1 && box.top < window.innerHeight", target), f"#{target} is not in view")


def test_no_browser_errors(dashboard):
    # The application has no favicon, so a missing one is not a fault
    errors = [entry["message"] for entry in dashboard.get_log("browser")
              if entry["level"] == "SEVERE" and "favicon.ico" not in entry["message"]]
    assert errors == []
