# Small test image: Python, headless Chromium and its matching driver. No Selenium Grid.
FROM python:3.13-slim

RUN apt-get update && \
    apt-get install -y --no-install-recommends chromium chromium-driver fonts-liberation && \
    rm -rf /var/lib/apt/lists/* && \
    useradd --create-home tester

WORKDIR /tests
COPY requirements.txt .
RUN pip install --no-cache-dir --only-binary :all: --require-hashes -r requirements.txt

COPY conftest.py pytest.ini test_api.py test_dashboard.py test_shop.py ./
RUN mkdir -p reports && chown tester reports
USER tester

ENV CHROME_BINARY=/usr/bin/chromium CHROMEDRIVER=/usr/bin/chromedriver PYTHONDONTWRITEBYTECODE=1
CMD ["pytest", "-p", "no:cacheprovider"]
