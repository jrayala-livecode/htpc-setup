#!/bin/bash
export SDL_JOYSTICK_HIDAPI=1
export SDL_GAMECONTROLLER_ALLOW_STEAM=1
if [[ -f "$HOME/.config/htpc/games.env" ]]; then
  # shellcheck disable=SC1091
  source "$HOME/.config/htpc/games.env"
fi
if [[ -n "${GAMES_SSH:-}" && -n "${GAMES_PATH:-}" ]]; then
  mkdir -p "$HOME/mnt/ps1"
  if ! mountpoint -q "$HOME/mnt/ps1"; then
    sshfs -o "ro,IdentityFile=${GAMES_KEY:-$HOME/.ssh/id_ed25519_htpc_ps1},reconnect,ServerAliveInterval=15,StrictHostKeyChecking=accept-new" \
      "$GAMES_SSH:$GAMES_PATH" "$HOME/mnt/ps1" || true
  fi
fi
while true; do
  retroarch --fullscreen --menu
  if [[ -s "$HOME/.xmb-next" ]]; then
    cmd=$(head -n 1 "$HOME/.xmb-next")
    rm -f "$HOME/.xmb-next"
    bash -lc "$cmd" || true
    continue
  fi
  break
done
