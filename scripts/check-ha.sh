#!/bin/sh
set -eu
image=${1:-grocy-ica-ha:test}
# Start the real entrypoint with fictional Supervisor options and an isolated volume.
container=$(docker run --network none -d --tmpfs /data --entrypoint sh "$image" -ec '
  echo "{}" > /data/options.json
  exec python -m bridge.ha')
trap 'docker rm -f "$container" >/dev/null' EXIT
docker exec -i "$container" python - <<'PY'
import time
from http.client import HTTPConnection

for _ in range(50):
    try:
        conn = HTTPConnection("127.0.0.1", 8099, timeout=2)
        conn.request("GET", "/", headers={"X-Forwarded-For": "172.30.32.2"})
        assert conn.getresponse().status == 403
        break
    except ConnectionRefusedError:
        time.sleep(0.2)
else:
    raise RuntimeError("Ingress did not start")
PY
docker exec -u 10001 "$container" python -m bridge summary --db /data/history/history.sqlite
