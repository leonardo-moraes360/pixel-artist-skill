# Proposta (novo objetivo do projeto): animação completa de sprites em pixel art nativo (ciclos, *keyframes*, *reframe* e auditoria temporal)

**Status:** Fases 1 (núcleo Go) e 2 (`SKILL.md` → `0.19.0`) aprovadas pelo dono e aplicadas em 2026-12-07; spike PixelOE/K-centroid separado; Fases 3 e 4 mantidas como planejadas no roadmap (aguardando decisão de treino 96/128 px).

## Objetivo integrado ao projeto

Expandir o escopo do `pixel-artist` + `pixely` — hoje focado em **trocar direção** e gerar **1 próximo quadro** em
`64×64` — para incluir como objetivo de primeira classe a **animação completa de sprites em pixel art nativo**: produzir
ciclos coerentes de 4 a 16 quadros a partir de um sprite (ou de *keyframes* de início/fim), com espaço de movimento
preparado antes da animação, consistência temporal de paleta e pivô, e auditoria automatizada da folha final —
mantendo o diferencial central do projeto (**100% local, offline, aberto e em CPU na inferência**).

## Origem e evidência

Pesquisa completa em [2026-12-06-animacao-pixel-art-pixelengine-e-literatura.md](../notas/2026-12-06-animacao-pixel-art-pixelengine-e-literatura.md),
baseada na análise detalhada de [pixelengine.ai/#how-to](https://pixelengine.ai/#how-to) (vídeo técnico, *Results
Guide*, *Reframe Guide*, *Pixelate Guide*, guia MCP e referência da API `v1.1`/`v1.5`) somada a **14 fontes
adicionais** (PixelLab, Retro Diffusion, Ludo.ai, Scenario, God Mode AI, Sprite Sheet Diffusion `arXiv:2412.03685`,
ToonCrafter `arXiv:2405.17933`, Framer `arXiv:2410.18978`, AniDoc `arXiv:2412.14173`, LVCD `arXiv:2409.12960`,
FramePack `arXiv:2504.12626`, U-JiT `arXiv:2611.04764` + JiT `arXiv:2511.13720`, PixelFlow `arXiv:2504.07963` +
PixelDiT `arXiv:2511.20645`, e ecossistema open-source Wan2.1-FLF2V / PixelOE / Proper Pixel Art / Piskel /
`aseprite-mcp`).

Os gargalos atuais do nosso pipeline que esse objetivo resolve diretamente:

1. **Predição 1-a-1 acumula *drift*:** encadear `proximo_quadro` ([gerador.md](../resultados/gerador.md)) degrada a
   silhueta e o tamanho do personagem (atrito G3 em [2026-12-02-atritos-pixely-v0.2.0.md](2026-12-02-atritos-pixely-v0.2.0.md)).
   A literatura (*FramePack*, *ToonCrafter*, *Wan2.1-FLF2V*) e as plataformas (*Pixel Engine `/keyframes`*, *Ludo.ai*)
   mostram que ancorar primeiro e último quadro (ou gerar a sequência em bloco) elimina o *drift* e fecha loops com
   precisão.
2. **Sem controle de ação nem de pose:** hoje `proximo_quadro` não distingue `idle`, `walk`, `run`, `attack` ou `death`.
   *Pixel Engine* demonstra a importância do roteiro temporalmente denso e do orçamento de quadros por ação; *PixelLab*
   e *Sprite Sheet Diffusion* mostram que condicionar em **esqueleto/pose** desambigua movimento com modelos muito
   menores — algo que já podemos extrair dos ossos da nossa `sintese3d`
   ([2026-12-05-complemento-datasets-v7-v7s-ia.md](../notas/2026-12-05-complemento-datasets-v7-v7s-ia.md)).
3. **Sprites apertados geram animação comprimida ou `borda_cortada`:** o *Reframe Guide* do *Pixel Engine* resolve isso
   antes da geração com padding ancorado (`1.3x–1.8x`, âncora inferior para pulo, lado oposto para golpe).
4. **Falta auditoria temporal de spritesheet:** `checar_sprite --sheet`
   ([checar.go](../../internal/engine/checar/checar.go)) já verifica borda e grade, mas ainda não mede *flicker* de
   paleta entre quadros (problema explícito no *Pixel Engine* acima de ~24 cores e tema central do *LVCD*), salto
   abrupto de pivô/centro de massa, variação anômala de área (G3) nem continuidade do fechamento de loop
   (`quadro_N → quadro_0`).
5. **Teto de 64×64 no gerador:** bloqueia os personagens detalhados (48–128 células) já preparados em `v7s` e `v8_ia`
   ([2026-12-05-gerador-detalhados-e-ia-sintetica.md](../handoffs/2026-12-05-gerador-detalhados-e-ia-sintetica.md)).
   *U-JiT*, *PixelFlow* e *PixelDiT* apontam como escalar DiT **sem VAE** (mantendo `x-prediction` e saída na paleta
   da origem) para `96×96 → 128×128` e sequências multi-quadro.

---

## Plano em 4 fases

### Fase 1 — Ferramentas determinísticas no binário Go (`pixely`, sem treino neural)

Implementação imediata em [normalizar.go](../../internal/engine/normalizar/normalizar.go),
[checar.go](../../internal/engine/checar/checar.go) e [mcp.go](../../internal/mcp/mcp.go) (todas as flags opcionais e
retrocompatíveis):

1. **Enquadramento pré-animação (*reframe*) em `normalizar_sprite`:**
   - Novas opções `--enquadrar` (`escala` padrão `1.5`, faixa `1.0–3.0`; `ancora`: `centro`, `base`, `esquerda`,
     `direita`, `topo`; `preenchimento`: `transparente`, `solido:#rrggbb`, `estender-borda`).
   - Preserva escala nativa 1:1 (nunca reamostra) e devolve no JSON o deslocamento `(offset_x, offset_y)` aplicado,
     permitindo reverter ou manter o pivô consistente em todos os quadros da folha.
2. **Auditoria temporal em `checar_sprite --sheet`:**
   - **`flicker_paleta`:** fração de cores que aparecem em apenas 1 quadro isolado ou mudam entre quadros adjacentes em
     pixels estáticos da silhueta.
   - **`estabilidade_area` e `estabilidade_altura`:** razão min/max de área e altura da silhueta ao longo da folha
     (captura encolhimento tipo G3 e explosão de proporção).
   - **`deriva_pivo`:** variação máxima de `base_y` (linha dos pés) e salto do centro de massa entre quadros adjacentes.
   - **`fechamento_loop` (opcional `--loop`):** compara distância estrutural/de pivô entre o último quadro e o primeiro
     (alerta quando o salto de retorno excede 2× a mediana dos passos internos).
3. **Quantização conjunta de folha em `normalizar_sprite`:**
   - Opção `--sheet WxH` em `normalizar_sprite` para extrair uma **paleta mestre unificada em OKLab** sobre todos os
     quadros antes de quantizar, eliminando cintilação cromática quadro a quadro.
   - Avaliar em benchmark interno a pré-expansão de contorno sensível a contraste (estilo *PixelOE* / *K-centroid*) para
     recuperação de sprites externos sem apagar traços de 1 px.

### Fase 2 — Regras de animação na skill `SKILL.md` (pendente de aprovação explícita do dono, §9)

Nenhuma alteração será feita em [SKILL.md](../../plugins/pixel-artist/skills/pixel-artist/SKILL.md) sem aprovação
explícita do dono (e consequente incremento de `version` no `plugin.json`). Texto proposto para a seção de animação:

1. **Roteiro de movimento temporalmente denso:** antes de desenhar ou gerar um ciclo, descrever o movimento em três
   estágios físicos objetivos — *estado inicial → transições por fase (antecipação, ação, *follow-through*) → conclusão
   ou retorno ao loop* — evitando adjetivos abstratos de humor.
2. **Orçamento empírico de quadros e pose inicial:** usar como referência inicial `idle: 4–8`, `walk: 6–8`, `run: 4–8`,
   `attack: 8–12`, `death: 6–8`; em ciclos dinâmicos (corrida/galope/caminhada), partir de uma pose já em movimento em
   vez de repouso rígido.
3. **Espaço de movimento antes de animar:** aplicar *reframe* (`1.3x–1.8x`, âncora inferior para pulo, lado oposto para
   golpe/projétil) antes de criar quadros de ações amplas, evitando `borda_cortada`.
4. **Limpeza e polimento pós-auditoria:** após `checar_sprite --sheet` (temporal) e `revisar_sprite`, fazer o retoque
   dos 10% finais (pixels soltos, tempo de *hitstop*/FPS) em editor de pixel art (Aseprite, Piskel ou integração
   `aseprite-mcp`).

### Fase 3 — Evolução do gerador neural v2 (`treino/` + `pixely`)

Construída sobre a base já pronta de `v7_pares_{96,128}_d8`, `v7s_pares_{96,128}_d8` (36.523 quadros em 128 px com 8
direções e normal maps) e `v8_ia` ([2026-12-05-complemento-datasets-v7-v7s-ia.md](../notas/2026-12-05-complemento-datasets-v7-v7s-ia.md)):

1. **Canvas `96×96 → 128×128` em espaço de pixel sem VAE:**
   - Avaliar upgrade do DiT em [treinar.py](../../treino/pixely/gerador/treinar.py) para estrutura hierárquica tipo
     **U-JiT** / **PixelDiT** (patch + refinamento em nível de pixel) mantendo `x-prediction`, classificação sobre a
     paleta da origem e alfa binário.
2. **Modo *keyframes* / *in-betweening* anti-*drift* (`interpolar_keyframes`):**
   - Condicionar o gerador em **dois quadros âncora** (`quadro_inicio`, `quadro_fim`, e posição relativa `t ∈ (0, 1)` ou
     bloco de `N` quadros simultâneos), inspirado em *FramePack* e *ToonCrafter*.
   - Para ciclos fechados (*loop*), passar `quadro_fim = quadro_inicio` garante retorno exato sem acúmulo de erro.
3. **Condicionamento por ação e esqueleto/pose:**
   - Exportar esqueletos 2D projetados (pontos-chave de cabeça, tronco, mãos, pés, arma) diretamente do `render.py` da
     `sintese3d` durante o render Blender, gerando pares `(referência, sequência de poses 2D, sequência de quadros)` sem
     custo manual de anotação (linha *Sprite Sheet Diffusion* / *PixelLab*), com opção de travar região da cabeça
     (*fixed-head*).
   - Condicionar também em rótulo de ação (`idle`, `walk`, `run`, `attack`, `jump`, `hit`, `death`) já presente nos
     metadados de `v5`/`v7`/`v7s`.
4. **Destilação para CPU (poucos passos + CFG=1.0):**
   - Adotar destilação de *guidance* (como no *Pixel Engine v1.5*, CFG=1.0 em poucos passos) para manter o tempo de
     inferência em ONNX/CPU ([binario.md](../desenvolvimento/binario.md)) na casa de sub-segundo por quadro.

### Fase 4 — Novas ferramentas MCP e exportação pronta para engine

Quando o modelo da Fase 3 atingir os critérios de validação:

1. Expor `animar_sprite` (entrada: sprite + `acao` + `quadros` + `enquadrar` opcional + `pose_guia` opcional) e
   `interpolar_keyframes` (entrada: lista de `{indice, imagem, peso}` + `total_quadros`) em
   [mcp.go](../../internal/mcp/mcp.go) e [gerador.go](../../internal/engine/gerador/gerador.go).
2. Exportar folha horizontal PNG + manifesto JSON enxuto (dimensões da célula, `base_y`/pivô, lista de quadros, FPS
   sugerido, flag `loop` e hash de paleta), compatível com Aseprite e Godot (`AnimatedSprite2D` / `SpriteFrames`).
3. Preservar compatibilidade com o fluxo modular já aprovado
   ([2026-12-05-sprites-modulares-pixely.md](2026-12-05-sprites-modulares-pixely.md)): futura flag `--base_camada` para
   animar peças modulares sincronizadas ao corpo-base.

---

## Critérios verificáveis

- **Fase 1 (Go / `pixely`):**
  - `go test ./...` cobrindo `--enquadrar` (escala 1:1 preservada, âncoras, preenchimentos, offset reportado),
    auditoria temporal de `--sheet` (`flicker_paleta`, `estabilidade_area`, `deriva_pivo`, `fechamento_loop`) e
    quantização conjunta de folha sem quebra de retrocompatibilidade.
  - Em folhas reais do `v7` (validação), taxa de falso alerta temporal `< 5%`, enquanto folhas corrompidas
    sinteticamente (flicker de 1 quadro, encolhimento de 15%, salto de pivô ≥ 3 px, loop quebrado) são detectadas com
    revocação ≥ 95%.
- **Fase 2 (`SKILL.md`):**
  - Aprovação explícita do dono antes de editar `SKILL.md` e incrementar `plugin.json`; CI (`job skill` e `job docs`)
    verde.
- **Fase 3 (Gerador v2 em `treino/`):**
  - No conjunto de validação real (`v7` detalhados, sem IA na validação), `interpolar_keyframes` e ciclos de 4–8
    quadros superam `g06b` e o baseline "copiar a origem" com tolerância de 1 px, com **zero degradação de área**
    (razão de altura dentro de `[0,92; 1,08]` ao longo de 8 quadros — resolvendo G3) e aprovação pelo revisor do
    `pixely` + auditoria temporal da Fase 1.
  - Paridade Go × Python conferida por goldens em `internal/testdata/goldens/` antes de qualquer atualização de
    `internal/models/MANIFESTO`.
- **Fase 4 (MCP):**
  - Testes de integração em `internal/mcp/mcp_test.go` cobrindo `animar_sprite` e `interpolar_keyframes`, saída em
    spritesheet + JSON de metadados e validação automática com `checar_sprite --sheet --loop`.

---

## Decisão e validação (2026-12-07)

Aprovação por fases registrada pelo dono em 2026-12-07:

- **Fase 1 (núcleo determinístico em Go — aplicada):**
  - Espaço perceptual e quantização determinística em OKLab ([oklab.go](../../internal/engine/imagem/oklab.go)).
  - Enquadramento 1:1 (`--enquadrar`, `--escala`, `--ancora`, `--preenchimento`, devolvendo `offset_x`/`offset_y`) e
    quantização conjunta de spritesheet em OKLab (`--sheet WxH`) em
    [normalizar.go](../../internal/engine/normalizar/normalizar.go) e
    [enquadrar.go](../../internal/engine/normalizar/enquadrar.go).
  - Auditoria temporal (`flicker_paleta`, `estabilidade_area`, `estabilidade_altura`, `deriva_pivo`) e fechamento de
    loop (`--loop` / `fechamento_loop`) em [temporal.go](../../internal/engine/checar/temporal.go) e
    [checar.go](../../internal/engine/checar/checar.go), expostos na CLI ([main.go](../../cmd/pixely/main.go)) e no MCP
    ([mcp.go](../../internal/mcp/mcp.go)).
  - **Validação empírica em 105 sequências reais do split de validação do `v7` (`v7_pares.npz`, N ≥ 3 quadros):**
    - Falsos alertas em folhas reais (alvo `< 5%`): `flicker_paleta` **3,81%** (4/105), `estabilidade_area` **0,95%**
      (1/105), `estabilidade_altura` **0,00%** (0/105), `deriva_pivo` **1,90%** (2/105), `fechamento_loop` **2,86%**
      (3/105).
    - Revocação em corrupções sintéticas (alvo `≥ 95%`): flicker de 1 quadro **100%** (105/105), encolhimento de 15%
      **100%** (105/105), salto de pivô de 3 px **100%** (105/105), loop quebrado **100%** (105/105).
  - O benchmark exploratório de pré-expansão PixelOE / K-centroid ficou separado para avaliação posterior.
- **Fase 2 (`SKILL.md` §9 — aplicada na versão `0.19.0`):**
  - Aplicada em [SKILL.md](../../plugins/pixel-artist/skills/pixel-artist/SKILL.md) (§7, §8 e §10) com bump em
    [plugin.json](../../plugins/pixel-artist/.claude-plugin/plugin.json) (`0.18.0 → 0.19.0`), conciliando na tabela da
    §7 `ataque: 3–6 (retrô/simples); 8–12 (fluido/detalhado)` e incluindo `run` e `morte`.
- **Fases 3 e 4 (gerador neural v2 + ferramentas MCP dedicadas):**
  - Mantidas como **planejadas no roadmap**, aguardando validação de uso da Fase 1 e decisão de treino 96/128 px
    ([2026-12-05-gerador-detalhados-e-ia-sintetica.md](../handoffs/2026-12-05-gerador-detalhados-e-ia-sintetica.md)).
