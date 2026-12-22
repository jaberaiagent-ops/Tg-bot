#!/bin/sh
set -e
if ! command -v x11vnc >/dev/null; then
  apt-get update -qq && DEBIAN_FRONTEND=noninteractive apt-get install -y -qq xvfb x11vnc novnc websockify fluxbox fonts-noto-color-emoji fonts-beng >/dev/null
fi
export DISPLAY=:99
rm -f /tmp/.X99-lock /data/chrome/Singleton*
Xvfb :99 -screen 0 1280x900x24 -nolisten tcp &
sleep 2
fluxbox >/dev/null 2>&1 &
if [ "$VNC" = "1" ]; then
  x11vnc -display :99 -forever -shared -nopw -localhost -rfbport 5900 -quiet >/dev/null 2>&1 &
  websockify --web /usr/share/novnc 6080 localhost:5900 >/dev/null 2>&1 &
fi
exec python -u /data/app/bot.py
