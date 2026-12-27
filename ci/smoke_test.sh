#!/bin/bash
# Starts the three new images on a private network and tests them end to end.
# It never touches the running application or its database.
set -euo pipefail

TAG="$1"
REGISTRY="${REGISTRY:-alishafatima797}"
ID="ci-${BUILD_NUMBER:-local}"

cleanup() {
    docker rm -fv "$ID-frontend" "$ID-backend" "$ID-database" >/dev/null 2>&1 || true
    docker network rm "$ID-net" >/dev/null 2>&1 || true
}
trap cleanup EXIT
cleanup

# Random throwaway passwords, used only by the temporary test containers
new_password() { head -c 48 /dev/urandom | base64 | tr -dc 'A-Za-z0-9' | head -c 32; }
MYSQL_ROOT_PASSWORD=$(new_password)
MYSQL_PASSWORD=$(new_password)
DB_PASSWORD=$MYSQL_PASSWORD
export MYSQL_ROOT_PASSWORD MYSQL_PASSWORD DB_PASSWORD

docker network create "$ID-net" >/dev/null
docker run -d --name "$ID-database" --network "$ID-net" --network-alias database \
    --memory 600m -e MYSQL_ROOT_PASSWORD -e MYSQL_PASSWORD "$REGISTRY/devops-database:$TAG" \
    --innodb-buffer-pool-size=64M --performance-schema=OFF >/dev/null
docker run -d --name "$ID-backend" --network "$ID-net" --network-alias backend \
    -e DB_HOST=database -e DB_NAME=mydb -e DB_USER=db_user -e DB_PASSWORD \
    "$REGISTRY/devops-backend:$TAG" >/dev/null
docker run -d --name "$ID-frontend" --network "$ID-net" \
    "$REGISTRY/devops-frontend:$TAG" >/dev/null

sql() {
    docker exec "$ID-database" sh -c \
        'MYSQL_PWD="$MYSQL_PASSWORD" mysql -h127.0.0.1 -u"$MYSQL_USER" "$MYSQL_DATABASE" -e "$1"' _ "$1"
}

echo "Waiting for the test database..."
ready=no
for _ in $(seq 1 60); do
    if sql 'SELECT 1 FROM users LIMIT 1' >/dev/null 2>&1; then ready=yes; break; fi
    sleep 3
done
if [[ "$ready" != yes ]]; then
    echo "FAIL: database did not become ready"; docker logs --tail 20 "$ID-database"; exit 1
fi
echo "PASS: database started and the users table exists"

sql "INSERT INTO users (username, email) VALUES ('ci-user', 'ci@example.com')"

check() {   # description, container, URL, expected text
    local body
    body=$(docker exec "$2" python -c \
        "import sys, urllib.request; print(urllib.request.urlopen(sys.argv[1], timeout=10).read().decode())" "$3")
    if grep -qF "$4" <<<"$body"; then echo "PASS: $1"; else echo "FAIL: $1"; exit 1; fi
}

check "backend API responds"                       "$ID-backend"  http://localhost/api       "Backend API is working!"
check "backend reads from MySQL"                   "$ID-backend"  http://localhost/api/users "ci-user"
check "frontend serves the dashboard"              "$ID-frontend" http://localhost/          "DevOps Dashboard"
check "frontend to backend to database end to end" "$ID-frontend" http://localhost/api/users "ci-user"
echo "All smoke tests passed"
