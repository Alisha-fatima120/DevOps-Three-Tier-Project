#!/bin/bash
# Scans the three images with Trivy. HIGH and CRITICAL findings are reported.
# The build fails if a CRITICAL vulnerability that already has a fix is found.
set -uo pipefail

TAG="$1"
REGISTRY="${REGISTRY:-alishafatima797}"
TRIVY_IMAGE="${TRIVY_IMAGE:-aquasec/trivy:0.69.3}"
failed=0

trivy() {
    docker run --rm -v /var/run/docker.sock:/var/run/docker.sock \
        -v trivy-cache:/root/.cache "$TRIVY_IMAGE" image --quiet --scanners vuln --timeout 15m "$@"
}

for tier in frontend backend database; do
    image="$REGISTRY/devops-$tier:$TAG"
    echo "===== $tier: full HIGH/CRITICAL report ====="
    trivy --severity HIGH,CRITICAL "$image" > "trivy-$tier.txt" || { echo "Trivy could not scan $tier"; exit 2; }
    grep -E '^Total:' "trivy-$tier.txt" || echo "No HIGH or CRITICAL findings"

    echo "===== $tier: security gate (fixable CRITICAL) ====="
    if trivy --severity CRITICAL --ignore-unfixed --exit-code 1 "$image"; then
        echo "GATE PASSED: $tier"
    else
        echo "GATE FAILED: $tier"; failed=1
    fi
done
exit "$failed"
