import base64
import json
import os
import urllib.error
import urllib.request

admin_user = os.environ["GRAFANA_ADMIN_USER"]
admin_pass = os.environ["GRAFANA_ADMIN_PASSWORD"]
viewer_user = os.environ["GRAFANA_DB_USER"]
viewer_pass = os.environ["GRAFANA_DB_PASSWORD"]

auth = base64.b64encode(f"{admin_user}:{admin_pass}".encode()).decode()
payload = json.dumps({
    "name": viewer_user,
    "email": f"{viewer_user}@local.test",
    "login": viewer_user,
    "password": viewer_pass,
    "OrgId": 1,
}).encode("utf-8")

req = urllib.request.Request(
    "http://grafana:3000/api/admin/users",
    data=payload,
    headers={
        "Content-Type": "application/json",
        "Authorization": f"Basic {auth}",
    },
    method="POST",
)

try:
    with urllib.request.urlopen(req, timeout=10) as resp:
        print(f"Usuario Viewer '{viewer_user}' creado correctamente (HTTP {resp.status}).")
except urllib.error.HTTPError as e:
    if e.code == 412:
        print(f"El usuario '{viewer_user}' ya existe. Nada que hacer.")
    else:
        print(f"Error HTTP {e.code}: {e.read().decode()}")
        raise SystemExit(1)