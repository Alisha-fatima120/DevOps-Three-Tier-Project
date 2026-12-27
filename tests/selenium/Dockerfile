# Small test image: Python, headless Chromium and its matching driver. No Selenium Grid.
FROM python:3.13-slim

RUN apt-get update && \
    apt-get install -y --no-install-recommends chromium chromium-driver fonts-liberation && \
    rm -rf /var/lib/apt/lists/* && \
    useradd --create-home tester

WORKDIR /tests
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .
RUN mkdir -p reports && chown tester reports
USER tester

ENV CHROME_BINARY=/usr/bin/chromium CHROMEDRIVER=/usr/bin/chromedriver PYTHONDONTWRITEBYTECODE=1
CMD ["pytest", "-p", "no:cacheprovider"]
