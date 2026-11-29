#!/usr/bin/env bash
launchctl bootout gui/$(id -u)/com.glowra.autopilot 2>/dev/null || true
rm -f ~/Library/LaunchAgents/com.glowra.autopilot.plist
echo "Piloto automático de Glowra detenido."
