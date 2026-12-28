#!/bin/bash
# Checks the live application after deployment. Read-only.
set -euo pipefail

get() {   # container, URL
    docker exec "$1" python -c \
        "import sys, urllib.request as u; r = u.urlopen(sys.argv[1], timeout=10); print(r.status, r.read().decode())" "$2"
}

grep -F 'Pack your bag' <<<"$(get devops-frontend http://localhost/)" >/dev/null
echo "PASS: frontend serves the shop"

grep -F 'DevOps Dashboard' <<<"$(get devops-frontend http://localhost/admin)" >/dev/null
echo "PASS: frontend serves the admin dashboard"

grep -F 'Backend API is working!' <<<"$(get devops-backend http://localhost/api)" >/dev/null
echo "PASS: backend API responds"

records=$(get devops-frontend http://localhost/api/users | grep -o '"id":' | wc -l)
[[ "$records" -gt 0 ]]
echo "PASS: MySQL data is available through the application ($records user records)"

docker inspect -f 'MySQL container started at {{.State.StartedAt}}, volume {{(index .Mounts 0).Name}}' devops-database
