# htpc-setup

One Ubuntu machine: a movie server and a living-room session. The script installs the services and a PlayStation-style XMB menu. It does not copy movies, music, games, or passwords.

```mermaid
flowchart LR
  xmb[XMB session]
  jellyfin[Jellyfin]
  navidrome[Navidrome]
  seerr[Jellyseerr]
  radarr[Radarr]
  bazarr[Bazarr]
  prowlarr[Prowlarr]
  qbit[qBittorrent]
  xmb --> jellyfin
  xmb --> navidrome
  seerr --> jellyfin
  seerr --> radarr
  prowlarr --> radarr
  radarr --> qbit
  bazarr --> radarr
```

## What you get

| Piece | Role |
|---|---|
| Jellyfin 10.10.7 | Movies, TV, and music files. Port 8096. |
| Radarr | Movie grabs into `/media/movies`. Port 7878. |
| qBittorrent | Download client. WebUI on 8181, torrent port 6881. |
| Prowlarr | Indexers, synced to Radarr on this machine. Port 9696. |
| Bazarr | Subtitle search for Radarr movies. Port 6767. |
| Jellyseerr | Requests. Port 5055. |
| Navidrome | Music server for the menu. Port 4533. |
| download-switch | Pauses a stalled Radarr torrent and asks for another release. |
| XMB session | RetroArch menu that opens Jellyfin, music, and Steam Link, then returns. |

## Before you run it

Use Ubuntu with a desktop if you want the XMB session at the TV. Install Docker Engine and the Compose plugin.

Mount or create two directories:

- `MEDIA_ROOT` for movies, TV, and torrent files. Default `/data/media`.
- `MUSIC_ROOT` for music. Default `/data/music`.

```sh
cp example.env .env
chmod 600 .env
```

Set `TZ` to your timezone. Set `PUID` and `PGID` to the desktop account (`id`). Set `SUBTITLE_LANGUAGES` to two-letter codes. The first code is the one Bazarr treats as enough. `en` is English. `es` is Spanish. `en,es` searches English first, then Spanish.

`JELLYFIN_URL` is the address phones and the TV should use. Leave the local default until you know that address.

```sh
sudo ./setup.sh .env
```

`setup.sh` creates the library folders, starts the containers, points Prowlarr and Bazarr at Radarr, installs download-switch for `HTPC_USER`, and installs the XMB session. `sudo` from the desktop account is enough. Set `HTPC_USER` when you run the script as root another way.

Set `INSTALL_XMB=0` to skip the menu. Set `INSTALL_DOWNLOAD_SWITCH=0` to skip the stalled-download timer.

## Finish Radarr

```sh
docker logs qbittorrent
```

Put the temporary WebUI password in `QBIT_PASSWORD`, then:

```sh
set -a
. ./.env
set +a
python3 configure_radarr.py
```

That adds the download client `qbittorrent` on port 8080, category `radarr`, the movie root `/media/movies`, and the path map `/data/` to `/media/torrents/`. It also edits the HD-1080p profile so 720p and 1080p stay on and remux and 4K stay off.

## Indexers and subtitles

Open Prowlarr at `http://127.0.0.1:9696` and add an indexer. Radarr is already registered, so new indexers sync to it. Indexer accounts stay in Prowlarr. This repo does not ship any.

Bazarr is already pointed at Radarr. Subtitle providers that do not need an account are enabled on the first run: embedded tracks, YIFY, Gestdown, and Subf2m. Add OpenSubtitles.com in the Bazarr UI if you have an account.

## Requests and libraries

Open Jellyfin at `http://127.0.0.1:8096` and finish the startup wizard. Add libraries:

| Library | Path inside Jellyfin |
|---|---|
| Movies | `/media/movies` |
| TV | `/media/tv` |
| Music | `/music/library` |

Open Jellyseerr at `http://127.0.0.1:5055`. Connect it to Jellyfin, then add Radarr at `http://127.0.0.1:7878` with the Radarr API key from Settings, General. Choose the HD-1080p profile.

Open Navidrome at `http://127.0.0.1:4533` and create the admin user. Put music files in the music library folder.

From another device on your network, use this machine's address instead of `127.0.0.1`.

## Living room

Log out and choose **XMB (RetroArch)** at the login screen.

The menu driver is XMB, midnight blue, with the icon set shipped by `retroarch-assets`. Circle accepts and Cross goes back, which matches a PlayStation pad. The three items are:

- Jellyfin Desktop in TV mode, fullscreen, with the gamepad passed into the sandbox.
- Couchtunes for Navidrome, on X11. Sign in once. The server URL on this machine is `http://127.0.0.1:4533`.
- Steam Link, with OpenGL and hardware video decode off. That avoids a pink picture on older NVIDIA cards that are using the open driver. Pair it with a Steam client you already run.

`ENABLE_AUTOLOGIN=1` writes an SDDM drop-in for the XMB session. On some installs `/etc/sddm.conf` overrides that drop-in. Set `Session=xmb` there too. Restarting SDDM logs the current session out.

The DualShock 4 map is for a pad whose SDL name is `PS4 Controller`. After Jellyfin has created a profile, the script copies `htpc-ds4.json` into that profile's `inputmaps` directory. If the profile does not exist yet, the script prints where to copy the file.

Set `HDMI_NODE` and `ANALOG_NODE` from `wpctl status` on this machine, then run `./living-room.sh .env` again. Those names are different on every sound card.

The Beetle PSX core is installed. Games and BIOS files are not. Add those in RetroArch if you want them on this machine.

## What this does not do

- It does not download movies or music for you.
- It does not ship games or a BIOS.
- It does not add indexer logins. Add those in Prowlarr.
- It does not finish the Jellyfin or Navidrome account screens.
- It does not install a current NVIDIA driver.

## Tests

```sh
python3 -m pip install pytest
python3 -m pytest
```
