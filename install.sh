#!/usr/bin/env bash
# Instala a skill pixel-artist copiando a pasta para o diretório de skills do agente.
# Uso: ./install.sh [destino]     (padrão: ~/.claude/skills)
#      ./install.sh --project     (instala em ./.claude/skills do projeto atual)
#      ./install.sh --with-deps   (também instala as dependências Python das ferramentas e do pixely)
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SRC="$HERE/plugins/pixel-artist/skills/pixel-artist"
DEST="${HOME}/.claude/skills"; DEPS=0
for arg in "$@"; do
  case "$arg" in
    --project) DEST="$(pwd)/.claude/skills" ;;
    --with-deps) DEPS=1 ;;
    -h|--help) sed -n 2,6p "$0"; exit 0 ;;
    *) DEST="$arg" ;;
  esac
done
[ -f "$SRC/SKILL.md" ] || { echo "erro: SKILL.md não encontrado em $SRC" >&2; exit 1; }
mkdir -p "$DEST"
if [ -e "$DEST/pixel-artist" ]; then
  # backup FORA da pasta de skills: dentro dela o agente carregaria duas skills com o mesmo nome
  BKDIR="$(dirname "$DEST")/skill-backups"; mkdir -p "$BKDIR"
  BK="$BKDIR/pixel-artist.$(date +%Y%m%d%H%M%S)"; mv "$DEST/pixel-artist" "$BK"; echo "versão anterior salva em $BK"
fi
cp -R "$SRC" "$DEST/pixel-artist"
echo "ok: skill instalada em $DEST/pixel-artist"
if [ "$DEPS" = 1 ]; then
  python3 -m pip install -r "$HERE/pixely/requirements.txt"
fi
head -4 "$DEST/pixel-artist/SKILL.md" | grep -q '^name:' && echo "ok: frontmatter válido"
