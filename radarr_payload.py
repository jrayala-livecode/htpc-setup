"""Build Radarr API bodies from a schema. No HTTP."""


def fill_fields(schema, values):
    body = {key: schema[key] for key in schema if key != "id"}
    fields = []
    for field in schema.get("fields") or []:
        item = dict(field)
        if item.get("name") in values:
            item["value"] = values[item["name"]]
        fields.append(item)
    body["fields"] = fields
    return body


def qbit_client(schema, password):
    body = fill_fields(
        schema,
        {
            "host": "qbittorrent",
            "port": 8080,
            "username": "admin",
            "password": password,
            "movieCategory": "radarr",
        },
    )
    body["name"] = "qBittorrent"
    body["enable"] = True
    return body


def remote_path():
    return {
        "host": "qbittorrent",
        "remotePath": "/data/",
        "localPath": "/media/torrents/",
    }
