#!/bin/bash
export XDG_CURRENT_DESKTOP=XMB
if command -v openbox >/dev/null 2>&1; then
  openbox &
  WM_PID=$!
  sleep 0.5
fi
"$HOME/bin/start-xmb.sh"
if [[ -n "${WM_PID:-}" ]]; then
  kill "$WM_PID" 2>/dev/null || true
fi
