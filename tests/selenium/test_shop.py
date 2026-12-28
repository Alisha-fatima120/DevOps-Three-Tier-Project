"""Browser tests for the shop. They stop before an account is created, so no data is saved."""
import pytest
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import Select


@pytest.fixture
def shop(driver, base_url):
    """Opens the home page as a new visitor with an empty cart."""
    driver.get(base_url + "/")
    driver.delete_all_cookies()
    driver.get(base_url + "/")
    return driver


def heading(page):
    return page.find_element(By.TAG_NAME, "h1").text


def names(page):
    return [item.text for item in page.find_elements(By.CSS_SELECTOR, ".products h3")]


def add_to_cart(page, wait, base_url, product, quantity):
    page.get(f"{base_url}/product/{product}")
    Select(page.find_element(By.ID, "quantity")).select_by_visible_text(quantity)
    page.find_element(By.ID, "addToCart").click()
    wait.until(EC.url_to_be(base_url + "/cart"))


def test_home_page(shop):
    assert heading(shop) == "Pack your bag for the new semester"
    assert len(names(shop)) == 8


def test_pictures_are_loaded(shop):
    assert shop.execute_script(
        "return [...document.images].every(image => image.complete && image.naturalWidth > 0)")


def test_category(shop, wait, base_url):
    shop.find_element(By.LINK_TEXT, "Stationery").click()
    wait.until(EC.url_to_be(base_url + "/shop?category=stationery"))
    assert heading(shop) == "Stationery"
    assert len(names(shop)) == 5


def test_search(shop, wait):
    shop.find_element(By.NAME, "q").send_keys("lamp")
    shop.find_element(By.CSS_SELECTOR, ".search button").click()
    wait.until(EC.url_contains("q=lamp"))
    assert names(shop) == ["Study lamp"]


def test_sorting_by_price(shop, base_url):
    shop.get(base_url + "/shop?sort=low")
    prices = [int(price.text.replace("Rs ", "").replace(",", ""))
              for price in shop.find_elements(By.CSS_SELECTOR, ".products .price")]
    assert len(prices) == 16
    assert prices == sorted(prices)


def test_cart_total(shop, wait, base_url):
    add_to_cart(shop, wait, base_url, "mug", "2")
    assert shop.find_element(By.ID, "cartLink").text == "Cart (2)"
    assert shop.find_element(By.ID, "total").text == "Rs 1,580"


def test_product_can_be_removed(shop, wait, base_url):
    add_to_cart(shop, wait, base_url, "notebook", "1")
    shop.find_element(By.CSS_SELECTOR, ".lines button.text").click()
    wait.until(EC.text_to_be_present_in_element((By.TAG_NAME, "main"), "Your cart is empty"))


def test_checkout_asks_for_an_account(shop, wait, base_url):
    add_to_cart(shop, wait, base_url, "backpack", "1")
    shop.find_element(By.LINK_TEXT, "Go to checkout").click()
    wait.until(EC.url_to_be(base_url + "/account"))
    assert heading(shop) == "Create your account"
    assert shop.find_element(By.ID, "createAccount").is_displayed()


def test_missing_page(shop, base_url):
    shop.get(base_url + "/missing")
    assert heading(shop) == "This page is not in the bag"
