#!/usr/bin/env bash
set -euo pipefail
cp "$(dirname "$0")/com.glowra.autopilot.plist" ~/Library/LaunchAgents/
launchctl bootout gui/$(id -u)/com.glowra.autopilot 2>/dev/null || true
launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/com.glowra.autopilot.plist
echo "Piloto automático de Glowra activo (cada 15 min)."
