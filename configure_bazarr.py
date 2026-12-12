#!/usr/bin/env python3
"""Point Bazarr at Radarr and a subtitle language profile."""

import os
import sys
import time
from pathlib import Path

import bazarr_payload
import servarr_api


def config_path():
    chosen = os.environ.get("BAZARR_CONFIG")
    if chosen:
        return Path(chosen)
    candidates = (
        Path("/opt/vps/bazarr/config/config/config.yaml"),
        Path("/opt/vps/bazarr/config/config.yaml"),
    )
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    return candidates[0]


def wait_api_key(path):
    for _ in range(30):
        if path.is_file():
            key = bazarr_payload.api_key(path.read_text(encoding="utf-8", errors="replace"))
            if key:
                return key
        time.sleep(2)
    raise SystemExit(f"Bazarr API key was not written in {path}")


def profiles(url, key):
    found = servarr_api.request(url, key, "/api/system/languages/profiles")
    if not isinstance(found, list):
        raise SystemExit("Bazarr did not return a language profile list")
    return found


def ensure(url, bazarr_key, radarr_key, codes):
    servarr_api.form_request(url, bazarr_key, "/api/system/settings", bazarr_payload.connection_fields(radarr_key))
    print("Bazarr is pointed at Radarr")
    existing = profiles(url, bazarr_key)
    if existing:
        print("subtitle language profile already set")
        return
    servarr_api.form_request(
        url,
        bazarr_key,
        "/api/system/settings",
        bazarr_payload.language_fields(codes) + bazarr_payload.provider_fields(),
    )
    servarr_api.form_request(
        url,
        bazarr_key,
        "/api/system/settings",
        [bazarr_payload.profile_field(codes)],
    )
    created = profiles(url, bazarr_key)
    profile_id = created[0]["profileId"] if created else 1
    servarr_api.form_request(
        url,
        bazarr_key,
        "/api/system/settings",
        bazarr_payload.movie_default_fields(profile_id),
    )
    print("Bazarr will search subtitles for new movies")


def main():
    url = os.environ.get("BAZARR_URL", "http://127.0.0.1:6767")
    radarr_config = Path(os.environ.get("RADARR_CONFIG", "/opt/vps/radarr/config/config.xml"))
    codes = bazarr_payload.language_codes(os.environ.get("SUBTITLE_LANGUAGES", "en"))
    bazarr_key = wait_api_key(config_path())
    radarr_key = servarr_api.xml_api_key(radarr_config)
    if not radarr_key:
        raise SystemExit("Radarr API key is missing")
    servarr_api.retry(lambda: ensure(url, bazarr_key, radarr_key, codes))


if __name__ == "__main__":
    sys.exit(main())
