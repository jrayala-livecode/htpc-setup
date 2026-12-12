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


def test_hd1080p_drops_remux_and_4k_and_sets_bluray_cutoff():
    profile = {
        "id": 4,
        "name": "HD-1080p",
        "upgradeAllowed": False,
        "cutoff": 1,
        "items": [
            {"quality": {"id": 4, "name": "HDTV-720p"}, "items": [], "allowed": False},
            {
                "name": "WEB 1080p",
                "items": [
                    {"quality": {"id": 14, "name": "WEBDL-1080p"}, "items": [], "allowed": False},
                    {"quality": {"id": 15, "name": "WEBRip-1080p"}, "items": [], "allowed": False},
                ],
                "allowed": False,
            },
            {"quality": {"id": 19, "name": "Bluray-1080p"}, "items": [], "allowed": False},
            {"quality": {"id": 30, "name": "Remux-1080p"}, "items": [], "allowed": True},
            {"quality": {"id": 31, "name": "Bluray-2160p"}, "items": [], "allowed": True},
        ],
    }
    updated = radarr_payload.apply_hd1080p(profile)
    assert profile["items"][3]["allowed"] is True
    names = {}

    def walk(items):
        for item in items:
            quality = item.get("quality") or {}
            if quality.get("name"):
                names[quality["name"]] = item["allowed"]
            walk(item.get("items") or [])

    walk(updated["items"])
    assert names["HDTV-720p"] is True
    assert names["WEBDL-1080p"] is True
    assert names["Bluray-1080p"] is True
    assert names["Remux-1080p"] is False
    assert names["Bluray-2160p"] is False
    assert updated["items"][1]["allowed"] is True
    assert updated["cutoff"] == 19
    assert updated["upgradeAllowed"] is True


def test_pick_hd1080p_prefers_the_named_profile():
    profiles = [{"name": "Ultra-HD", "id": 5}, {"name": "HD-1080p", "id": 4}]
    assert radarr_payload.pick_hd1080p(profiles)["id"] == 4
    assert radarr_payload.pick_hd1080p([{"name": "Any"}]) is None
