#!/bin/bash
# Install the living-room session: XMB menu, Jellyfin, Couchtunes, Steam Link, HDMI preference.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
ENV_FILE="${1:-$ROOT/.env}"
if [[ -f "$ENV_FILE" ]]; then
  set -a
  # shellcheck disable=SC1090
  source "$ENV_FILE"
  set +a
fi
HOME_DIR="${HTPC_HOME:-$HOME}"
LR="$ROOT/living-room"

if command -v apt-get >/dev/null 2>&1; then
  sudo apt-get update
  sudo apt-get install -y retroarch retroarch-assets libretro-beetle-psx openbox xdotool sshfs python3 gcc flatpak
fi

mkdir -p "$HOME_DIR/bin" \
  "$HOME_DIR/.config/retroarch/cores" \
  "$HOME_DIR/.config/retroarch/info" \
  "$HOME_DIR/.config/retroarch/apps" \
  "$HOME_DIR/.config/retroarch/playlists" \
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
sudo install -m 644 /tmp/xmb.desktop /usr/share/xsessions/xmb.desktop

if [[ -n "${GAMES_SSH:-}" && -n "${GAMES_PATH:-}" ]]; then
  cat > "$HOME_DIR/.config/htpc/games.env" <<EOF
GAMES_SSH=$GAMES_SSH
GAMES_PATH=$GAMES_PATH
GAMES_KEY=${GAMES_KEY:-$HOME_DIR/.ssh/id_ed25519_htpc_ps1}
EOF
  chmod 600 "$HOME_DIR/.config/htpc/games.env"
fi

if [[ -n "${HDMI_NODE:-}" && -n "${ANALOG_NODE:-}" ]]; then
  mkdir -p "$HOME_DIR/.config/wireplumber/wireplumber.conf.d"
  sed -e "s|@HDMI_NODE@|$HDMI_NODE|" -e "s|@ANALOG_NODE@|$ANALOG_NODE|" \
    "$LR/51-hdmi-default.conf" \
    > "$HOME_DIR/.config/wireplumber/wireplumber.conf.d/51-hdmi-default.conf"
  echo "Restart the audio session so HDMI becomes the default sink."
fi

flatpak remote-add --user --if-not-exists flathub https://dl.flathub.org/repo/flathub.flatpakrepo
flatpak install --user -y flathub org.jellyfin.JellyfinDesktop com.valvesoftware.SteamLink || true
flatpak install --user -y https://captechomar.github.io/Couchtunes/flatpak/couchtunes.flatpakref || true
flatpak override --user --device=all org.jellyfin.JellyfinDesktop || true
sudo flatpak override --system --env=LIBVA_DRIVER_NAME=none com.valvesoftware.SteamLink || true

map_dir=$(find "$HOME_DIR/.var/app/org.jellyfin.JellyfinDesktop" -type d -name inputmaps 2>/dev/null | head -n 1 || true)
if [[ -n "$map_dir" ]]; then
  cp "$HOME_DIR/.config/htpc/htpc-ds4.json" "$map_dir/htpc-ds4.json"
else
  echo "Open Jellyfin once, then copy ~/.config/htpc/htpc-ds4.json into that profile's inputmaps directory."
fi

if [[ "${ENABLE_AUTOLOGIN:-0}" == "1" && -n "${HTPC_USER:-}" ]]; then
  sudo tee /etc/sddm.conf.d/xmb-autologin.conf >/dev/null <<EOF
[Autologin]
User=$HTPC_USER
Session=xmb
Relogin=false
EOF
  echo "SDDM autologin drop-in written. /etc/sddm.conf wins over drop-ins on some installs. Match Session=xmb there too, then restart SDDM."
fi

echo "Living-room session installed for $HOME_DIR"
