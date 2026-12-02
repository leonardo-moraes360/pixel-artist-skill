#!/usr/bin/env bash
# Instala a skill pixel-artist e, opcionalmente, o binário pixely (MCP com o crítico, o revisor e o gerador).
# Uso: ./install.sh [destino]       copia a skill (padrão: ~/.claude/skills)
#      ./install.sh --project       copia para ./.claude/skills do projeto atual
#      ./install.sh --with-deps     instala numpy, scipy e Pillow (ferramentas Python da skill)
#      ./install.sh --binario [vX]  baixa o pixely da Release (linux/amd64), confere o SHA256 e põe em ~/.local/bin;
#                                   se o comando `claude` existir, registra o MCP no escopo do usuário
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SRC="$HERE/plugins/pixel-artist/skills/pixel-artist"
REPO="leonardo-moraes360/pixel-artist-skill"
DEST="${HOME}/.claude/skills"; DEPS=0; BINARIO=0; VERSAO=""
while [ $# -gt 0 ]; do
  case "$1" in
    --project) DEST="$(pwd)/.claude/skills" ;;
    --with-deps) DEPS=1 ;;
    --binario) BINARIO=1; if [ $# -gt 1 ] && [[ "$2" == v* ]]; then VERSAO="$2"; shift; fi ;;
    -h|--help) sed -n 2,8p "$0"; exit 0 ;;
    *) DEST="$1" ;;
  esac
  shift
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
head -4 "$DEST/pixel-artist/SKILL.md" | grep -q '^name:' && echo "ok: frontmatter válido"

if [ "$DEPS" = 1 ]; then
  python3 -m pip install numpy scipy Pillow
fi

if [ "$BINARIO" = 1 ]; then
  [ "$(uname -s)/$(uname -m)" = "Linux/x86_64" ] || {
    echo "binário publicado só para linux/amd64; compile a partir do fonte: docs/desenvolvimento/compilar.md" >&2; exit 1; }
  if [ -z "$VERSAO" ]; then
    # última Release do binário (tag vX.Y.Z); a marca "Latest" pode estar numa Release de dataset ou de modelos
    VERSAO=$(curl -fsSL "https://api.github.com/repos/$REPO/releases?per_page=50" | python3 -c 'import sys,json,re; print(next(r["tag_name"] for r in json.load(sys.stdin) if re.fullmatch(r"v\d+\.\d+\.\d+", r["tag_name"]) and not r["draft"] and not r["prerelease"]))')
  fi
  TMP="$(mktemp -d)"; trap 'rm -rf "$TMP"' EXIT
  ARQ="pixely_${VERSAO}_linux_amd64.tar.gz"
  curl -fsSL -o "$TMP/$ARQ" "https://github.com/$REPO/releases/download/$VERSAO/$ARQ"
  curl -fsSL -o "$TMP/SHA256SUMS" "https://github.com/$REPO/releases/download/$VERSAO/SHA256SUMS"
  (cd "$TMP" && grep " $ARQ\$" SHA256SUMS | sha256sum -c -)
  tar -xzf "$TMP/$ARQ" -C "$TMP"
  mkdir -p "$HOME/.local/bin"
  install -m 0755 "$TMP/pixely_${VERSAO}_linux_amd64/pixely" "$HOME/.local/bin/pixely"
  echo "ok: pixely $VERSAO em $HOME/.local/bin/pixely"
  "$HOME/.local/bin/pixely" versao >/dev/null && echo "ok: binário roda"
  if command -v claude >/dev/null 2>&1; then
    claude mcp add pixely --scope user -- "$HOME/.local/bin/pixely" mcp && echo "ok: MCP pixely registrado"
  fi
fi
