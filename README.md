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

O binário sai nas Releases com tag `vX.Y.Z` ([última versão do binário](https://github.com/leonardo-moraes360/pixel-artist-skill/releases/latest)).
As Releases `pixely-v0.x` são pacotes de modelos, `dataset-vN` são imagens dos datasets e `pesos-historicos` são
checkpoints de treino: nenhuma delas traz o binário.

### Pedindo ao seu agente

Cole isto no Claude Code (ou em outro agente com terminal):

```text
Instale a skill pixel-artist e o MCP pixely do repositório leonardo-moraes360/pixel-artist-skill:
1. Adicione o marketplace e instale o plugin:
   claude plugin marketplace add leonardo-moraes360/pixel-artist-skill
   claude plugin install pixel-artist@pixel-artist-skill
2. Baixe o binário pixely da Release mais recente para a arquitetura da máquina
   (pixely_<versão>_{linux_amd64,linux_arm64,darwin_arm64}.tar.gz e o SHA256SUMS), confira o SHA256 com
   `sha256sum -c` (ou `shasum -a 256 -c` no macOS) antes de extrair, e copie o executável `pixely` para
   ~/.local/bin (garanta que essa pasta está no PATH). Não use `curl | sh`.
3. Confirme com `pixely versao` (deve mostrar "modelos_embutidos": true).
4. O plugin já declara o MCP `pixely` (comando `pixely mcp`). Reinicie a sessão e confira que as ferramentas
   revisar_sprite, checar_sprite, normalizar_sprite, gerar_direcao, proximo_quadro e licencas aparecem.
Se a máquina não for linux/amd64, linux/arm64 nem darwin/arm64, pare e me avise: nesse caso é preciso compilar
(docs/desenvolvimento/compilar.md).
```

### Na mão

Escolha **um** caminho de instalação da skill (não misture plugin do marketplace com cópia manual em `~/.claude/skills`, senão o agente carrega duas cópias):

**Claude Code (plugin pelo marketplace):**

```bash
claude plugin marketplace add leonardo-moraes360/pixel-artist-skill
claude plugin install pixel-artist@pixel-artist-skill
# para atualizar depois: claude plugin update pixel-artist@pixel-artist-skill
```

E o binário (com SHA256 conferido; `linux/amd64`, `linux/arm64` e `darwin/arm64`):

```bash
git clone --depth 1 https://github.com/leonardo-moraes360/pixel-artist-skill && cd pixel-artist-skill
./install.sh --so-binario
```

**Antigravity (plugin + binário):**

```bash
git clone --depth 1 https://github.com/leonardo-moraes360/pixel-artist-skill && cd pixel-artist-skill
./install.sh --antigravity --binario
```

(O pacote pronto `pixel-artist-antigravity.tar.gz` também sai em cada Release para extrair em `~/.gemini/config/plugins/` — ele cria a pasta `pixel-artist/`: `mkdir -p ~/.gemini/config/plugins && tar -xzf pixel-artist-antigravity.tar.gz -C ~/.gemini/config/plugins`.)

**Cópia manual (sem marketplace) e claude.ai:**

- `./install.sh` copia para `~/.claude/skills` (ou `--project` para o projeto atual; avisa e para se o plugin já estiver instalado). Use `./install.sh --with-deps` se quiser instalar `numpy`, `scipy` e `Pillow` num venv dedicado (`~/.local/share/pixel-artist/venv`) para os scripts Python opcionais.
- Para o claude.ai, use o `pixel-artist.zip` da Release (ou `./scripts/package_skill.sh`) e envie em Configurações → Capacidades → Skills. Lá não há MCP, então a skill funciona sem o revisor.

Depois de instalar o binário, **reinicie a sessão do agente**: o MCP `pixely` só aparece numa sessão nova. Em Windows ou outra arquitetura, compile a partir do fonte: [docs/desenvolvimento/compilar.md](docs/desenvolvimento/compilar.md).

## Como funciona

```
você ──pede──▶ agente + skill pixel-artist ──desenha──▶ sprite.png
                         │                                  │
                         └──── MCP pixely (binário) ◀───────┘
                               ├─ revisar_sprite    crítico + revisor em 3 camadas
                               ├─ checar_sprite     checks da §8 (buracos, L, paleta, cena, sheet)
                               ├─ normalizar_sprite recupera grade / encaixa WxH / CIELAB (PNG/JPG)
                               ├─ gerar_direcao     outra direção do mesmo sprite
                               └─ proximo_quadro    próximo quadro da animação
```

- **A skill** (`plugins/pixel-artist/skills/pixel-artist/SKILL.md`) traz as regras: proporções por nível de realismo,
  luz e volume, paleta, contorno, animação, checklist de entrega.
- **O revisor** roda o crítico, monta hipóteses de defeito, aplica uma correção só na região suspeita e vê se o
  defeito some. O que não se sustenta (ou não resiste a espelhar a imagem e girar o matiz) é descartado. Como ler o
  JSON:
  - `limpo_antes` vai de 0 a 1 e mede higiene (a ausência dos 12 defeitos), **não qualidade**: arte rica e
    texturizada costuma ficar mais baixa. Não use como nota nem compare sprites de estilos diferentes;
  - `defeitos` só lista o que passou de P = 0,35 e foi testado. `probabilidades` traz a P de cada defeito, e
    `abaixo_do_limiar` aponta a região dos três mais prováveis que não chegaram a ser testados;
  - `categoria` e `modo` são informativos e não mudam a revisão; `confianca` traz as probabilidades. O `modo`
    detectado só conhece chibi, realista e hiper_realista e não é o realismo pedido.
- **O gerador** cria outras direções e o próximo quadro de animação, na paleta do sprite original. Ainda é
  experimental: funciona bem no estilo LPC e é fraco fora dele (ver [docs/resultados/gerador.md](docs/resultados/gerador.md)).
  Na validação (`g08c`, 8 passos com CFG), acerta ~0,75 da cor ao trocar a direção de personagens compostos e ~0,42 nos
  detalhados (com limpeza no revisor próxima ao alvo real). Limites:
  - só aceita sprites de **até 64×64 em escala nativa**, e funciona melhor com personagens de 48 a 62 px de altura;
  - não reduza um sprite maior para caber: a redução perde contorno, olhos e dentes antes de o gerador entrar, e a
    saída não volta ao tamanho original sem redesenho. Para personagens maiores, desenhe as vistas à mão (e espelhe
    uma lateral quando o design for simétrico);
  - o padrão de 8 passos foi medido: 16 ou 32 não melhoram;
  - a saída volta no tamanho e na posição da entrada, com os pés na mesma linha (`--recortar` grava só a silhueta),
    e o JSON descreve cada arquivo: tamanho, caixa, cores, altura e razão de altura contra a entrada.
- **O binário** `pixely` é um executável em Go com os modelos ONNX embutidos. Não precisa de Python nem de GPU,
  responde em ~0,15 s por imagem e guarda em cache o que já revisou.

Na linha de comando, sem MCP:

```bash
pixely revisar sprite.png --realismo estilizado --paleta paleta.gpl --painel painel.png
pixely checar sprite.png --paleta paleta.gpl --painel painel_checks.png
pixely checar cena.png --tipo cena --realismo realista --perfil
pixely checar walk.png --sheet 128x128 --paleta paleta.gpl
pixely normalizar rascunho.jpg nativo.png --tamanho 88x128 --chroma-key '#ff00ff' --paleta paleta.gpl
pixely gerar sprite.png --de frente --para costas --sementes 4 --saida vistas/ --prefixo goblin
pixely gerar sprite.png --de frente --para direita --saida direita.png
pixely licencas
```

## O que tem neste repositório

| pasta | o quê |
|---|---|
| `plugins/pixel-artist/` | a skill e suas ferramentas Python de análise |
| `cmd/`, `internal/` | o binário `pixely` (MCP + CLI) |
| `treino/` | treino e export dos modelos (Python): [treino/README.md](treino/README.md), [model card](treino/MODEL_CARD.md) |
| `datasets/` | documentação, metadados e atribuições dos datasets `v1` a `v7`, `v6s`, `v7s` e `v7_critico` (as imagens ficam nas Releases) |
| `experiments/` | os experimentos que deram origem às regras da skill |
| `docs/` | arquitetura, resultados, propostas e guias de desenvolvimento |

## Licenças

- Código, skill e documentação: [MIT](LICENSE).
- Datasets: cada item mantém a licença da fonte (CC0, CC BY, CC BY-SA, OGA-BY, GPL e outras abertas; nenhuma NC ou
  ND). Atribuições em `datasets/vN/ATRIBUICOES.md`. Os pesos foram treinados nesses dados: `pixely licencas` mostra
  as licenças e atribuições que acompanham os modelos.

[Como contribuir](CONTRIBUTING.md) · [Código de conduta](CODE_OF_CONDUCT.md) · [Segurança](SECURITY.md) ·
[Mudanças](CHANGELOG.md)
