#!/bin/bash
# Runs the browser tests against the deployed application on this server.
# Usage: selenium_test.sh [URL]. Reports are copied to selenium-reports/.
set -euo pipefail

URL="${1:-http://host.docker.internal}"
NAME="selenium-${BUILD_NUMBER:-manual}"

cleanup() { docker rm -f "$NAME" >/dev/null 2>&1 || true; }
trap cleanup EXIT
cleanup

docker build -t selenium-tests tests/selenium

status=0
docker run --name "$NAME" --memory 700m --shm-size 256m \
    --add-host host.docker.internal:host-gateway \
    -e BASE_URL="$URL" selenium-tests || status=$?

rm -rf selenium-reports
docker cp "$NAME:/tests/reports" selenium-reports || echo "No reports were created"
exit "$status"   # a failed test fails the pipeline
