"""RetroArch lines that select the XMB menu. No install work."""


def xmb_updates(home):
    return {
        "menu_driver": "xmb",
        "xmb_theme": "0",
        "xmb_menu_color_theme": "2",
        "menu_swap_ok_cancel_buttons": "false",
        "audio_driver": "pulse",
        "audio_device": "",
        "video_fullscreen": "true",
        "input_joypad_driver": "udev",
        "joypad_autoconfig_dir": f"{home}/.config/retroarch/autoconfig",
        "config_save_on_exit": "true",
    }


def merge_cfg(text, updates):
    lines = text.splitlines()
    seen = set()
    out = []
    for line in lines:
        if "=" in line:
            key = line.split("=", 1)[0].strip()
        else:
            key = None
        if key in updates:
            out.append(f'{key} = "{updates[key]}"')
            seen.add(key)
        else:
            out.append(line)
    for key, value in updates.items():
        if key not in seen:
            out.append(f'{key} = "{value}"')
    body = "\n".join(out)
    if body:
        body += "\n"
    return body


def write_cfg(path, home):
    from pathlib import Path

    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    current = target.read_text(encoding="utf-8") if target.exists() else ""
    target.write_text(merge_cfg(current, xmb_updates(home)), encoding="utf-8")


if __name__ == "__main__":
    import sys

    write_cfg(sys.argv[1], sys.argv[2])
