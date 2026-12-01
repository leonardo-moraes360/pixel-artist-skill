# Instruções para agentes

Este repositório distribui a skill **pixel-artist** (pixel art para jogos) e os artefatos de treino dela (o modelo local **pixely** e o experimento da raposa). Se você recebeu o link deste repositório para instalar a skill, siga a seção que corresponde ao seu ambiente. Não altere arquivos do repositório para instalar.

## 1. Claude Code (recomendado: plugin via marketplace)

```bash
claude plugin marketplace add leonardo-moraes360/pixel-artist-skill
claude plugin install pixel-artist@pixel-artist-skill
claude plugin list          # deve mostrar pixel-artist@pixel-artist-skill  Status: enabled
```

Dentro de uma sessão, o equivalente é `/plugin marketplace add leonardo-moraes360/pixel-artist-skill` e depois `/plugin install pixel-artist@pixel-artist-skill`. A skill passa a responder como `/pixel-artist:pixel-artist` e também é carregada automaticamente quando o pedido é sobre pixel art.

Atualizar: `claude plugin marketplace update pixel-artist-skill`. Remover: `claude plugin marketplace remove pixel-artist-skill`.

## 2. Claude Code ou outro agente que lê `~/.claude/skills` (cópia direta)

```bash
git clone --depth 1 https://github.com/leonardo-moraes360/pixel-artist-skill
cd pixel-artist-skill
./install.sh                 # instala em ~/.claude/skills/pixel-artist
./install.sh --project       # ou: só no projeto atual, em ./.claude/skills/pixel-artist
./install.sh --with-deps     # opcional: dependências Python das ferramentas e do pixely
```

Se já houver uma versão instalada, ela é movida para `~/.claude/skill-backups/` (fora da pasta de skills, para não carregar duas skills com o mesmo nome).

## 3. claude.ai (app web/desktop)

```bash
./scripts/package_skill.sh   # gera dist/pixel-artist.zip
```

Envie `dist/pixel-artist.zip` em Configurações → Capacidades → Skills.

## 4. Verificação

- O arquivo instalado `pixel-artist/SKILL.md` começa com o frontmatter `name: "pixel-artist"`.
- Para validar o marketplace a partir do clone: `claude plugin validate .` e `claude plugin validate ./plugins/pixel-artist` (ambos devem terminar em `Validation passed`).

## Estrutura

| Caminho | Conteúdo |
| --- | --- |
| `.claude-plugin/marketplace.json` | catálogo do marketplace (1 plugin) |
| `plugins/pixel-artist/` | plugin: `plugin.json` + `skills/pixel-artist/SKILL.md` + `tools/` (scripts opcionais) |
| `pixely/` | datasets v1 a v5 (3.045 → 265.421 itens com licença aberta por item), treino e pesos do modelo local pixely (v0.1 a v0.4) |
| `experiments/gosto/` | voto cego do dono × classificador (web local + MCP mínimo) |
| `experiments/inkling_dev/` | delegação de código ao LLM local (inkling) com teste automático |
| `experiments/raposa/` | rodadas de replicação de referência que alimentaram a skill (scripts, saídas, log) |
| `docs/propostas/` | propostas de edição da skill ainda **não aprovadas** pelo dono |

## Regras para quem for editar a skill

- A skill só muda com aprovação explícita do dono (seção 9 do `SKILL.md`). Propostas vão para `docs/propostas/`.
- Commits sem linha de coautoria.
- Ao mexer no dataset, mantenha `ATRIBUICOES.md` (`pixely/data*/`; regenerar com `atribuicoes.py`) e as colunas de licença do `metadata.csv`: itens LPC, Wesnoth, CDDA e Tuxemon exigem atribuição e CC-BY-SA/GPL.
