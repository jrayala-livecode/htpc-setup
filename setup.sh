#!/bin/bash
# Lay down the movie-server containers from this repo. Does not copy a library.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
ENV_FILE="${1:-$ROOT/.env}"
if [[ ! -f "$ENV_FILE" ]]; then
  echo "Copy example.env to .env and fill it in." >&2
  exit 1
fi
set -a
# shellcheck disable=SC1090
source "$ENV_FILE"
set +a
: "${TZ:=UTC}"
: "${PUID:=1000}"
: "${PGID:=1000}"
: "${MEDIA_ROOT:=/data/media}"
: "${MUSIC_ROOT:=/data/music}"
: "${JELLYFIN_URL:=http://127.0.0.1:8096}"
: "${INSTALL_DOWNLOAD_SWITCH:=1}"

if ! command -v docker >/dev/null 2>&1; then
  echo "Docker is not installed. Install Docker Engine, then run this again." >&2
  exit 1
fi
if [[ ! -d "$MEDIA_ROOT" || ! -d "$MUSIC_ROOT" ]]; then
  echo "Mount the media disk at $MEDIA_ROOT and the music disk at $MUSIC_ROOT first." >&2
  exit 1
fi

mkdir -p "$MEDIA_ROOT"/{movies,tv,torrents/completed,torrents/incomplete}
mkdir -p /opt/vps/{arr,jellyfin/config,jellyseerr/config,qbittorrent/config,radarr/config}
install -m 600 "$ENV_FILE" /opt/vps/htpc.env

up() {
  docker compose --env-file /opt/vps/htpc.env -f "$1" up -d
}
up "$ROOT/compose/arr.yml"
up "$ROOT/compose/jellyfin.yml"
up "$ROOT/compose/jellyseerr.yml"

if [[ "$INSTALL_DOWNLOAD_SWITCH" == "1" ]]; then
  TARGET_HOME="$HOME"
  if [[ -n "${SUDO_USER:-}" ]]; then
    TARGET_HOME="$(getent passwd "$SUDO_USER" | cut -d: -f6)"
  fi
  SWITCH_HOME="${SWITCH_HOME:-$TARGET_HOME/download-switch}"
  if [[ ! -d "$SWITCH_HOME/.git" ]]; then
    git clone https://github.com/jrayala-livecode/download-switch.git "$SWITCH_HOME"
  fi
  echo "Radarr must finish its first start before download-switch can read the API key."
  echo "Then: set RADARR_API_KEY from /opt/vps/radarr/config/config.xml and enable the timer in that repo."
fi

echo "Containers are up."
echo "Jellyfin $JELLYFIN_URL  Radarr http://127.0.0.1:7878  qBittorrent http://127.0.0.1:8181  Jellyseerr http://127.0.0.1:5055"
echo "Read the temporary qBittorrent password from: docker logs qbittorrent"
echo "Put it in QBIT_PASSWORD and run: python3 $ROOT/configure_radarr.py"
