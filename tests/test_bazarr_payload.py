import json

import pytest

import bazarr_payload


def test_api_key_reads_only_the_auth_section():
    text = "general:\n  apikey: no\nauth:\n  type: null\n  apikey: 'abc123'\n"
    assert bazarr_payload.api_key(text) == "abc123"


def test_language_codes_keep_order_and_reject_regions():
    assert bazarr_payload.language_codes(" en, es ") == ["en", "es"]
    with pytest.raises(SystemExit):
        bazarr_payload.language_codes("pt-BR")


def test_profile_field_is_one_json_list_and_stops_at_the_first_language():
    name, raw = bazarr_payload.profile_field(["en", "es"])
    profiles = json.loads(raw)
    assert name == "languages-profiles"
    assert profiles[0]["profileId"] == 1
    assert profiles[0]["cutoff"] == 1
    assert [item["language"] for item in profiles[0]["items"]] == ["en", "es"]
    assert ("settings-general-enabled_providers", "yifysubtitles") in bazarr_payload.provider_fields()
    fields = bazarr_payload.connection_fields("secret")
    assert ("settings-radarr-ip", "radarr") in fields
    assert ("settings-radarr-apikey", "secret") in fields
