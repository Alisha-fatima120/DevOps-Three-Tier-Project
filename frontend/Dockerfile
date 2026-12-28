FROM python:3.13-slim

WORKDIR /app

# Install only the exact, checksum-verified versions listed in requirements.txt
COPY requirements.txt .
RUN pip install --no-cache-dir --only-binary :all: --require-hashes -r requirements.txt

# Copy only the files the application needs
COPY app.py catalog.json ./
COPY templates ./templates
COPY static ./static

# Run as an unprivileged user instead of root
RUN useradd --system --no-create-home appuser
USER appuser

# Waitress is a production web server. It must accept connections from other containers.
CMD ["waitress-serve", "--host=0.0.0.0", "--port=80", "app:app"]
