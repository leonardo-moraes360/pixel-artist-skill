# pixel-artist-skill

Skill **pixel-artist** para agentes (Claude Code, claude.ai e compatíveis): cria e revisa pixel art de jogos — personagens, NPCs, tiles, props, animações e spritesheets — em modo chibi, realista ou hiper-realista, para Aseprite e engines 2D/2.5D.

Inclui os artefatos que sustentam a skill: o modelo local **pixely** (crítico de estilo + classificador de categoria), o dataset de 3.045 sprites com licença aberta usado no treino e o experimento de replicação que originou as regras.

## Instalar

**Claude Code (plugin):**

```bash
claude plugin marketplace add leonardo-moraes360/pixel-artist-skill
claude plugin install pixel-artist@pixel-artist-skill
```

**Cópia direta para `~/.claude/skills`:** `git clone` este repositório e rode `./install.sh` (opções: `--project`, `--with-deps`).

**claude.ai:** `./scripts/package_skill.sh` e envie `dist/pixel-artist.zip` em Configurações → Capacidades → Skills.

Detalhes, verificação e estrutura: [AGENTS.md](AGENTS.md).

## pixely

Modelo pequeno de visão computacional (CNN, ~290 mil parâmetros) treinado no dataset deste repositório, com split por grupo de origem (treino/validação/teste). Duas cabeças:

- **crítico**: detecta em um recorte 32×32 se a arte está limpa ou tem um defeito típico (sombreamento flat, pillow shading, bandas largas, chuvisco, contorno preto chapado, reamostragem);
- **categoria**: personagem, NPC/monstro, prop, tile, efeito, UI, retrato ou cenário.

Ver [pixely/README.md](pixely/README.md) (treino na CPU ou na GPU) e [pixely/MODEL_CARD.md](pixely/MODEL_CARD.md).

## Licenças e políticas

- Código, skill e documentação: [MIT](LICENSE).
- Dataset `pixely/data/`: cada item mantém a licença da fonte (CC0 para Dungeon Crawl e Superpowers; OGA-BY / CC-BY / CC-BY-SA / GPL para os personagens LPC compostos). A licença MIT não se aplica a esses itens. Atribuições em [pixely/data/ATRIBUICOES.md](pixely/data/ATRIBUICOES.md).
- [Como contribuir](CONTRIBUTING.md) · [Código de conduta](CODE_OF_CONDUCT.md) · [Segurança](SECURITY.md)
