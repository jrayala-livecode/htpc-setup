#!/bin/bash
# Install the movie server and the XMB living-room session on this machine.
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
: "${INSTALL_XMB:=1}"
: "${SUBTITLE_LANGUAGES:=en}"

if [[ "$(id -u)" -ne 0 ]]; then
  echo "Run this with sudo from the desktop account." >&2
  exit 1
fi
if ! command -v docker >/dev/null 2>&1; then
  echo "Docker is not installed. Install Docker Engine and the Compose plugin, then run this again." >&2
  exit 1
fi
if [[ ! -d "$MEDIA_ROOT" || ! -d "$MUSIC_ROOT" ]]; then
  echo "Create or mount $MEDIA_ROOT and $MUSIC_ROOT first." >&2
  exit 1
fi

install -d -o "$PUID" -g "$PGID" -m 775 \
  "$MEDIA_ROOT/movies" \
  "$MEDIA_ROOT/tv" \
  "$MEDIA_ROOT/torrents/completed" \
  "$MEDIA_ROOT/torrents/incomplete" \
  "$MUSIC_ROOT/library"
install -d -m 755 \
  /opt/vps/jellyfin/config \
  /opt/vps/jellyseerr/config \
  /opt/vps/qbittorrent/config \
  /opt/vps/radarr/config \
  /opt/vps/prowlarr/config \
  /opt/vps/bazarr/config
install -d -o "$PUID" -g "$PGID" -m 775 /opt/vps/navidrome/data
install -m 600 "$ENV_FILE" /opt/vps/htpc.env

up() {
  docker compose --env-file /opt/vps/htpc.env -f "$1" up -d
}
up "$ROOT/compose/arr.yml"
up "$ROOT/compose/prowlarr.yml"
up "$ROOT/compose/bazarr.yml"
up "$ROOT/compose/jellyfin.yml"
up "$ROOT/compose/jellyseerr.yml"
up "$ROOT/compose/navidrome.yml"

wait_any() {
  local i path
  for i in $(seq 1 90); do
    for path in "$@"; do
      if [[ -f "$path" ]]; then
        return 0
      fi
    done
    sleep 2
  done
  return 1
}

if wait_any /opt/vps/radarr/config/config.xml && wait_any /opt/vps/prowlarr/config/config.xml; then
  python3 "$ROOT/configure_prowlarr.py" || echo "Prowlarr did not link Radarr yet. Re-run: python3 $ROOT/configure_prowlarr.py"
else
  echo "Radarr or Prowlarr is still writing its API key. Re-run: python3 $ROOT/configure_prowlarr.py"
fi

if wait_any /opt/vps/bazarr/config/config/config.yaml /opt/vps/bazarr/config/config.yaml; then
  SUBTITLE_LANGUAGES="$SUBTITLE_LANGUAGES" python3 "$ROOT/configure_bazarr.py" \
    || echo "Bazarr did not finish. Re-run: SUBTITLE_LANGUAGES=$SUBTITLE_LANGUAGES python3 $ROOT/configure_bazarr.py"
else
  echo "Bazarr is still starting. Re-run: SUBTITLE_LANGUAGES=$SUBTITLE_LANGUAGES python3 $ROOT/configure_bazarr.py"
fi

desktop_user() {
  if [[ -n "${HTPC_USER:-}" ]]; then
    printf '%s\n' "$HTPC_USER"
  elif [[ -n "${SUDO_USER:-}" && "$SUDO_USER" != "root" ]]; then
    printf '%s\n' "$SUDO_USER"
  else
    printf '%s\n' ""
  fi
}

if [[ "$INSTALL_DOWNLOAD_SWITCH" == "1" ]]; then
  SWITCH_USER="$(desktop_user)"
  if [[ -z "$SWITCH_USER" ]]; then
    echo "Set HTPC_USER to the desktop account so download-switch can install its timer."
  else
    SWITCH_HOME="$(getent passwd "$SWITCH_USER" | cut -d: -f6)"
    SWITCH_UID="$(id -u "$SWITCH_USER")"
    SWITCH_DEST="${SWITCH_HOME}/download-switch"
    if [[ ! -d "$SWITCH_DEST/.git" ]]; then
      sudo -u "$SWITCH_USER" git clone https://github.com/jrayala-livecode/download-switch.git "$SWITCH_DEST" \
        || echo "download-switch was not cloned. Re-run setup when this machine can reach GitHub."
    fi
    if [[ -d "$SWITCH_DEST/.git" && -f /opt/vps/radarr/config/config.xml ]]; then
      if python3 - "$SWITCH_DEST" /opt/vps/radarr/config/config.xml <<'PY'
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
dest, config = sys.argv[1:]
node = ET.parse(config).getroot().find("ApiKey")
key = "" if node is None or not node.text else node.text
if not key:
    raise SystemExit("Radarr API key was empty")
path = Path(dest) / ".env"
path.write_text(
    "RADARR_URL=http://127.0.0.1:7878\n"
    f"RADARR_API_KEY={key}\n"
    "QBIT_CONTAINER=qbittorrent\n",
    encoding="utf-8",
)
path.chmod(0o600)
PY
      then
        chown "$SWITCH_USER:$SWITCH_USER" "$SWITCH_DEST/.env"
        chmod 600 "$SWITCH_DEST/.env"
        sudo -u "$SWITCH_USER" mkdir -p "$SWITCH_HOME/.config/systemd/user"
        sudo -u "$SWITCH_USER" cp "$SWITCH_DEST/download-switch.service" "$SWITCH_DEST/download-switch.timer" \
          "$SWITCH_HOME/.config/systemd/user/"
        loginctl enable-linger "$SWITCH_USER" || true
        systemctl start "user@${SWITCH_UID}.service" || true
        if ! sudo -u "$SWITCH_USER" env XDG_RUNTIME_DIR="/run/user/${SWITCH_UID}" systemctl --user daemon-reload \
          || ! sudo -u "$SWITCH_USER" env XDG_RUNTIME_DIR="/run/user/${SWITCH_UID}" systemctl --user enable --now download-switch.timer; then
          echo "download-switch is cloned. Enable its timer from the desktop account. The download-switch README has the unit commands."
        fi
      else
        echo "Radarr API key was not ready. Re-run setup so download-switch can start its timer."
      fi
    fi
  fi
fi

if [[ "${INSTALL_XMB}" == "1" ]]; then
  bash "$ROOT/living-room.sh" "$ENV_FILE"
fi

cat <<EOF
Stack is up on this machine.
Jellyfin      $JELLYFIN_URL
Radarr        http://127.0.0.1:7878
qBittorrent   http://127.0.0.1:8181
Prowlarr      http://127.0.0.1:9696
Bazarr        http://127.0.0.1:6767
Jellyseerr    http://127.0.0.1:5055
Navidrome     http://127.0.0.1:4533

From another device, use this machine's address instead of 127.0.0.1.
Read the temporary qBittorrent password: docker logs qbittorrent
Put it in QBIT_PASSWORD, then:
  set -a; . $ENV_FILE; set +a
  python3 $ROOT/configure_radarr.py
Add an indexer in Prowlarr. It already syncs to Radarr.
Finish Jellyfin and Jellyseerr in the browser. Sign in to Navidrome once, then open Music from the XMB with http://127.0.0.1:4533.
EOF
