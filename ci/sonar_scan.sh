#!/bin/bash
# Sends the source code to SonarQube Cloud and waits for the quality gate.
# Needs SONAR_TOKEN in the environment. A failed quality gate fails the pipeline.
set -euo pipefail

: "${SONAR_TOKEN:?SONAR_TOKEN is not set}"
export SONAR_TOKEN
SONAR_IMAGE="${SONAR_IMAGE:-sonarsource/sonar-scanner-cli:12.5}"
NAME="sonar-${BUILD_NUMBER:-manual}"
SOURCE=$(mktemp -d)

cleanup() { docker rm -fv "$NAME" >/dev/null 2>&1 || true; rm -rf "$SOURCE"; }
trap cleanup EXIT

# A clean clone holds only committed files, so .env files and reports are never sent
git clone -q --no-hardlinks . "$SOURCE/src"

# Add the coverage report created by the Unit Tests stage
mkdir -p "$SOURCE/src/unit-reports"
cp unit-reports/coverage.xml "$SOURCE/src/unit-reports/"

# The analysis runs in a temporary container limited to 700 MB of RAM. The Python
# and JavaScript analysers need about 1.8 GB together, so the rest goes to swap.
# Node.js takes longer than its default 15 seconds to connect on this small server.
docker create --name "$NAME" --memory 700m --memory-swap 2700m \
    -e SONAR_TOKEN -e SONAR_HOST_URL=https://sonarcloud.io \
    -e SONAR_SCANNER_OPTS="-Xmx64m" \
    -e SONAR_SCANNER_JAVA_OPTS="-Xmx768m -XX:+UseSerialGC -XX:TieredStopAtLevel=1 -XX:MinHeapFreeRatio=10 -XX:MaxHeapFreeRatio=30" \
    "$SONAR_IMAGE" -Dsonar.javascript.node.maxspace=640 -Dsonar.javascript.node.timeout=300000 \
    -Dsonar.qualitygate.wait=true -Dsonar.qualitygate.timeout=300 >/dev/null
docker cp -q "$SOURCE/src/." "$NAME:/usr/src"
docker start -a "$NAME"
