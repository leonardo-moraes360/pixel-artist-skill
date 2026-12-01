# Session Handoff: pixely v2 (dataset realista + animais/antropomórficos) e treino local na RTX 5090

**Data:** 2026-11-29  **Projeto:** https://github.com/leonardo-moraes360/pixel-artist-skill  **Duração da sessão anterior:** ~3h30 (sessão em nuvem, só CPU, sem acesso à máquina local)
**Destino:** agente de código (Claude Code) rodando na máquina do Leonardo: Ryzen 9 9950X3D, RTX 5090, acesso ao GitHub autenticado.

## Estado atual

**Tarefa:** montar o dataset **pixely v2**, maior e focado em pixel art **realista/hiper-realista** e nas categorias **animal** e **antropomórfico**; adaptar o treino; treinar na GPU local; documentar.
**Fase:** pesquisa de fontes concluída (licenças verificadas, estrutura mapeada); **nada do v2 foi baixado nem construído ainda**.
**Progresso:** ~15% (fontes escolhidas; falta construir, treinar e publicar).

## O que já foi feito (sessões anteriores)

Skill `pixel-artist` publicada como marketplace/plugin do Claude Code. Construído o dataset pixely v1 (3.045 sprites) e treinada a v0.1 (CNN multi-tarefa: crítico de defeitos + categoria). Rodadas v1–v12 de replicação de uma referência (raposa chibi) usando extrator de features, modelo de sombreamento aprendido, ajuste de formas e loop gerador × discriminador, com o pixely como segundo verificador.

## Estado do repositório

- `main`: estrutura do plugin/marketplace, skill aprovada (`plugins/pixel-artist/skills/pixel-artist/SKILL.md`, seções 1–9), dataset v1, pixely v0.1, experimento da raposa até v11.
- **PR #1** `docs/licenca-e-politicas` (aberto): LICENSE MIT, SECURITY.md, CONTRIBUTING.md, CODE_OF_CONDUCT.md (Contributor Covenant 2.1 pt-BR), `torch>=2.6`.
- **PR #2** `exp/raposa-v12` (aberto): raposa v12 + log com 12 casos + acréscimos à proposta pendente.
- Sugestão: o dono revisa e faz merge de #1 e #2 **antes** de abrir a branch do v2, para evitar conflito em `pixely/requirements.txt` e na documentação. Não faça merge sem ele pedir.

### Pendências de configuração do repositório (o proxy da nuvem bloqueou; localmente o `gh` autenticado resolve)

```bash
gh repo edit leonardo-moraes360/pixel-artist-skill \
  --description "Skill de pixel art para agentes (Claude Code e claude.ai): personagens, tiles, props e animações para Aseprite, com o modelo local pixely e um dataset de sprites com licença aberta." \
  --add-topic pixel-art,claude-code,claude-code-plugin,claude-skills,agent-skills,aseprite,gamedev,game-assets,sprites,spritesheet,computer-vision,pytorch,dataset
gh api -X PUT repos/leonardo-moraes360/pixel-artist-skill/private-vulnerability-reporting   # usado pelo SECURITY.md e pelo CODE_OF_CONDUCT.md
gh api repos/leonardo-moraes360/pixel-artist-skill/private-vulnerability-reporting          # deve responder {"enabled": true}
```

O dono pediu essas três mudanças explicitamente (descrição, tags e o canal privado de segurança).

## Decisões tomadas

- **Só fontes com licença verificável.** **Pinterest foi descartado** (repostagens sem licença; "visível" não é "liberado para treinar"). Mesma regra para qualquer site de imagens.
- **Split por grupo de origem** (folha, pasta ou unidade): quadros do mesmo personagem nunca ficam em splits diferentes.
- **Escala nativa:** desfazer ampliação inteira (nearest); nunca reamostrar por fator fracionário.
- **Teste avaliado uma vez**, depois de escolher a configuração pela validação.
- **Resolução é regra, não tarefa:** baixa ≤32, média ≤64, alta >64 px de altura.
- **Commits sem linha de coautoria** (preferência do dono). Commits coesos; PR por mudança; descrição em português.
- **A skill só muda com aprovação explícita do dono** (seção 9 do SKILL.md). Propostas vão para `docs/propostas/`.

## Fontes do v2 (licenças e estrutura já verificadas)

| Fonte | Repositório (pinar o commit) | Conteúdo útil | Licença / créditos |
|---|---|---|---|
| Battle for Wesnoth | `wesnoth/wesnoth` @ `1f8b69bd14282c3cb27c617ad45af9fd8e540d51` | `data/core/images/units/` — 7.192 PNGs em 24 pastas: `bats`, `drakes`, `saurians`, `merfolk`, `nagas`, `monsters` (ant, wolf, gryphon, spider…), `woses`, `trolls`, `ogres`, humanos, elfos, anões, orcs, mortos-vivos | GPL-2.0+ (orientação do projeto: GPL v2 ou CC BY-SA 4.0, com atribuição ao Battle for Wesnoth). Autoria por arquivo em `copyrights.csv` na raiz. |
| Cataclysm: DDA — UltiCa | `I-am-Erk/CDDA-Tilesets` @ `eab55f0e2e4686345e1fbc4b1ce8f2bb1b459bed` | `gfx/UltimateCataclysm/` — 998 sprites `mon_*.png` (animais e monstros, tom realista e sombrio, 32×32 e maiores); `gfx/Chibi_Ultica/` (mesmo conteúdo em estilo chibi, bom contraste para o eixo de modo) | CC-BY-SA 3.0 (`LICENSE.txt`). |
| Tuxemon | `Tuxemon/Tuxemon` @ `4e63c45b436d372daae9f802bb5efa44232fe151` | `mods/tuxemon/gfx/sprites/battle/*-sheet.png` (413 folhas de criaturas, frente/costas 64×64) | Licença no `LICENSE` + **atribuição por monstro** em `ATTRIBUTIONS.md` (obrigatória). |
| v1 (já no repo) | crawl/tiles, superpowers-asset-packs, Universal-LPC | 3.045 sprites | CC0 / OGA-BY / CC-BY-SA / GPL — ver `datasets/v1/ATRIBUICOES.md` |
| LPC: cabeças de animais | `LiberatedPixelCup/Universal-LPC-Spritesheet-Character-Generator` @ `86a3719ee4a7e2e9fb27c7c152e29a741d3e930a` | `spritesheets/head/heads/` não humanas (ex.: `boarman`; listar as demais) sobre corpos → antropomórficos 64 px | Licença por camada em `CREDITS.csv` |

Use `git clone --depth 1 --filter=blob:none --sparse` e `git sparse-checkout set --no-cone <padrões>` (o Wesnoth inteiro tem GBs). Localmente, Hugging Face e OpenGameArt também devem estar acessíveis. Datasets como as coleções OpenGameArt por licença no Hugging Face são opção, **desde que** filtrados por licença e com atribuição por item.

### Armadilhas conhecidas por fonte

- **Wesnoth, cor de time:** sprites usam uma faixa **magenta** que o jogo recolore por time. Recolora a faixa magenta (ver `data/core/team-colors.cfg` / paleta "magenta" em `data/core/macros/` ou documentação de TC do Wesnoth) para uma cor de time fixa ou aleatória **antes** de extrair features. Senão o modelo aprende magenta como cor de pele/roupa.
- **Wesnoth, variantes:** muitas variantes por unidade (`-attack`, `-defend`, `-melee-*`, `-ranged-*`, `-die`, `-moving`) e arquivos `*_ColorMap.png` (máscaras, não arte: excluir). Limite de quadros por unidade (ex.: 4–6) e grupo = pasta da unidade.
- **Wesnoth, portraits:** `data/core/images/portraits/` é pintura digital, **não** pixel art: excluir.
- **Tuxemon:** `-sheet.png` tem frente e costas lado a lado: fatiar por componente ou por grade 64×64. Grupo = monstro.
- **CDDA:** cuidado com sprites quase iguais entre `pngs_*` de tamanhos diferentes (dedup por dHash) e com tiles de terreno misturados aos monstros (filtrar pelo prefixo `mon_`).

## Rotulagem proposta para o v2

- **Categorias:** as 8 do v1 + `animal` (animal não humanoide: lobo, morcego, aranha, grifo, cavalo, ratos, insetos) + `antropomorfico` (humanoide com traços animais: sáurio, drake, tritão/merfolk, naga, homem-javali LPC, gnoll).
  - Regras iniciais para o Wesnoth: `bats`, `monsters/*` (exceto humanoides) → `animal`; `drakes`, `saurians`, `merfolk`, `nagas` → `antropomorfico`; humanos, elfos, anões, orcs → `personagem`; `woses`, `trolls`, `ogres`, mortos-vivos → `npc_monstro`.
  - CDDA `mon_*`: animais reais (dog, wolf, bear, deer, cat, rat, bird, snake…) → `animal`; zumbis/aberrações → `npc_monstro`; humanos → `personagem`.
  - Tuxemon: criaturas → `animal` por padrão; revisar as humanoides → `antropomorfico`.
  - **Revisão visual obrigatória:** gere uma folha de contato por categoria (`build_dataset.py` já tem o código, ver `data/contato.png` do v1) e corrija as regras antes de treinar.
- **Novo eixo `modo`** (rótulo fraco por fonte, conforme a skill): `chibi` (Superpowers, Chibi_Ultica, Tuxemon), `realista` (LPC, Crawl, UltiCa), `hiper_realista` (Wesnoth em resolução alta e com sombreamento detalhado). **Hiper-realista com licença aberta é escasso**; registre isso no datasheet e não infle a classe com rótulo duvidoso.
- **Meta de tamanho:** 10–20 mil sprites, com `animal` + `antropomorfico` ≥ 30% e `alta` ≥ 20%. Balancear com limite por fonte e categoria (`CAPS` em `build_dataset.py`).

## Mudanças de código necessárias (pixely)

Arquivos: `pixely/build_dataset.py`, `pixely/pixely/train.py`, `pixely/pixely/corrupt.py`, `pixely/pixely/report.py`, `pixely/pixely/predict.py`, `pixely/pixely/eval_test.py`.

1. **`train.py` tem `CATS` fixo** (8 categorias): ler as categorias (e `modo`) do `metadata.csv` e gravá-las no checkpoint/JSON; `predict.py` e `eval_test.py` devem ler de lá.
2. **Early stopping e checkpoint por cabeça.** Hoje usa a soma das perdas de validação; no v1 isso parou o run com 25% dos dados na época 1, porque a categoria sobreajustou cedo enquanto o crítico ainda aprendia.
3. **Crítico com contexto da forma:** o recorte 32×32 é o gargalo provável (flat, pillow e bandas com F1 0,29–0,36; confundidos com chuvisco). Teste o sprite inteiro encaixado em 64–128 px, ou recorte multiescala (32 + 64 + sprite inteiro). Compare pela validação.
4. **Cabeça `modo`** (3 classes), com peso de perda menor por ser rótulo fraco.
5. **Regularização da categoria** (overfitting no v1: gap treino−val 0,14–0,17): mais dropout, mixup/rotação de paleta, mais dados. Considere juntar `tile` e `cenario` ou rotulá-los melhor (50% dos tiles do teste foram para cenário).
6. **Tamanho no git:** se `data/images` do v2 passar de ~100 MB, **não** versionar as imagens. Versionar `metadata.csv`, scripts e commits pinados, e publicar o dataset construído como asset de Release (ou Git LFS, se o dono preferir).
7. `build_dataset.py` já ordena o `os.walk` (determinístico). Manter `fetch_sources.sh` com SHAs pinados para as fontes novas.

## Treino local na RTX 5090 (passo a passo)

```bash
git clone https://github.com/leonardo-moraes360/pixel-artist-skill && cd pixel-artist-skill/pixely
python3 -m venv .venv && source .venv/bin/activate
# Blackwell (sm_120) precisa de wheel CUDA >= 12.8; confira o índice atual em pytorch.org
pip install torch --index-url https://download.pytorch.org/whl/cu128
pip install numpy scipy Pillow matplotlib
python -c "import torch; print(torch.__version__, torch.cuda.is_available(), torch.cuda.get_device_name(0), torch.cuda.get_device_capability(0))"
# esperado: True, 'NVIDIA GeForce RTX 5090', (12, 0)

export PIXELY_WORKERS=14          # gera lotes em paralelo (corrupções rodam na CPU; 16 núcleos)
# 1) reproduzir o v1 na GPU (sanidade, deve bater com MODEL_CARD.md: crítico val ~0,45, categoria val ~0,75)
python pixely/train.py --out runs/gpu_w32 --width 32 --epochs 30 --per-epoch 2000
# 2) varredura de capacidade e de dados (v2: aponte para o novo data/)
for w in 16 32 64 96; do python pixely/train.py --out runs/w$w --width $w --epochs 60 --per-epoch 8000 --patience 10; done
for f in 0.25 0.5; do python pixely/train.py --out runs/w64_f$f --width 64 --frac $f --epochs 60 --per-epoch 8000 --patience 10; done
python pixely/report.py runs                  # curvas, capacidade, curva de aprendizado, matrizes de confusão
# 3) só depois de escolher pela validação:
python pixely/eval_test.py runs/<melhor>
```

- `train.py` usa CUDA e bf16 automaticamente; **o caminho CUDA nunca foi executado** (a sessão anterior era só CPU). Se falhar: `PIXELY_CPU=1` para isolar, corrigir e registrar no PR.
- Monitorar a GPU com `nvidia-smi dmon`. Se ela ficar ociosa, o gargalo é a geração de dados: aumente `PIXELY_WORKERS` ou pré-gere os conjuntos.
- Hoje o caminho do dataset é fixo (`ROOT/data`). Para o v2, adicione `--data <dir>` ao `train.py`.

## Critérios de pronto

- [ ] Dataset v2 construído; folha de contato revisada; `DATASHEET.md` e `ATRIBUICOES.md` atualizados (Wesnoth via `copyrights.csv`, Tuxemon via `ATTRIBUTIONS.md`, CDDA CC-BY-SA 3.0).
- [ ] Varredura com diagnóstico de over/underfitting por cabeça; teste avaliado uma vez.
- [ ] Melhora sobre o v0.1 nas classes `flat`, `pillow` e `bandas` (F1 ≥ 0,5 como meta) e em `animal`/`antropomorfico`.
- [ ] `MODEL_CARD.md` v0.2 com números reais; pesos `.pt` + JSON (Release se > 50 MB).
- [ ] PR com descrição, validações e pendências; sem coautoria nos commits.

## Questões em aberto

- [ ] Dataset v2 grande vai para Release ou Git LFS?
- [ ] Juntar `tile` e `cenario`?
- [ ] Usar Hugging Face/OpenGameArt localmente (com filtro de licença) para ampliar `alta`/`hiper_realista`?

## Contexto do dono (preferências)

- Português do Brasil, tom direto e técnico; começar pelo resultado; separar fatos, hipóteses e pendências.
- Evidência antes de afirmar (métricas, prints, saídas); não declarar sucesso sem validação.
- Investigar antes de perguntar; perguntar só decisões materiais.
- Não modificar sistemas externos, não fazer deploy nem merge sem autorização.
- Usa Aseprite localmente; quer o pixely como verificador independente no loop da skill.

## Depois do pixely v2: raposa (experiments/replicacao/raposa/)

Pendências da v12: mancha escura no topo da cabeça (mapeamento por frequência concentra a faixa escura sutil da referência); olhos menores que os da referência (7 px de altura contra 10 e 8); boca pouco visível (o extrator mede mal a inclinação da boca quando a sombra do creme fica na mesma faixa de luminância). A imagem de referência **não** está no repo (licença desconhecida): peça ao dono e coloque em `experiments/replicacao/raposa/ref/ref.png`. Use o pixely v2 como segundo verificador e aceite ruído só se os dois verificadores concordarem.

## Arquivos para ler ao retomar

- `AGENTS.md`: estrutura e regras do repositório.
- `treino/MODEL_CARD.md`: resultados e limitações do v0.1 (base de comparação).
- `datasets/v1/DATASHEET.md`: como o v1 foi construído.
- `pixely/build_dataset.py`: fatiamento, escala nativa, dedup, split por grupo, `CAPS`.
- `pixely/pixely/train.py`: treino, `TrainStream`, `DEV`, export JSON.
- `pixely/pixely/corrupt.py`: corrupções do crítico.
- `docs/propostas/2026-11-29-ml-local-e-medicao.md`: mudanças da skill aguardando aprovação.
- `experiments/replicacao/raposa/skill-feedback.jsonl`: 12 casos para o SkillOpt (meta: 20+).

---

## Estado final (2026-11-29, sessão local na RTX 5090)

> As seções acima são o handoff original (antes do trabalho). O que vale agora é esta seção. Branch `dataset/pixely-v2`,
> **nada commitado nem enviado**: commits e PR aguardam o ok do dono.

### Correções ao handoff original
- **Wesnoth `copyrights.csv` não cobre unidades** (0 linhas de `images/units`). Licença vem do README do projeto (arte GPL v2+,
  contribuições novas CC BY-SA 4.0); autoria geral em `data/core/about.cfg`. No `metadata.csv`: `GPL-2.0-or-later;CC-BY-SA-4.0`.
- **`Chibi_Ultica` está vazio** no commit pinado do CDDA. Descartado; `chibi` = Superpowers, Tuxemon, BrownLikeBears.
- **Tuxemon:** só monstros com licença **e** autor identificáveis em `ATTRIBUTIONS.md` (60 monstros, 120 sprites). Excluídos
  os sem entrada e o `sharpfin` (autor "N/A"). O parser tinha falhado em 9 entradas com quebra de linha após "licensed under".
- `build_dataset.py` não tinha código de folha de contato: criado `pixely/contato.py`.
- PR #1 já estava mergeado; PR #2 mergeado nesta sessão. Descrição, tópicos e reporte privado de vulnerabilidades: feitos.

### Ambiente
`pixely/.venv`, Python 3.12 + torch 2.11.0+cu128, capability (12, 0). Sanidade do v1 na GPU: 30 épocas em 15 s, crítico
val 0,483, categoria val 0,742 (bate com o model card do v0.1). No zsh, passe argumentos em array (`C=(...)`), não string.

### Dataset v2 (`datasets/v2/`, 76 MB, ver `DATASHEET.md`, `ATRIBUICOES.md`, `FONTES_EXTRA.md`)
- **15.838 sprites**, 2.855 grupos (meta 10–20 mil: ok). `animal` + `antropomorfico` **35,8%** (meta ≥30%: ok).
  Resolução alta **16,6%** (meta 20%: **não atingida**). `hiper_realista` 1.408 (só Wesnoth, muita cavalaria; teste com 87).
- Fontes: v1 (mesmo split, `--v1-splits`), Wesnoth core + campanhas, **22 add-ons do Wesnoth** (fork de coleta, licença por
  repositório, CC BY-NC-ND excluídos), Crawl atual (CC0), CDDA UltiCa + MShockXotto+ + BrownLikeBears (CC BY-SA 3.0), Tuxemon,
  LPC com cabeças de animais. Pinterest descartado. OpenGameArt/Hugging Face não usados.
- Wesnoth: recolor da faixa magenta (algoritmo `recolor_range`), sem ColorMap/máscara/sombra/halo/efeitos, filtro de quadros
  fragmentados e de fundo opaco. `CAPS` limitam humanos dos add-ons.
- Auditoria: nenhum item sem licença, sem autoria ou NC/ND.
- Reprodução: `./fetch_sources.sh raw && ./fetch_sources_extra.sh raw_extra && python3 -I build_dataset.py raw data_v2 --v1-splits data/metadata.csv --extra raw_extra`.

### Modelo v0.2 (`treino/runs/v02/`, ver `MODEL_CARD.md`)
- Largura 64, profundidade 4, crítico com sprite inteiro em escala nativa (canvas 64); checkpoints por cabeça
  (`best_critic.pt`, `best_cat.pt`, 9 MB cada); JSON de pesos (102 MB) **não** versionado, gerado pelo `export.py`.
- **Teste (avaliado uma vez):** crítico 0,858 (macro-F1 0,853), categoria 0,742 (0,785), modo 0,931 (0,786).
  v0.1 no mesmo teste: crítico 0,439, categoria 0,483 (8 classes).
- F1 flat 0,78 / pillow 0,86 / bandas 0,79 (meta ≥0,5: ok; v0.1: 0,22 / 0,36 / 0,48). `animal` 0,71, `antropomorfico` 0,89.
- Categoria: overfitting (gap 0,25–0,37) insensível a dados e a regularização; 38% de `animal` vira `npc_monstro` na validação.
  Validação 0,633 × teste 0,742: variância de split por grupo.
- **Modo:** acurácia perto do baseline (0,79) porque `realista` é 78% dos dados, mas macro-F1 0,80 na validação: chibi ×
  realista é aprendido. Só `hiper_realista` não é confiável (F1 0,46). (A versão anterior desta seção dizia que o modo
  não aprendia: estava errado.)
- Canvas 128 instável com lr 2e-3 (não investigado). Regularização: 2 de 3 runs rodaram e não ajudaram; o 3º falhou porque o
  dataset estava sendo reconstruído.
- Relatórios das varreduras em `runs/v02/varredura/`; runs brutos em `pixely/runs_v2/` (ignorado no git).

### Publicação
- `.github/workflows/publicar-pixely.yml` + `pixely/pixely/export.py`: tag `pixely-v0.2` (ou execução manual) empacota o run,
  testa os pesos, publica artefato e Release com zip (~58 MB) + `.sha256`. Testado localmente; **não rodou no GitHub**.

### Pendências
1. Ok do dono para commits e PR (sem linha de coautoria nos commits). O arquivo deste handoff está em `docs/handoffs/`.
2. Rodar o workflow no GitHub depois do push (tag `pixely-v0.2`).
3. Categoria: critério escrito para `animal` × `npc_monstro` e `antropomorfico` × `personagem`, revisão por grupo.
4. `hiper_realista`: rótulo por item ou retirar o eixo; resolução alta abaixo de 20%.
5. Questões em aberto restantes: juntar `tile` e `cenario` (não avaliado numa config estável); OpenGameArt/Hugging Face para `alta`.
6. Ideia vinda do btw, **não discutida nesta sessão**: "restaurador" imagem→imagem (pares defeito→original do `corrupt.py`,
   saída por índice de paleta). Vira proposta em `docs/propostas/` só se o dono aprovar.
7. Raposa: usar o v0.2 como segundo verificador nas pendências da v12 (referência ainda não está no repo).
8. Skill não alterada; mudanças dependem de aprovação (proposta em `docs/propostas/2026-11-29-ml-local-e-medicao.md`).
