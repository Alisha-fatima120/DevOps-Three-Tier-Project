#!/bin/bash
# Runs the unit tests in a temporary container and measures the code coverage.
# The results are copied to unit-reports/, where the SonarQube stage reads them.
set -euo pipefail

NAME="unit-${BUILD_NUMBER:-manual}"

cleanup() { docker rm -f "$NAME" >/dev/null 2>&1 || true; }
trap cleanup EXIT
cleanup

docker build -t unit-tests -f tests/unit/Dockerfile .

status=0
docker run --name "$NAME" --memory 300m --network none unit-tests || status=$?

rm -rf unit-reports
docker cp "$NAME:/usr/src/reports" unit-reports || echo "No reports were created"
exit "$status"   # a failed test fails the pipeline
