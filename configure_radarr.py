#!/usr/bin/env python3
"""Point a fresh Radarr at qBittorrent and the HD-1080p profile."""

import os
import sys
from pathlib import Path

import radarr_payload
import servarr_api


def ensure_client(url, key, password):
    clients = servarr_api.request(url, key, "/api/v3/downloadclient") or []
    if any(item.get("implementation") == "QBittorrent" for item in clients):
        print("download client already set")
        return
    schema = servarr_api.request(url, key, "/api/v3/downloadclient/schema")
    qbit = next(item for item in schema if item.get("implementation") == "QBittorrent")
    servarr_api.request(url, key, "/api/v3/downloadclient", "POST", radarr_payload.qbit_client(qbit, password))
    print("download client added")


def ensure_root(url, key):
    roots = servarr_api.request(url, key, "/api/v3/rootfolder") or []
    if any(item.get("path") == "/media/movies" for item in roots):
        print("root folder already set")
        return
    servarr_api.request(url, key, "/api/v3/rootfolder", "POST", {"path": "/media/movies"})
    print("root folder added")


def ensure_mapping(url, key):
    maps = servarr_api.request(url, key, "/api/v3/remotepathmapping") or []
    wanted = radarr_payload.remote_path()
    if any(item.get("host") == wanted["host"] and item.get("remotePath") == wanted["remotePath"] for item in maps):
        print("path map already set")
        return
    servarr_api.request(url, key, "/api/v3/remotepathmapping", "POST", wanted)
    print("path map added")


def ensure_profile(url, key):
    profiles = servarr_api.request(url, key, "/api/v3/qualityprofile") or []
    chosen = radarr_payload.pick_hd1080p(profiles)
    if not chosen:
        print("HD-1080p profile was not found. Pick a 1080p profile in Radarr and turn remux and 4K off.")
        return
    updated = radarr_payload.apply_hd1080p(chosen)
    servarr_api.request(url, key, f"/api/v3/qualityprofile/{chosen['id']}", "PUT", updated)
    print("HD-1080p profile keeps 720p and 1080p, with remux and 4K off")


def main():
    url = os.environ.get("RADARR_URL", "http://127.0.0.1:7878")
    password = os.environ.get("QBIT_PASSWORD", "")
    config = Path(os.environ.get("RADARR_CONFIG", "/opt/vps/radarr/config/config.xml"))
    if not password:
        raise SystemExit("QBIT_PASSWORD is missing")
    key = servarr_api.xml_api_key(config)
    if not key:
        raise SystemExit("Radarr API key is missing")

    def configure():
        ensure_client(url, key, password)
        ensure_root(url, key)
        ensure_mapping(url, key)
        ensure_profile(url, key)

    servarr_api.retry(configure)


if __name__ == "__main__":
    sys.exit(main())
