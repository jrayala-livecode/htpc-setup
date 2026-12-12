#!/usr/bin/env python3
"""Point a fresh Radarr at the qBittorrent container. Reads the API key from disk."""

import json
import os
import sys
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

import radarr_payload


def api_key(config_xml):
    return ET.parse(config_xml).getroot().find("ApiKey").text or ""


def request(url, key, path, method="GET", body=None):
    data = None if body is None else json.dumps(body).encode()
    headers = {"X-Api-Key": key}
    if data is not None:
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url.rstrip("/") + path, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            raw = resp.read()
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")[:300]
        raise SystemExit(f"Radarr {method} {path} -> {exc.code} {detail}") from exc
    if not raw:
        return None
    return json.loads(raw)


def ensure_client(url, key, password):
    clients = request(url, key, "/api/v3/downloadclient") or []
    if any(item.get("implementation") == "QBittorrent" for item in clients):
        print("download client already set")
        return
    schema = request(url, key, "/api/v3/downloadclient/schema")
    qbit = next(item for item in schema if item.get("implementation") == "QBittorrent")
    request(url, key, "/api/v3/downloadclient", "POST", radarr_payload.qbit_client(qbit, password))
    print("download client added")


def ensure_root(url, key):
    roots = request(url, key, "/api/v3/rootfolder") or []
    if any(item.get("path") == "/media/movies" for item in roots):
        print("root folder already set")
        return
    request(url, key, "/api/v3/rootfolder", "POST", {"path": "/media/movies"})
    print("root folder added")


def ensure_mapping(url, key):
    maps = request(url, key, "/api/v3/remotepathmapping") or []
    wanted = radarr_payload.remote_path()
    if any(item.get("host") == wanted["host"] and item.get("remotePath") == wanted["remotePath"] for item in maps):
        print("path map already set")
        return
    request(url, key, "/api/v3/remotepathmapping", "POST", wanted)
    print("path map added")


def main():
    url = os.environ.get("RADARR_URL", "http://127.0.0.1:7878")
    password = os.environ.get("QBIT_PASSWORD", "")
    config = os.environ.get("RADARR_CONFIG", "/opt/vps/radarr/config/config.xml")
    if not password:
        raise SystemExit("QBIT_PASSWORD is missing")
    key = api_key(Path(config))
    if not key:
        raise SystemExit("Radarr API key is missing")
    ensure_client(url, key, password)
    ensure_root(url, key)
    ensure_mapping(url, key)


if __name__ == "__main__":
    main()
