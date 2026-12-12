"""Bazarr settings bodies. No HTTP."""

import json

PROVIDERS = ("embeddedsubtitles", "yifysubtitles", "gestdown", "subf2m")


def api_key(text):
    section = None
    for raw in text.splitlines():
        stripped = raw.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if not raw.startswith((" ", "\t")) and stripped.endswith(":"):
            section = stripped[:-1]
            continue
        if section == "auth" and stripped.startswith("apikey:"):
            return stripped.split(":", 1)[1].strip().strip("'\"")
    return ""


def language_codes(raw):
    codes = []
    for part in (raw or "").split(","):
        code = part.strip().lower()
        if not code:
            continue
        if not code.isalpha() or not 2 <= len(code) <= 3:
            raise SystemExit(f"subtitle language codes look like en or es, not {code}")
        codes.append(code)
    if not codes:
        raise SystemExit("SUBTITLE_LANGUAGES is empty")
    return codes


def connection_fields(api_key, host="radarr", port=7878):
    return [
        ("settings-general-use_radarr", "true"),
        ("settings-radarr-ip", host),
        ("settings-radarr-port", str(port)),
        ("settings-radarr-base_url", "/"),
        ("settings-radarr-ssl", "false"),
        ("settings-radarr-apikey", api_key),
    ]


def language_fields(codes):
    return [("languages-enabled", code) for code in codes]


def provider_fields():
    return [("settings-general-enabled_providers", name) for name in PROVIDERS]


def profile_body(codes):
    items = []
    for index, code in enumerate(codes, start=1):
        items.append(
            {
                "id": index,
                "language": code,
                "hi": "False",
                "forced": "False",
                "audioExclude": "False",
                "audioOnlyInclude": "False",
                "audio_exclude": "False",
                "audio_only_include": "False",
            }
        )
    return {
        "profileId": 1,
        "name": "Default",
        "cutoff": items[0]["id"],
        "items": items,
        "mustContain": [],
        "mustNotContain": [],
        "originalFormat": 0,
        "tag": None,
    }


def profile_field(codes):
    return ("languages-profiles", json.dumps([profile_body(codes)]))


def movie_default_fields(profile_id):
    return [
        ("settings-general-movie_default_enabled", "true"),
        ("settings-general-movie_default_profile", str(profile_id)),
    ]
