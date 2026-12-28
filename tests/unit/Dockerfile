# Small image for the unit tests. It is built from the repository root.
FROM python:3.13-slim

# Same path as in the SonarQube scanner, so the coverage report matches the source files
WORKDIR /usr/src

COPY backend/requirements.txt backend/
COPY frontend/requirements.txt frontend/
COPY tests/unit/requirements.txt tests/unit/
RUN for file in backend frontend tests/unit; do \
        pip install --no-cache-dir --only-binary :all: --require-hashes -r "$file/requirements.txt" || exit 1; \
    done

COPY backend/app.py backend/
COPY frontend/app.py frontend/catalog.json frontend/
COPY frontend/static frontend/static
COPY frontend/templates frontend/templates
COPY tests/unit/coverage.ini tests/unit/conftest.py tests/unit/test_backend.py tests/unit/test_frontend.py tests/unit/test_security.py tests/unit/test_store.py tests/unit/

RUN useradd --system --no-create-home tester && mkdir reports && chown tester reports
USER tester

ENV PYTHONDONTWRITEBYTECODE=1 COVERAGE_FILE=/tmp/.coverage
CMD ["pytest", "tests/unit", "-v", "-p", "no:cacheprovider", "-o", "junit_suite_name=unit", \
     "--cov=.", "--cov-config=tests/unit/coverage.ini", "--cov-report=term-missing", \
     "--cov-report=xml:reports/coverage.xml", "--junitxml=reports/junit.xml"]
