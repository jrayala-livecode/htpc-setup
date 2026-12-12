"""Prowlarr application body. No HTTP."""

from radarr_payload import fill_fields

MOVIE_CATEGORIES = [2000, 2010, 2020, 2030, 2040, 2045, 2050, 2060]


def field_value(application, name):
    for field in application.get("fields") or []:
        if field.get("name") == name:
            return field.get("value")
    return None


def radarr_application(schema, api_key, prowlarr_url="http://prowlarr:9696", radarr_url="http://radarr:7878"):
    body = fill_fields(
        schema,
        {
            "prowlarrUrl": prowlarr_url,
            "baseUrl": radarr_url,
            "apiKey": api_key,
            "syncCategories": list(MOVIE_CATEGORIES),
        },
    )
    body["name"] = "Radarr"
    body["syncLevel"] = "fullSync"
    body["tags"] = body.get("tags") or []
    return body
