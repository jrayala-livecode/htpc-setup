#!/bin/bash
# Install the XMB living-room session: RetroArch menu, Jellyfin, Couchtunes, Steam Link.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
ENV_FILE="${1:-$ROOT/.env}"
if [[ -f "$ENV_FILE" ]]; then
  set -a
  # shellcheck disable=SC1090
  source "$ENV_FILE"
  set +a
fi
LR="$ROOT/living-room"

if [[ -z "${HTPC_USER:-}" && -n "${SUDO_USER:-}" && "$SUDO_USER" != "root" ]]; then
  HTPC_USER="$SUDO_USER"
fi
if [[ -z "${HTPC_USER:-}" && "$(id -u)" -ne 0 ]]; then
  HTPC_USER="$(id -un)"
fi
if [[ -z "${HTPC_USER:-}" || "$HTPC_USER" == "root" ]]; then
  echo "Set HTPC_USER to the desktop account. The XMB session is not installed for root." >&2
  exit 1
fi
HOME_DIR="${HTPC_HOME:-$(getent passwd "$HTPC_USER" | cut -d: -f6)}"
if [[ -z "$HOME_DIR" ]]; then
  echo "No home directory for $HTPC_USER." >&2
  exit 1
fi

as_root() {
  if [[ "$(id -u)" -eq 0 ]]; then
    "$@"
  else
    sudo "$@"
  fi
}

as_user() {
  if [[ "$(id -un)" == "$HTPC_USER" ]]; then
    "$@"
  else
    # shellcheck disable=SC2086
    sudo -u "$HTPC_USER" env HOME="$HOME_DIR" USER="$HTPC_USER" LOGNAME="$HTPC_USER" \
      XDG_RUNTIME_DIR="/run/user/$(id -u "$HTPC_USER")" "$@"
  fi
}

if command -v apt-get >/dev/null 2>&1; then
  as_root apt-get update
  as_root apt-get install -y retroarch retroarch-assets libretro-beetle-psx openbox xdotool python3 gcc flatpak
  as_root apt-get install -y joystick || true
  as_root apt-get install -y steam-devices || true
fi

mkdir -p "$HOME_DIR/bin" \
  "$HOME_DIR/.config/retroarch/cores" \
  "$HOME_DIR/.config/retroarch/info" \
  "$HOME_DIR/.config/retroarch/apps" \
  "$HOME_DIR/.config/retroarch/playlists" \
  "$HOME_DIR/.config/retroarch/autoconfig" \
  "$HOME_DIR/.config/htpc"

install -m 755 "$LR/bin/start-xmb.sh" "$LR/bin/xmb-session.sh" "$LR/bin/xmb-fill.sh" "$HOME_DIR/bin/"
python3 - "$HOME_DIR" "$LR" <<'PY'
import pathlib, sys
home, src = sys.argv[1:]
root = pathlib.Path(src)
for path in root.rglob("*"):
    if not path.is_file() or path.parent.name == "bin":
        continue
    text = path.read_text(encoding="utf-8").replace("@HOME@", home)
    if path.name == "51-hdmi-default.conf":
        continue
    if path.parent.name == "apps":
        dest = pathlib.Path(home, ".config/retroarch/apps", path.name)
    elif path.name == "Apps.lpl":
        dest = pathlib.Path(home, ".config/retroarch/playlists", path.name)
    elif path.name == "xmb.desktop":
        dest = pathlib.Path("/tmp/xmb.desktop")
    elif path.name == "xmb_launch_libretro.info":
        dest = pathlib.Path(home, ".config/retroarch/info", path.name)
    elif path.name == "htpc-ds4.json":
        dest = pathlib.Path(home, ".config/htpc", path.name)
    else:
        continue
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(text, encoding="utf-8")
PY
gcc -shared -fPIC -o "$HOME_DIR/.config/retroarch/cores/xmb_launch_libretro.so" "$LR/xmb_launch.c"
python3 "$ROOT/xmb_config.py" "$HOME_DIR/.config/retroarch/retroarch.cfg" "$HOME_DIR"
as_root install -m 644 /tmp/xmb.desktop /usr/share/xsessions/xmb.desktop

if [[ -n "${HDMI_NODE:-}" && -n "${ANALOG_NODE:-}" ]]; then
  mkdir -p "$HOME_DIR/.config/wireplumber/wireplumber.conf.d"
  sed -e "s|@HDMI_NODE@|$HDMI_NODE|" -e "s|@ANALOG_NODE@|$ANALOG_NODE|" \
    "$LR/51-hdmi-default.conf" \
    > "$HOME_DIR/.config/wireplumber/wireplumber.conf.d/51-hdmi-default.conf"
  echo "Restart the audio session so HDMI becomes the default sink."
fi

owned=("$HOME_DIR/bin" "$HOME_DIR/.config/retroarch" "$HOME_DIR/.config/htpc")
if [[ -d "$HOME_DIR/.config/wireplumber" ]]; then
  owned+=("$HOME_DIR/.config/wireplumber")
fi
as_root chown -R "$HTPC_USER:$HTPC_USER" "${owned[@]}"

as_user flatpak remote-add --user --if-not-exists flathub https://dl.flathub.org/repo/flathub.flatpakrepo
as_user flatpak install --user -y flathub org.jellyfin.JellyfinDesktop com.valvesoftware.SteamLink || true
as_user flatpak install --user -y https://captechomar.github.io/Couchtunes/flatpak/couchtunes.flatpakref || true
as_user flatpak override --user --device=all org.jellyfin.JellyfinDesktop || true
as_root flatpak override --system --env=LIBVA_DRIVER_NAME=none com.valvesoftware.SteamLink || true

map_dir="$(as_user find "$HOME_DIR/.var/app/org.jellyfin.JellyfinDesktop" -type d -name inputmaps 2>/dev/null | head -n 1 || true)"
if [[ -n "$map_dir" ]]; then
  as_user cp "$HOME_DIR/.config/htpc/htpc-ds4.json" "$map_dir/htpc-ds4.json"
else
  echo "Open Jellyfin once, then copy $HOME_DIR/.config/htpc/htpc-ds4.json into that profile's inputmaps directory."
fi

if [[ "${ENABLE_AUTOLOGIN:-0}" == "1" ]]; then
  as_root tee /etc/sddm.conf.d/xmb-autologin.conf >/dev/null <<EOF
[Autologin]
User=$HTPC_USER
Session=xmb
Relogin=false
EOF
  echo "SDDM autologin drop-in written. If /etc/sddm.conf sets another Session, change that to xmb too, then restart SDDM."
fi

echo "XMB session installed for $HTPC_USER. Log out and pick XMB (RetroArch)."
