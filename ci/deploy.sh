#!/bin/bash
# Updates only the frontend and backend containers. MySQL is never restarted.
# If the health check fails, the previous images are restored.
set -euo pipefail

TAG="$1"
REGISTRY="${REGISTRY:-alishafatima797}"
ENV_FILE="${ENV_FILE:-/opt/app/.env}"

state() { docker inspect -f '{{.Id}} {{.State.StartedAt}}' devops-database; }
up() {
    FRONTEND_IMAGE="$1" BACKEND_IMAGE="$2" docker compose -p 3-tier-docker-webapp \
        --env-file "$ENV_FILE" -f docker-compose.yml -f docker-compose.deploy.yml \
        up -d --no-deps --no-build frontend backend
}
healthy() {
    for _ in $(seq 1 15); do
        if docker exec devops-frontend python -c \
            "import urllib.request as u; assert u.urlopen('http://localhost/api/users', timeout=5).status == 200" \
            >/dev/null 2>&1; then return 0; fi
        sleep 2
    done
    return 1
}

old_frontend=$(docker inspect -f '{{.Image}}' devops-frontend)
old_backend=$(docker inspect -f '{{.Image}}' devops-backend)
db_before=$(state)

docker pull "$REGISTRY/devops-frontend:$TAG"
docker pull "$REGISTRY/devops-backend:$TAG"
up "$REGISTRY/devops-frontend:$TAG" "$REGISTRY/devops-backend:$TAG"

if ! healthy; then
    echo "Health check FAILED. Restoring the previous version."
    up "$old_frontend" "$old_backend"
    exit 1
fi
[[ "$db_before" == "$(state)" ]] || { echo "ERROR: the database container changed"; exit 1; }

echo "Health check passed. The MySQL container was not restarted."
docker ps --filter name=devops- --format 'table {{.Names}}\t{{.Image}}\t{{.Status}}'
