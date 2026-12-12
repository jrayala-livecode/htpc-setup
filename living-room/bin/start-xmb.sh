#!/bin/bash
export SDL_JOYSTICK_HIDAPI=1
export SDL_GAMECONTROLLER_ALLOW_STEAM=1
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
