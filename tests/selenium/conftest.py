"""Shared setup: the browser, the admin dashboard and screenshots of failed tests."""
import base64
import logging
import os
import re
from pathlib import Path

import pytest
import pytest_html
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

BASE_URL = os.environ.get("BASE_URL", "http://localhost").rstrip("/")
TIMEOUT = 15
SCREENSHOTS = Path(os.environ.get("REPORT_DIR", "reports")) / "screenshots"
log = logging.getLogger("selenium-tests")
started = {}  # the running browser, for screenshots of failed tests


@pytest.fixture(scope="session")
def base_url():
    return BASE_URL


@pytest.fixture(scope="session")
def driver():
    """One Chrome window for the whole run. Set HEADLESS=false to watch it."""
    headless = os.environ.get("HEADLESS", "true").lower() != "false"
    options = webdriver.ChromeOptions()
    if headless:
        options.add_argument("--headless=new")
    options.add_argument("--window-size=1366,768")
    options.add_argument("--no-sandbox")  # needed inside a Docker container
    options.add_argument("--disable-dev-shm-usage")
    options.set_capability("goog:loggingPrefs", {"browser": "ALL"})
    if os.environ.get("CHROME_BINARY"):
        options.binary_location = os.environ["CHROME_BINARY"]

    # Without CHROMEDRIVER, Selenium finds or downloads a matching driver itself
    browser = webdriver.Chrome(options=options, service=Service(os.environ.get("CHROMEDRIVER")))
    browser.set_page_load_timeout(30)
    started["browser"] = browser
    log.info("Chrome %s started in %s mode, testing %s", browser.capabilities["browserVersion"],
             "headless" if headless else "normal", BASE_URL)
    yield browser
    browser.quit()


@pytest.fixture
def wait(driver):
    return WebDriverWait(driver, TIMEOUT)


@pytest.fixture
def dashboard(driver, wait):
    """Opens the dashboard and waits until the user table is no longer loading."""
    driver.get("about:blank")
    driver.get_log("browser")  # forget messages from earlier tests
    driver.get(BASE_URL + "/admin")
    wait.until(EC.visibility_of_element_located((By.ID, "userTable")), "The user table never appeared")
    wait.until_not(EC.text_to_be_present_in_element((By.ID, "userTable"), "Loading users"),
                   "The user table was still loading")
    return driver


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    """Saves a screenshot when a browser test fails and adds it to the HTML report."""
    report = (yield).get_result()
    browser = started.get("browser")
    if not report.failed or browser is None or "driver" not in item.fixturenames:
        return
    try:
        SCREENSHOTS.mkdir(parents=True, exist_ok=True)
        image = SCREENSHOTS / (re.sub(r"\W+", "_", item.name).strip("_") + ".png")
        browser.save_screenshot(str(image))
        log.error("Screenshot saved: %s", image)
        encoded = base64.b64encode(image.read_bytes()).decode()
        report.extras = [*getattr(report, "extras", []), pytest_html.extras.png(encoded)]
    except Exception as error:  # a broken browser must not hide the real failure
        log.error("No screenshot could be saved: %s", error)
