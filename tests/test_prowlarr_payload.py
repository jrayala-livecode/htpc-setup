import prowlarr_payload


def test_radarr_application_uses_container_names_and_movie_categories():
    schema = {
        "id": 3,
        "implementation": "Radarr",
        "configContract": "RadarrSettings",
        "fields": [
            {"name": "prowlarrUrl", "value": ""},
            {"name": "baseUrl", "value": ""},
            {"name": "apiKey", "value": ""},
            {"name": "syncCategories", "value": []},
        ],
    }
    body = prowlarr_payload.radarr_application(schema, "radarr-key")
    assert "id" not in body
    assert body["name"] == "Radarr"
    assert body["syncLevel"] == "fullSync"
    values = {field["name"]: field["value"] for field in body["fields"]}
    assert values["prowlarrUrl"] == "http://prowlarr:9696"
    assert values["baseUrl"] == "http://radarr:7878"
    assert values["apiKey"] == "radarr-key"
    assert 2040 in values["syncCategories"]
    assert 2000 in values["syncCategories"]


def test_field_value_reads_base_url():
    app = {"fields": [{"name": "baseUrl", "value": "http://radarr:7878"}]}
    assert prowlarr_payload.field_value(app, "baseUrl") == "http://radarr:7878"
    assert prowlarr_payload.field_value(app, "missing") is None
