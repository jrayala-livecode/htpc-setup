"""HTTP calls for the Servarr apps. No payload decisions."""

import json
import time
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET


def xml_api_key(path):
    node = ET.parse(path).getroot().find("ApiKey")
    return "" if node is None or not node.text else node.text


def request(url, key, path, method="GET", body=None, timeout=60):
    data = None if body is None else json.dumps(body).encode()
    headers = {"X-Api-Key": key}
    if data is not None:
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url.rstrip("/") + path, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read()
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")[:300]
        raise SystemExit(f"{method} {path} -> {exc.code} {detail}") from exc
    if not raw:
        return None
    return json.loads(raw)


def form_request(url, key, path, fields, timeout=60):
    boundary = "----htpcsetupboundary"
    parts = []
    for name, value in fields:
        parts.append(
            f"--{boundary}\r\n"
            f'Content-Disposition: form-data; name="{name}"\r\n\r\n'
            f"{value}\r\n".encode()
        )
    parts.append(f"--{boundary}--\r\n".encode())
    req = urllib.request.Request(
        url.rstrip("/") + path,
        data=b"".join(parts),
        headers={
            "X-API-KEY": key,
            "Content-Type": f"multipart/form-data; boundary={boundary}",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read()
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")[:300]
        raise SystemExit(f"POST {path} -> {exc.code} {detail}") from exc
    if not raw:
        return None
    return raw.decode("utf-8", "replace")


def retry(action, attempts=15, pause=2):
    last = None
    for _ in range(attempts):
        try:
            return action()
        except urllib.error.HTTPError:
            raise
        except (urllib.error.URLError, TimeoutError, ConnectionError) as exc:
            last = exc
            time.sleep(pause)
    raise SystemExit(f"service did not answer: {last}")
