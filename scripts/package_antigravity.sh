#!/usr/bin/env bash
# Empacota o plugin pixel-artist no formato do Antigravity (plugin.json na raiz + mcp_config.json + skills/).
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
OUT="$HERE/dist/pixel-artist"
rm -rf "$OUT" "$HERE/dist/pixel-artist-antigravity" "$HERE/dist/pixel-artist-antigravity.tar.gz"
mkdir -p "$OUT/skills"
cp "$HERE/plugins/pixel-artist/.claude-plugin/plugin.json" "$OUT/plugin.json"
cp "$HERE/plugins/pixel-artist/.mcp.json" "$OUT/mcp_config.json"
cp -R "$HERE/plugins/pixel-artist/skills/pixel-artist" "$OUT/skills/pixel-artist"
find "$OUT" -name '__pycache__' -type d -exec rm -rf {} +
tar -C "$HERE/dist" -czf "$HERE/dist/pixel-artist-antigravity.tar.gz" pixel-artist
echo "ok: $HERE/dist/pixel-artist-antigravity.tar.gz"
