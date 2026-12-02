# browser-use on Linux

Linux support for `browser-use`. The Rust core is platform-independent, so
the only Linux-specific pieces are a hub host (there is no native menu-bar /
tray app on Linux) and a headless Zen Browser to run the extension in.

## Requirements

- Linux x86_64 (tested on Debian 13)
- Rust 1.80+ (`cargo`)
- `zip` (to package the extension)
- `xvfb` + `x11-utils` (virtual display for Zen)
- Zen Browser (Linux build) or Firefox

## Install

```sh
# 1. Clone and build (one cargo build produces both binaries).
git clone https://github.com/brandonNwong/browser-use.git /opt/browser-use
cd /opt/browser-use
cargo build --release
# -> target/release/browser-use        (CLI + stdio MCP server)
# -> target/release/browser-use-hubd   (Linux hub host)

# 2. System packages.
sudo apt-get install -y zip xvfb x11-utils

# 3. Zen Browser (Linux x86_64 tarball from the latest release).
cd /opt/browser-use
mkdir -p zen && cd zen
curl -sL -o zen.tar.xz https://github.com/zen-browser/desktop/releases/download/1.25b/zen.linux-x86_64.tar.xz
tar -xJf zen.tar.xz
# -> zen/zen is the browser binary. Check the releases page for a newer version.

# 4. Package the extension.
./macos/Scripts/package-extension.sh --out /opt/browser-use/build
# -> build/gecko-orange.xpi

# 5. Create the Zen profile and install the extension.
# The profile sets xpinstall.signatures.required=false so Zen accepts the
# unsigned XPI. For a permanent install, submit build/gecko-orange.xpi to
# https://addons.mozilla.org/developers/ as "On your own" (free
# self-signing) and install the signed XPI instead.
mkdir -p /opt/browser-use/zen-profile/extensions
cp /opt/browser-use/build/gecko-orange.xpi \
   /opt/browser-use/zen-profile/extensions/gecko-orange@browser-use.local.xpi
cat > /opt/browser-use/zen-profile/user.js <<'EOF'
user_pref("xpinstall.signatures.required", false);
user_pref("extensions.autoDisableScopes", 0);
user_pref("extensions.enabledScopes", 15);
user_pref("browser.shell.checkDefaultBrowser", false);
user_pref("browser.startup.homepage_override.mstone", "ignore");
user_pref("toolkit.telemetry.reportingpolicy.firstRun", false);
user_pref("datareporting.healthreport.uploadEnabled", false);
user_pref("devtools.debugger.remote-enabled", true);
user_pref("devtools.chrome.enabled", true);
user_pref("remote.enabled", true);
EOF

# 6. Start the hub and Zen as systemd services (edit the User/paths first).
sudo cp linux/browser-use-hub.service linux/browser-use-zen.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now browser-use-hub.service browser-use-zen.service

# 7. Pair the extension with the shared secret (once).
# The hub prints the secret; the extension stores it in browser.storage.local.
# Easiest: open the Gecko Orange popup in Zen and paste the secret.
# Headless pairing via Marionette is documented in README-LINUX.md on the
# server; the popup URL is moz-extension://<uuid>/popup.html, where <uuid>
# is the value for gecko-orange@browser-use.local in the profile's prefs.js
# (extensions.webextensions.uuids).
/opt/browser-use/target/release/browser-use secret
curl -s http://127.0.0.1:19455/health
```

The hub binds loopback only (`127.0.0.1:19455`). Nothing is exposed
publicly.

## Use it

```sh
# CLI (peer commands)
/opt/browser-use/target/release/browser-use status
/opt/browser-use/target/release/browser-use read https://example.com

# MCP tool call (one-shot, over stdio; see linux/mcp-call.py)
python3 linux/mcp-call.py browser_navigate '{"action":"goto","url":"https://example.com"}'
python3 linux/mcp-call.py browser_snapshot '{}'
```

The 12 MCP tools are `browser_snapshot`, `browser_click`, `browser_fill`,
`browser_press`, `browser_select_or_check`, `browser_locate`, `browser_wait`,
`browser_navigate`, `browser_tabs`, `browser_read`, `browser_screenshot`,
and `browser_eval_and_network`. Their argument schemas come from
`tools/list`.

## Layout

- `browser-use-hub.service` — systemd unit for the hub daemon.
- `browser-use-zen.service` — systemd unit for Zen (requires the hub).
- `run-zen.sh` — starts Xvfb :99 if needed, then Zen with the profile.
- `mcp-call.py` — one-shot MCP tool caller over stdio.

## Updating

```sh
cd /opt/browser-use
git pull
cargo build --release
sudo systemctl restart browser-use-hub.service browser-use-zen.service
```

## Notes

- The extension is unsigned. If Zen ever enforces signing, submit
  `build/gecko-orange.xpi` to addons.mozilla.org for free self-signing.
- Zen runs headless under Xvfb; there is no visible window. Use the MCP
  tools (`browser_snapshot`, `browser_screenshot`) to see what it sees.
- If Zen is in a restart loop, a stale profile lock is the usual cause.
  Stop the service, remove `zen-profile/.parentlock` only when no Zen
  process is running, then start the service again.
