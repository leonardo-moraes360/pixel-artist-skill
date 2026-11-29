#!/usr/bin/env bash
# Gera dist/pixel-artist.zip para upload em claude.ai (Configurações > Capacidades > Skills).
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
mkdir -p "$HERE/dist"; rm -f "$HERE/dist/pixel-artist.zip"
( cd "$HERE/plugins/pixel-artist/skills" && zip -qr "$HERE/dist/pixel-artist.zip" pixel-artist -x '*/__pycache__/*' )
echo "ok: $HERE/dist/pixel-artist.zip"
