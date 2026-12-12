import xmb_config


def test_merge_cfg_replaces_menu_driver_and_appends_missing_keys():
    text = 'menu_driver = "ozone"\nvideo_fullscreen = "false"\n'
    merged = xmb_config.merge_cfg(text, xmb_config.xmb_updates("/home/tv"))
    assert 'menu_driver = "xmb"\n' in merged
    assert 'video_fullscreen = "true"\n' in merged
    assert 'xmb_menu_color_theme = "2"\n' in merged
    assert 'joypad_autoconfig_dir = "/home/tv/.config/retroarch/autoconfig"\n' in merged
    assert "ozone" not in merged


def test_merge_cfg_keeps_unrelated_lines():
    merged = xmb_config.merge_cfg('savefile_directory = "/games"\n', {"menu_driver": "xmb"})
    assert 'savefile_directory = "/games"\n' in merged
    assert 'menu_driver = "xmb"\n' in merged
