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

# The analysis runs in a temporary container; SonarQube Cloud does the processing
docker create --name "$NAME" --memory 700m \
    -e SONAR_TOKEN -e SONAR_HOST_URL=https://sonarcloud.io \
    -e SONAR_SCANNER_JAVA_OPTS="-Xmx384m" \
    "$SONAR_IMAGE" -Dsonar.qualitygate.wait=true -Dsonar.qualitygate.timeout=300 >/dev/null
docker cp -q "$SOURCE/src/." "$NAME:/usr/src"
docker start -a "$NAME"
