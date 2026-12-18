"""Download a list from the Proxima Cloud CRM data export API as JSON.

Set CRM_URL, CRM_API_USER and CRM_API_PASSWORD, then run:
    python3 export.py api_get_users_json
    python3 export.py api_get_tasks_json 2026-08-01 2026-08-31
"""
import json
import os
import sys
import time
import urllib.request

BASE = os.environ["CRM_URL"].rstrip("/") + "/crm-api"


def call(method, path, body=None, token=None):
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    data = json.dumps(body).encode() if body is not None else None
    request = urllib.request.Request(BASE + path, data, headers, method=method)
    with urllib.request.urlopen(request, timeout=60) as response:
        return json.load(response)


def export(function, date_from=None, date_till=None, wait=3, attempts=200):
    token = call("POST", "/login", {
        "username": os.environ["CRM_API_USER"],
        "password": os.environ["CRM_API_PASSWORD"],
    })["token"]

    body = {"function": function, "format": "json"}
    if date_from:
        body["arguments"] = {"date_from": date_from, "date_till": date_till}
    job = call("POST", "/db-function/run", body, token)["job_id"]

    for _ in range(attempts):
        state = call("GET", f"/db-function/status/{job}", token=token)
        if state["status"] == 3:
            break
        if state["status"] == 4:
            raise RuntimeError(f"Job {job} failed. Start a new one.")
        time.sleep(wait)
    else:
        raise TimeoutError(f"Job {job} is still not finished.")

    records = []
    for batch in range(1, state["batch_count"] + 1):
        path = f"/db-function/result/{job}?batch={batch}"
        records += call("GET", path, token=token)
    return records


if __name__ == "__main__":
    if len(sys.argv) not in (2, 4):
        sys.exit(__doc__)
    json.dump(export(*sys.argv[1:]), sys.stdout, ensure_ascii=False, indent=2)
