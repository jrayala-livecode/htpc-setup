#!/usr/bin/env python3
"""Register this machine's Radarr inside Prowlarr so indexers sync locally."""

import os
import sys
from pathlib import Path

import prowlarr_payload
import servarr_api


def ensure_radarr(url, prowlarr_key, radarr_key, prowlarr_internal, radarr_internal):
    apps = servarr_api.request(url, prowlarr_key, "/api/v1/applications") or []
    if any(prowlarr_payload.field_value(item, "baseUrl") == radarr_internal for item in apps):
        print("Prowlarr already syncs this Radarr")
        return
    schema = servarr_api.request(url, prowlarr_key, "/api/v1/applications/schema")
    radarr = next(item for item in schema if item.get("implementation") == "Radarr")
    body = prowlarr_payload.radarr_application(radarr, radarr_key, prowlarr_internal, radarr_internal)
    servarr_api.request(url, prowlarr_key, "/api/v1/applications", "POST", body)
    print("Prowlarr will push indexers to Radarr")


def main():
    url = os.environ.get("PROWLARR_URL", "http://127.0.0.1:9696")
    prowlarr_config = Path(os.environ.get("PROWLARR_CONFIG", "/opt/vps/prowlarr/config/config.xml"))
    radarr_config = Path(os.environ.get("RADARR_CONFIG", "/opt/vps/radarr/config/config.xml"))
    prowlarr_internal = os.environ.get("PROWLARR_INTERNAL_URL", "http://prowlarr:9696")
    radarr_internal = os.environ.get("RADARR_INTERNAL_URL", "http://radarr:7878")
    prowlarr_key = servarr_api.xml_api_key(prowlarr_config)
    radarr_key = servarr_api.xml_api_key(radarr_config)
    if not prowlarr_key or not radarr_key:
        raise SystemExit("Prowlarr or Radarr API key is missing")
    servarr_api.retry(
        lambda: ensure_radarr(url, prowlarr_key, radarr_key, prowlarr_internal, radarr_internal)
    )


if __name__ == "__main__":
    sys.exit(main())
