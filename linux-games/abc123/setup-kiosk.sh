#!/bin/sh
# Adds the "Toddler Games" Kiosk session to the Ubuntu (GDM) login screen: abc123 full screen under the
# cage compositor, for whichever user logs in. Run once with admin rights: sudo ./setup-kiosk.sh
# Safe to run again: it reinstalls nothing that is already there and rewrites the same session entry.
set -eu

if [ "$(id -u)" -ne 0 ]; then
    echo "setup-kiosk.sh: run with sudo" >&2
    exit 1
fi

game="$(cd "$(dirname "$0")" && pwd -P)/abc123.py"
# The path goes into the session's Exec line unquoted, so only allow characters that need no quoting.
case "$game" in
    *[!A-Za-z0-9/._-]*)
        echo "setup-kiosk.sh: move the game to a path with only letters, digits, and / . _ - (not: $game)" >&2
        exit 1
        ;;
esac

apt-get install -y cage python3-pygame
/usr/bin/python3 -c "import pygame" >/dev/null

sessions=/usr/share/wayland-sessions
mkdir -p "$sessions"
cat >"$sessions/toddler-games.desktop" <<EOF
[Desktop Entry]
Name=Toddler Games
Comment=abc123 full screen with the child lock
Exec=cage -- /usr/bin/python3 $game
TryExec=cage
Type=Application
EOF
chmod 644 "$sessions/toddler-games.desktop"

echo "Added \"Toddler Games\" to the login screen. It runs: cage -- /usr/bin/python3 $game"
