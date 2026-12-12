"""Build Radarr API bodies from a schema. No HTTP."""

import copy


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


def quality_allowed(name):
    folded = (name or "").lower()
    compact = folded.replace(" ", "").replace("_", "")
    blocked = ("remux", "2160", "4320", "br-disk", "brdisk", "raw-hd", "rawhd")
    if any(token in folded or token in compact for token in blocked):
        return False
    return "720" in folded or "1080" in folded


def _item_name(item):
    quality = item.get("quality") or {}
    if isinstance(quality, dict) and quality.get("name"):
        return quality["name"]
    return item.get("name") or ""


def _mark_qualities(item):
    children = item.get("items") or []
    cutoff = None
    if children:
        for child in children:
            found = _mark_qualities(child)
            if found is not None:
                cutoff = found
        item["allowed"] = any(bool(child.get("allowed")) for child in children)
    else:
        item["allowed"] = quality_allowed(_item_name(item))
    quality = item.get("quality") or {}
    if _item_name(item) == "Bluray-1080p" and isinstance(quality, dict) and quality.get("id") is not None:
        cutoff = quality["id"]
    return cutoff


def pick_hd1080p(profiles):
    named = []
    for profile in profiles:
        compact = profile.get("name", "").lower().replace(" ", "").replace("-", "")
        if compact in {"hd1080p"}:
            named.append(profile)
    if named:
        return named[0]
    for profile in profiles:
        name = profile.get("name", "").lower()
        if "1080" in name and "2160" not in name and "ultra" not in name:
            return profile
    return None


def apply_hd1080p(profile):
    body = copy.deepcopy(profile)
    cutoff = None
    for item in body.get("items") or []:
        found = _mark_qualities(item)
        if found is not None:
            cutoff = found
    body["upgradeAllowed"] = True
    if cutoff is not None:
        body["cutoff"] = cutoff
    return body
