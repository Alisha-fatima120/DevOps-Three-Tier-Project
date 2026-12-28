# Selenium tests

Automated browser tests for the shop and the admin dashboard. They use
Python, pytest and headless Chrome, and only read data.

| File | Checks |
|---|---|
| `test_dashboard.py` | Page load, title, heading, layout, user records, navigation, browser errors |
| `test_shop.py` | Shop pages, search, categories, sorting, cart, checkout, missing pages |
| `test_api.py` | `/api/users` response, and that the table shows the same data |
| `conftest.py` | Browser setup, waits, screenshots of failed tests |

There are 27 test cases. The shop tests use a cart in the test browser and stop before
an account is created, so no records are added to the database.

## Run on your own computer

Python 3.10 or later and Google Chrome are required. Selenium finds the matching driver itself.

```bash
cd tests/selenium
pip install -r requirements.txt
BASE_URL=http://<server address> pytest
```

In Windows PowerShell, set the address first: `$env:BASE_URL = "http://<server address>"`.
Set `HEADLESS=false` in the same way to watch the browser.

## Run with Docker

From the root of the repository:

```bash
bash ci/selenium_test.sh http://<server address>
```

Without an address, the script tests the application on the same server.

## Results

- `reports/report.html`: readable report, with screenshots of failed tests
- `reports/junit.xml`: results for Jenkins
- `reports/screenshots/`: one picture for each failed browser test

With the Docker script, the same files are in `selenium-reports/`.

## Jenkins

The `Selenium Tests` stage runs after `Verify`. A failed test fails the pipeline. The
results are on the build page under **Test Result**. The stage needs the JUnit plugin.
