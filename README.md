# htpc-setup

The movie PC and living-room session, as a script. It reproduces the services and the controller menu. It does not copy movies, music, games, BIOS files, or passwords.

A second computer can hold the music library and the game ROMs. This one plays them and stores the movies, because the movie disk is the large one.

```mermaid
flowchart LR
  tv[Living room session]
  movies[Jellyfin Radarr qBittorrent Jellyseerr]
  switch[download-switch]
  music[Music and games on another host]
  tv --> movies
  movies --> switch
  tv -->|stream and sshfs| music
```

## What you get

| Piece | Role |
|---|---|
| Jellyfin 10.10.7 | Movies and TV on port 8096. Host networking. |
| Radarr | Movie grabs. Library root `/media/movies` inside the container. |
| qBittorrent | Download client. WebUI on 8181, container port 8080. Three-slot limit stays a Radarr/qBit setting. |
| Jellyseerr | Requests on port 5055. |
| download-switch | Pauses a stalled Radarr torrent and asks for another release. |
| XMB session | RetroArch menu that launches Jellyfin, Couchtunes, and Steam Link, then returns. |
| HDMI audio | Optional WirePlumber rule so playback prefers the TV. |

Prowlarr is not installed here. In the reference house it runs on the music computer and pushes indexers to Radarr. Add Radarr as an application inside Prowlarr after this script finishes.

## Before you run it

Mount two disks, or use two directories:

- `MEDIA_ROOT` for movies, TV, and torrent files. Default `/data/media`.
- `MUSIC_ROOT` for a music library Jellyfin can see. Default `/data/music`. The reference player uses Navidrome on the other computer, so this directory can stay empty.

Install Docker Engine and the Compose plugin. Copy `example.env` to `.env`. Set `TZ`, `JELLYFIN_URL`, and the two paths. Leave `QBIT_PASSWORD` empty until the first qBittorrent start prints a temporary password.

```sh
cp example.env .env
chmod 600 .env
sudo ./setup.sh .env
```

`setup.sh` creates the media folders, writes `/opt/vps/htpc.env`, and starts the three compose files.

## Wire Radarr to qBittorrent

```sh
docker logs qbittorrent
```

Put the temporary WebUI password in `QBIT_PASSWORD` in `.env`, then:

```sh
set -a
. ./.env
set +a
sudo --preserve-env=QBIT_PASSWORD,RADARR_URL python3 configure_radarr.py
```

That adds the download client on the Docker DNS name `qbittorrent` port 8080, category `radarr`, the movie root `/media/movies`, and the path map `/data/` to `/media/torrents/`. It does not pick a quality profile. In Radarr, use a 1080p profile and leave remux and 4K off if you want the same grabs as the reference machine.

Then in Prowlarr, add this Radarr instance so searches have indexers.

## Stalled downloads

`INSTALL_DOWNLOAD_SWITCH=1` clones [download-switch](https://github.com/jrayala-livecode/download-switch). After Radarr has written `config.xml`, copy the API key into that repo's `.env` and enable its timer. The README there has the exact unit install.

## Living room

On the machine that sits at the TV:

```sh
./living-room.sh .env
```

This installs RetroArch, the Beetle PSX core, Openbox, the XMB launcher core, and the three flatpaks. Launch lines:

- Jellyfin Desktop in TV mode, fullscreen, with the gamepad exposed to the sandbox.
- Couchtunes for Navidrome, forced to X11. Sign in once. The server URL is whatever Navidrome you run. It is not baked in.
- Steam Link with OpenGL and VAAPI disabled, which is what kept the picture usable on an old NVIDIA card left on the nouveau driver.

Set `GAMES_SSH` and `GAMES_PATH` to mount a remote PS1 folder read-only. The SSH key path defaults to `~/.ssh/id_ed25519_htpc_ps1`. No games are copied.

Set `HDMI_NODE` and `ANALOG_NODE` from `wpctl status` to prefer the TV. The reference values are specific to a GT 710 and an ALC221 codec. Do not reuse them on different hardware.

`ENABLE_AUTOLOGIN=1` and `HTPC_USER` write an SDDM drop-in for the XMB session. On some installs `/etc/sddm.conf` overrides that drop-in. Match `Session=xmb` there too. Restarting SDDM logs the current session out.

The DualShock 4 map is for a pad whose d-pad is a hat and whose SDL name is `PS4 Controller`. After Jellyfin has created a profile, the script copies `htpc-ds4.json` into that profile's `inputmaps` directory. If the profile does not exist yet, it prints where to copy the file.

## What this does not do

- It does not download movies, music, or games.
- It does not ship a BIOS.
- It does not install a current NVIDIA driver. The reference GPU is a GT 710 and stays on nouveau.
- It does not move camera footage, photos, or a Home Assistant install.
- It does not raise qBittorrent's active download cap.

## Tests

```sh
python3 -m pip install pytest
python3 -m pytest
```
