import radarr_payload


def test_fill_fields_sets_known_names_and_drops_id():
    schema = {
        "id": 9,
        "implementation": "QBittorrent",
        "fields": [
            {"name": "host", "value": ""},
            {"name": "priority", "value": 1},
        ],
    }
    body = radarr_payload.fill_fields(schema, {"host": "qbittorrent"})
    assert "id" not in body
    assert body["implementation"] == "QBittorrent"
    assert body["fields"][0]["value"] == "qbittorrent"
    assert body["fields"][1]["value"] == 1


def test_qbit_client_uses_the_docker_network_name():
    schema = {
        "implementation": "QBittorrent",
        "configContract": "QBittorrentSettings",
        "fields": [
            {"name": "host", "value": ""},
            {"name": "port", "value": 8080},
            {"name": "username", "value": ""},
            {"name": "password", "value": ""},
            {"name": "movieCategory", "value": ""},
        ],
    }
    body = radarr_payload.qbit_client(schema, "secret")
    values = {field["name"]: field["value"] for field in body["fields"]}
    assert values["host"] == "qbittorrent"
    assert values["port"] == 8080
    assert values["username"] == "admin"
    assert values["password"] == "secret"
    assert values["movieCategory"] == "radarr"
    assert body["enable"] is True


def test_remote_path_maps_the_torrent_folder():
    assert radarr_payload.remote_path() == {
        "host": "qbittorrent",
        "remotePath": "/data/",
        "localPath": "/media/torrents/",
    }
