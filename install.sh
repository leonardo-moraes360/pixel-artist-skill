#!/usr/bin/env bash
# Instala a skill pixel-artist e, opcionalmente, o binário pixely (MCP com revisor, checagem, normalização e gerador).
# Uso: ./install.sh [destino]        copia a skill para Claude Code (padrão: ~/.claude/skills)
#      ./install.sh --project        copia para ./.claude/skills do projeto atual
#      ./install.sh --antigravity    instala o plugin completo em ~/.gemini/config/plugins/pixel-artist
#      ./install.sh --with-deps      cria venv em ~/.local/share/pixel-artist/venv com numpy, scipy e Pillow
#      ./install.sh --binario [vX]   baixa o pixely da Release (SHA256 conferido) e põe em ~/.local/bin;
#                                    se `claude` existir, registra o MCP no escopo do usuário
#      ./install.sh --forcar         ignora o aviso de plugin já instalado (evite duas cópias da skill)
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SRC="$HERE/plugins/pixel-artist/skills/pixel-artist"
REPO="leonardo-moraes360/pixel-artist-skill"
DEST="${HOME}/.claude/skills"; DEPS=0; BINARIO=0; VERSAO=""; ANTIGRAVITY=0; FORCAR=0; SOMENTE_BIN=0
while [ $# -gt 0 ]; do
  case "$1" in
    --project) DEST="$(pwd)/.claude/skills" ;;
    --antigravity) ANTIGRAVITY=1 ;;
    --with-deps) DEPS=1 ;;
    --forcar|--force) FORCAR=1 ;;
    --so-binario) BINARIO=1; SOMENTE_BIN=1; if [ $# -gt 1 ] && [[ "$2" == v* ]]; then VERSAO="$2"; shift; fi ;;
    --binario) BINARIO=1; if [ $# -gt 1 ] && [[ "$2" == v* ]]; then VERSAO="$2"; shift; fi ;;
    -h|--help) sed -n 2,9p "$0"; exit 0 ;;
    *) DEST="$1" ;;
  esac
  shift
done

[ -f "$SRC/SKILL.md" ] || { echo "erro: SKILL.md não encontrado em $SRC" >&2; exit 1; }

if [ "$ANTIGRAVITY" = 1 ]; then
  AG_DEST="${HOME}/.gemini/config/plugins/pixel-artist"
  mkdir -p "$AG_DEST/skills"
  cp "$HERE/plugins/pixel-artist/.claude-plugin/plugin.json" "$AG_DEST/plugin.json"
  cp "$HERE/plugins/pixel-artist/.mcp.json" "$AG_DEST/mcp_config.json"
  rm -rf "$AG_DEST/skills/pixel-artist"
  cp -R "$SRC" "$AG_DEST/skills/pixel-artist"
  find "$AG_DEST" -name '__pycache__' -type d -exec rm -rf {} +
  echo "ok: plugin Antigravity instalado em $AG_DEST"
elif [ "$SOMENTE_BIN" = 0 ]; then
  # Evita duas cópias da skill no Claude Code (plugin do marketplace + cópia manual em ~/.claude/skills).
  if [ "$FORCAR" = 0 ] && [ "$DEST" = "${HOME}/.claude/skills" ]; then
    PLUG_JSON="${HOME}/.claude/plugins/installed_plugins.json"
    if [ -f "$PLUG_JSON" ] && grep -q '"pixel-artist' "$PLUG_JSON"; then
      echo "aviso: o plugin pixel-artist já está instalado pelo marketplace ($PLUG_JSON)." >&2
      echo "Não copie outra versão para ~/.claude/skills (o agente carregaria duas cópias). Atualize com:" >&2
      echo "  claude plugin update pixel-artist@pixel-artist-skill" >&2
      echo "Para instalar só o binário: ./install.sh --so-binario" >&2
      echo "Para forçar a cópia manual mesmo assim: ./install.sh --forcar" >&2
      exit 1
    fi
  fi
  mkdir -p "$DEST"
  if [ -e "$DEST/pixel-artist" ]; then
    # backup FORA da pasta de skills: dentro dela o agente carregaria duas skills com o mesmo nome
    BKDIR="$(dirname "$DEST")/skill-backups"; mkdir -p "$BKDIR"
    BK="$BKDIR/pixel-artist.$(date +%Y%m%d%H%M%S)"; mv "$DEST/pixel-artist" "$BK"; echo "versão anterior salva em $BK"
  fi
  cp -R "$SRC" "$DEST/pixel-artist"
  find "$DEST/pixel-artist" -name '__pycache__' -type d -exec rm -rf {} +
  echo "ok: skill instalada em $DEST/pixel-artist"
  head -4 "$DEST/pixel-artist/SKILL.md" | grep -q '^name:' && echo "ok: frontmatter válido"
fi

if [ "$DEPS" = 1 ]; then
  VENV="${HOME}/.local/share/pixel-artist/venv"
  python3 -m venv "$VENV"
  "$VENV/bin/python" -m pip install --upgrade pip >/dev/null
  "$VENV/bin/python" -m pip install numpy scipy Pillow
  echo "ok: dependências Python instaladas em $VENV (use $VENV/bin/python nos scripts em tools/)"
fi

if [ "$BINARIO" = 1 ]; then
  OS="$(uname -s)"; ARCH="$(uname -m)"
  case "$OS/$ARCH" in
    Linux/x86_64)   PLAT="linux_amd64" ;;
    Linux/aarch64)  PLAT="linux_arm64" ;;
    Darwin/arm64)   PLAT="darwin_arm64" ;;
    *)
      echo "binário pré-compilado indisponível para $OS/$ARCH; compile a partir do fonte: docs/desenvolvimento/compilar.md" >&2
      exit 1 ;;
  esac
  if [ -z "$VERSAO" ]; then
    # última Release do binário (tag vX.Y.Z); a marca "Latest" pode estar numa Release de dataset ou de modelos
    VERSAO=$(curl -fsSL "https://api.github.com/repos/$REPO/releases?per_page=50" | python3 -c 'import sys,json,re; print(next(r["tag_name"] for r in json.load(sys.stdin) if re.fullmatch(r"v\d+\.\d+\.\d+", r["tag_name"]) and not r["draft"] and not r["prerelease"]))')
  fi
  TMP="$(mktemp -d)"; trap 'rm -rf "$TMP"' EXIT
  ARQ="pixely_${VERSAO}_${PLAT}.tar.gz"
  curl -fsSL -o "$TMP/$ARQ" "https://github.com/$REPO/releases/download/$VERSAO/$ARQ"
  curl -fsSL -o "$TMP/SHA256SUMS" "https://github.com/$REPO/releases/download/$VERSAO/SHA256SUMS"
  if command -v sha256sum >/dev/null 2>&1; then
    (cd "$TMP" && grep " $ARQ\$" SHA256SUMS | sha256sum -c -)
  else
    (cd "$TMP" && grep " $ARQ\$" SHA256SUMS | shasum -a 256 -c -)
  fi
  tar -xzf "$TMP/$ARQ" -C "$TMP"
  mkdir -p "$HOME/.local/bin"
  install -m 0755 "$TMP/pixely_${VERSAO}_${PLAT}/pixely" "$HOME/.local/bin/pixely"
  echo "ok: pixely $VERSAO ($PLAT) em $HOME/.local/bin/pixely"
  "$HOME/.local/bin/pixely" versao >/dev/null && echo "ok: binário roda"
  if [ "$ANTIGRAVITY" = 0 ] && command -v claude >/dev/null 2>&1; then
    claude mcp add pixely --scope user -- "$HOME/.local/bin/pixely" mcp && echo "ok: MCP pixely registrado"
  fi
  echo "lembrete: reinicie a sessão do agente para que o MCP pixely fique disponível."
fi
