# pixel-artist

Uma skill que ensina agentes de IA (Claude Code, claude.ai e compatíveis) a desenhar e revisar pixel art de jogos:
personagens, NPCs, tiles, props, animações e spritesheets, prontos para Aseprite e engines 2D/2.5D. Você pede algo
como *"um cavaleiro estilizado em 48×48, olhando para a direita, com paleta de 16 cores"* e o agente desenha seguindo
regras de anatomia, luz, volume e paleta, em quatro níveis de realismo: chibi, estilizado, realista e hiper-realista.

O agente não fica só no próprio olho. Junto com a skill vem o **pixely**, um crítico treinado em mais de 260 mil
sprites com licença aberta. Ele aponta defeitos típicos (sombra chapada, pillow shading, pixel solto, contorno preto
onde não cabe, reamostragem, alfa parcial, entre outros), mostra onde estão na imagem e testa cada suspeita antes de
acusar. O agente recebe só o que se confirmou, junto com a regra da skill que resolve o problema.

## Instalar

### Pedindo ao seu agente

Cole isto no Claude Code (ou em outro agente com terminal):

```text
Instale a skill pixel-artist e o MCP pixely do repositório leonardo-moraes360/pixel-artist-skill:
1. Adicione o marketplace e instale o plugin:
   claude plugin marketplace add leonardo-moraes360/pixel-artist-skill
   claude plugin install pixel-artist@pixel-artist-skill
2. Baixe o binário pixely da Release mais recente (arquivo pixely_<versão>_linux_amd64.tar.gz e o SHA256SUMS),
   confira o SHA256 com `sha256sum -c` antes de extrair, e copie o executável `pixely` para ~/.local/bin
   (garanta que essa pasta está no PATH). Não use `curl | sh`.
3. Confirme com `pixely versao` (deve mostrar "modelos_embutidos": true).
4. O plugin já declara o MCP `pixely` (comando `pixely mcp`). Reinicie a sessão e confira que as ferramentas
   revisar_sprite, gerar_direcao, proximo_quadro e licencas aparecem.
Se a máquina não for linux/amd64, pare e me avise: nesse caso é preciso compilar (docs/desenvolvimento/compilar.md).
```

### Na mão

```bash
claude plugin marketplace add leonardo-moraes360/pixel-artist-skill
claude plugin install pixel-artist@pixel-artist-skill
```

E o binário (linux/amd64), com o SHA256 conferido:

```bash
git clone --depth 1 https://github.com/leonardo-moraes360/pixel-artist-skill && cd pixel-artist-skill
./install.sh --binario
```

O `install.sh` também copia a skill para `~/.claude/skills` sem o marketplace (`./install.sh`, ou `--project` para
o projeto atual). Para o claude.ai, use o `pixel-artist.zip` da Release (ou `./scripts/package_skill.sh`) e envie em
Configurações → Capacidades → Skills. Lá não há MCP, então a skill funciona sem o revisor.

Em outro sistema ou arquitetura, compile a partir do fonte: [docs/desenvolvimento/compilar.md](docs/desenvolvimento/compilar.md).

## Como funciona

```
você ──pede──▶ agente + skill pixel-artist ──desenha──▶ sprite.png
                         │                                  │
                         └──── MCP pixely (binário) ◀───────┘
                               ├─ revisar_sprite   crítico + revisor em 3 camadas
                               ├─ gerar_direcao    outra direção do mesmo sprite
                               └─ proximo_quadro   próximo quadro da animação
```

- **A skill** (`plugins/pixel-artist/skills/pixel-artist/SKILL.md`) traz as regras: proporções por nível de realismo,
  luz e volume, paleta, contorno, animação, checklist de entrega.
- **O revisor** roda o crítico, monta hipóteses de defeito, aplica uma correção só na região suspeita e vê se o
  defeito some. O que não se sustenta (ou não resiste a espelhar a imagem e girar o matiz) é descartado.
- **O gerador** cria outras direções e o próximo quadro de animação, na paleta do sprite original. Ainda é
  experimental: funciona bem no estilo LPC e é fraco fora dele (ver [docs/resultados/gerador.md](docs/resultados/gerador.md)).
- **O binário** `pixely` é um executável em Go com os modelos ONNX embutidos. Não precisa de Python nem de GPU,
  responde em ~0,15 s por imagem e guarda em cache o que já revisou.

Na linha de comando, sem MCP:

```bash
pixely revisar sprite.png --realismo estilizado --painel painel.png
pixely gerar sprite.png --de frente --para costas --sementes 4
pixely licencas
```

## O que tem neste repositório

| pasta | o quê |
|---|---|
| `plugins/pixel-artist/` | a skill e suas ferramentas Python de análise |
| `cmd/`, `internal/` | o binário `pixely` (MCP + CLI) |
| `treino/` | treino e export dos modelos (Python): [treino/README.md](treino/README.md), [model card](treino/MODEL_CARD.md) |
| `datasets/` | documentação, metadados e atribuições dos datasets v1 a v5 (as imagens ficam nas Releases) |
| `experiments/` | os experimentos que deram origem às regras da skill |
| `docs/` | arquitetura, resultados, propostas e guias de desenvolvimento |

## Licenças

- Código, skill e documentação: [MIT](LICENSE).
- Datasets: cada item mantém a licença da fonte (CC0, CC BY, CC BY-SA, OGA-BY, GPL e outras abertas; nenhuma NC ou
  ND). Atribuições em `datasets/vN/ATRIBUICOES.md`. Os pesos foram treinados nesses dados: `pixely licencas` mostra
  as licenças e atribuições que acompanham os modelos.

[Como contribuir](CONTRIBUTING.md) · [Código de conduta](CODE_OF_CONDUCT.md) · [Segurança](SECURITY.md) ·
[Mudanças](CHANGELOG.md)
