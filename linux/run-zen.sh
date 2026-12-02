#!/bin/bash
# Run Zen Browser (with the Gecko Orange extension) under Xvfb for browser-use.
# The hub (browser-use-hubd) must be running; the extension connects to it on
# 127.0.0.1:19455. Edit BROWSER_USE_HOME if you installed the repo elsewhere.
set -euo pipefail

BROWSER_USE_HOME="${BROWSER_USE_HOME:-/opt/browser-use}"

export DISPLAY=:99
# Start Xvfb on :99 if it is not already running.
if ! xdpyinfo -display :99 >/dev/null 2>&1; then
  Xvfb :99 -screen 0 1280x800x24 >/tmp/xvfb.log 2>&1 &
  for _ in $(seq 1 50); do
    xdpyinfo -display :99 >/dev/null 2>&1 && break
    sleep 0.1
  done
fi
export MOZ_REMOTE_ALLOW_SYSTEM_ACCESS=1
exec "$BROWSER_USE_HOME/zen/zen/zen" \
  --profile "$BROWSER_USE_HOME/zen-profile" \
  --remote-debugging-port=9222 \
  --marionette \
  --no-remote \
  about:blank
