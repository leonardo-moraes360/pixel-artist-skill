# Como funciona a animação moderna de pixel art (e como aplicar no Paprika)

**Status (2026-12-07):** **encerrado / pausado por hora** por decisão do dono (ver [2026-12-07-decisoes-pendencias-secundarias.md](2026-12-07-decisoes-pendencias-secundarias.md)). Mantido como referência técnica arquivada caso o plano em 3 camadas do Paprika seja retomado no futuro; no `pixely`, as ferramentas determinísticas correspondentes já foram entregues nas Fases 1 e 2 de [2026-12-06-animacao-ciclos-completos-e-keyframes.md](../propostas/2026-12-06-animacao-ciclos-completos-e-keyframes.md).

Guia técnico consolidado a partir de [pixelengine.ai/#how-to](https://pixelengine.ai/#how-to), das 14 fontes
levantadas em [2026-12-06-animacao-pixel-art-pixelengine-e-literatura.md](2026-12-06-animacao-pixel-art-pixelengine-e-literatura.md)
e da proposta [2026-12-06-animacao-ciclos-completos-e-keyframes.md](../propostas/2026-12-06-animacao-ciclos-completos-e-keyframes.md),
escrito para servir de referência prática na evolução das capacidades de pixel art do **Paprika**.

---

## 1. Por que ferramentas comuns falham em animação de pixel art

Modelos genéricos de imagem e vídeo (e mesmo rasterizações 2D ingênuas) quebram pixel art por quatro motivos
estruturais:

1. **Espaço contínuo × grade discreta (o gargalo do VAE):** modelos latentes comprimem a imagem num VAE contínuo (8× ou
   16×). Na reconstrução, bordas de 1 px viram gradientes suaves, surgem *mixels* (células de tamanhos diferentes) e
   uma arte de 24 cores vira um PNG de 10.000+ cores com anti-aliasing.
2. **Falta de intenção por pixel:** em baixa resolução (`32×32` a `128×128`), 1 pixel define um olho, uma fivela ou o
   alinhamento de uma lâmina. Média estatística ou rotação *nearest-neighbor* pura cria serrilhado, furos internos e
   pixels órfãos.
3. **Incoerência temporal (*flicker* e *drift*):**
   - **Flicker cromático:** quantizar cada quadro separadamente faz pixels estáticos pularem entre dois tons vizinhos
     da paleta a cada frame (especialmente acima de ~24 cores).
   - **Drift autorregressivo:** prever quadro a quadro (`f0 → f1 → f2 → ...`) acumula erro (*exposure bias*): o
     personagem encolhe, perde detalhes ou não fecha o loop no retorno para `f0`.
4. **Falta de espaço de movimento no canvas:** um sprite recortado rente à silhueta não tem margem para arco de espada,
   pulo ou recuo — o modelo comprime o gesto ou corta extremidades na borda (`borda_cortada`).

---

## 2. Como funciona o pipeline completo (Pixel Engine + estado da arte)

O fluxo que funciona em produção hoje combina **etapas determinísticas** (antes e depois) com **síntese/interpolação
controlada no meio**:

```
┌──────────────────┐    ┌────────────────────────┐    ┌───────────────────────────┐    ┌───────────────────────┐
│ 1. Preparação    │───▶│ 2. Controle de ação    │───▶│ 3. Geração / Interpolação │───▶│ 4. Pós-processamento  │
│ • Pixelate 1:1   │    │ • Roteiro temporal     │    │ • Espaço de pixel sem VAE │    │ • Paleta conjunta     │
│ • Reframe 1.3-1.8│    │ • Pose inicial em ação │    │ • Keyframes (início+fim)  │    │ • Auditoria temporal  │
│ • Âncora + pivô  │    │ • Orçamento de quadros │    │ • Guia de esqueleto/pose  │    │ • Retoque 10% finais  │
└──────────────────┘    └────────────────────────┘    └───────────────────────────┘    └───────────────────────┘
```

### Etapa 1 — Preparação do sprite (determinística)

- **Recuperação de grade (*Pixelate*):** antes de animar artes externas ou geradas em alta resolução, detecta-se o passo
  da grade nativa, remove-se anti-aliasing e reduz-se à escala 1:1. Métodos de referência:
  - **[PixelOE](https://github.com/KohakuBlueleaf/PixelOE):** expande contornos e detalhes de alto contraste *antes* do
    *downscale* para que traços de 1 px (olhos, bordas) não desapareçam.
  - **[Proper Pixel Art](https://github.com/KennethJAllen/proper-pixel-art)** e
    **[pixel-art-fixer](https://github.com/Retro-Diffusion/pixel-art-fixer):** detectam a grade real por bordas (Canny /
    projeção de gradiente) e reamostram cada célula para 1 pixel sólido (ex.: *K-centroid downscaling* do
    [Retro Diffusion](https://www.retrodiffusion.ai/)).
- **Enquadramento pré-animação (*Reframe*, `pixelengine.ai/guides/reframe`):**
  - Coloca o sprite numa grade quadrada maior (`1.3x–1.8x` do lado maior) sem reamostrar.
  - A **âncora** depende da ação: **base** para pulos, **lado oposto** para golpes/projéteis, **centro** para *idle*
    ou explosões.
  - Preenchimento transparente, cor sólida ou extensão de borda (`edge-extend`).

### Etapa 2 — Controle de movimento (antes de sintetizar quadros)

Os sistemas modernos usam três mecanismos complementares para remover ambiguidade:

1. **Roteiro temporalmente denso (`pixelengine.ai/guides/animate`):** em vez de adjetivos abstratos (*"cast a cool
   spell"*), descreve-se a física quadro a fase em 25–50 palavras:
   `estado inicial → antecipação/ação com transições ("begins by…", "then…", "as…") → follow-through / retorno ao loop`.
2. **Pose inicial coerente e orçamento empírico de quadros:**
   - Para ciclos dinâmicos (corrida, galope, caminhada), começar de uma **pose já em movimento** produz ciclos muito
     melhores do que começar de uma pose parada ereta.
   - Faixas empíricas que equilibram fluidez e estabilidade: **idle** `4–8`, **walk** `6–8`, **run** `4–8`, **attack**
     `8–12`, **death** `6–8` (no Pixel Engine, 4 e 16 quadros degradam um golpe que fica ótimo em 8–10).
3. **Condicionamento geométrico (esqueleto, *keypoints* ou *keyframes*):**
   - **Esqueleto / Pose Guider:** [PixelLab](https://www.pixellab.ai/) (`/v2/animate-with-skeleton`, com opção
     `fixed-head`) e [Sprite Sheet Diffusion](https://arxiv.org/abs/2412.03685) (*ReferenceNet* para identidade +
     *Pose Guider* leve para movimento) provam que separar **quem é o personagem** de **como ele se move** reduz
     drasticamente alucinações.
   - **Trajetórias de pontos-chave:** [Framer](https://arxiv.org/abs/2410.18978) e
     [AniDoc](https://arxiv.org/abs/2412.14173) guiam a interpolação com poucos *keypoints* arrastáveis (mão/arma,
     pé, cabeça) e correspondência explícita entre quadros.
   - **Keyframes de início/meio/fim:** Pixel Engine (`POST /keyframes`, 3–20 quadros com `index`, `strength` e
     `placement`), [Ludo.ai](https://ludo.ai/) (até 3 poses-chave + *motion transfer* de vídeo),
     [ToonCrafter](https://arxiv.org/abs/2405.17933) e [Wan2.1-FLF2V](https://huggingface.co/Wan-AI/Wan2.1-FLF2V-14B-720P).

### Etapa 3 — Como funcionam os modelos de geração e interpolação por dentro

Cinco ideias arquiteturais explicam o salto de qualidade recente:

| Mecanismo | Como funciona | Referências |
|---|---|---|
| **Espaço de pixel sem VAE + `x-prediction`** | Em vez de comprimir com VAE e prever ruído ($\epsilon$) ou velocidade ($v$), o Transformer opera direto nos pixels e prevê a imagem limpa ($x_0$) na variedade real da arte, preservando bordas de 1 px e alfa binário. | [JiT](https://arxiv.org/abs/2511.13720), [U-JiT](https://arxiv.org/abs/2611.04764) (vídeo em pixel-space), `pixely` ([gerador.md](../resultados/gerador.md)) |
| **Escala hierárquica / multiescala em pixel-space** | Resolve o custo quadrático de tokens ao subir de `64×64` para `128×128` / `256×256`: **PixelFlow** faz cascata de resolução no fluxo (baixa res no ruído alto, alta res no detalhe); **PixelDiT** usa um DiT no nível de *patch* (semântica) + um DiT leve no nível de *pixel* (textura). | [PixelFlow](https://arxiv.org/abs/2504.07963), [PixelDiT](https://arxiv.org/abs/2511.20645), [U-JiT](https://arxiv.org/abs/2611.04764) |
| **Saída discreta na paleta da origem** | Em vez de regressão RGB contínua seguida de quantização ruidosa, o modelo classifica cada pixel diretamente nos índices da paleta do sprite de entrada (ou usa *Gumbel-softmax* / *straight-through* no treino). Elimina cor inventada e *mixels*. | `pixely` (`modelo_paleta.py`), [SD-πXL](https://arxiv.org/abs/2410.06236) |
| **Prevenção de *drift* com âncoras início/fim** | Em vez de encadear `f0 → f1 → f2 → ...`, empacota-se o contexto em custo $O(1)$ e usa-se amostragem bidirecional ancorada nos extremos (`f0` e `f_fim`). Para um loop perfeito, `f_fim = f0`. | [FramePack](https://arxiv.org/abs/2504.12626), [ToonCrafter](https://arxiv.org/abs/2405.17933), Pixel Engine `/keyframes` |
| **Destilação de poucos passos (CFG = 1.0)** | Destila *classifier-free guidance* no modelo (como no `pixel-engine-v1.5`, que rejeita `negative_prompt` e roda em CFG=1.0), cortando pela metade o custo de inferência por passo e viabilizando execução rápida. | Pixel Engine `v1.5`, Flow Matching destilado |

### Etapa 4 — Consistência temporal, auditoria e polimento final

- **Paleta travada na folha inteira (*Pixel Lock*):** [Scenario](https://www.scenario.com/) e
  [LVCD](https://arxiv.org/abs/2409.12960) evitam *flicker* mantendo atenção/paleta compartilhada entre todos os
  quadros. Em pós-processamento determinístico, extrair uma única paleta em **OKLab** sobre a folha inteira antes de
  mapear cada quadro elimina cintilação de quantização.
- **Limpeza humana/assistida dos 10% finais:** tanto Pixel Engine (com [Piskel](https://www.piskelapp.com/) embutido)
  quanto Retro Diffusion (com Aseprite) assumem que a geração/interpolação entrega 85–90% do trabalho e o editor fecha
  os 10% finais (pixels soltos, cantos em L, ajuste de *hitstop*/duração de frame).

---

## 3. Diagnóstico: o que o Paprika já tem hoje para pixel art

Analisando as ferramentas atuais de sprite e rig do MCP do Paprika (ADR 0013 e ADR 0022), o Paprika já possui uma base
**muito mais avançada do que editores simples como o Piskel**:

| Capacidade | Estado atual no Paprika |
|---|---|
| **Sprite nativo indexado / RGBA** | `create_sprite`, `paint_pixels`, `get_pixels`: grade até `1024×1024`, paleta indexada (até 256 cores, índice `0` transparente, suporte a `$token`), múltiplas camadas (até 64), até 512 quadros, *linked cels*, *undo batches*. |
| **Timeline e tags de animação** | `edit_frames`: `insert`/`delete`/`move`/`duplicate`, duração individual por quadro em ms, `tags` (`forward`, `reverse`, `pingpong`, `pingpong_reverse`, `repeat`). |
| **Rig esqueletal FK (*cutout*) + Bake** | `set_rig`, `pose_rig`, `get_rig`, `bake_rig`: hierarquia de ossos (até 64) ligados a `sprite_layer`, poses FK (`dx`, `dy`, `rotation`) por quadro com `linkCelsFrom`, renderização ao vivo (`spriteRaster`) e *bake* pixel-a-pixel para cels editáveis mantendo índices da paleta. |
| **Preview de animação** | `preview_animation`: *filmstrip* rotulado com durações, expansão de `playOrder`, *onion skinning* configurável (`before`/`after`/cores/loop/tag), overlay de ossos FK (`showRig`) e diagnóstico de transições estáticas (quadros consecutivos idênticos). |
| **Import / Export para engines** | `import_sprite` (`.aseprite/.ase`, PNG único, folha com `slice`, lista de PNGs, mapeamento para paleta `.gpl` em OKLab com `paletteMatch: exact|nearest`) e `export_sprite` (`sheet` com presets `paprika`, `aseprite` e **Godot 4 `SpriteFrames .tres`**, `gif`, `webp`, `frames` zip e `filmstrip`). |

**Onde o Paprika já vence o Pixel Engine:** edição multi-camada indexada real, rig FK nativo com *bake* reversível,
import `.aseprite`, exportação direta para Godot 4 `.tres`, *onion skinning* e custo zero local.

**Onde estão as lacunas claras** (o que vale construir no Paprika):

1. Falta **reframe / resize de canvas ancorado** que mova cels, camadas e raízes do rig FK juntos.
2. `pose_rig` exige informar cada quadro manualmente — falta **interpolação de keyframes do rig** (com *easing*,
   *squash/stretch*, `fixed_head` e fechamento de loop).
3. `bake_rig` faz rasterização rígida de camadas rotacionadas — falta **rotação pixel-art-aware** (*RotSprite* /
   *cleanEdge* / *pixel-perfect*) + **contorno seletivo pós-composição** (evitar costuras duplas entre juntas) e
   limpeza de pixels órfãos.
4. `import_sprite` espera pixel art já em grade 1:1 — falta modo **Pixelate / Grid Recovery** (*PixelOE* / *Proper
   Pixel Art* / *K-centroid* + quantização conjunta OKLab de folha inteira).
5. `preview_animation` só checa quadros estáticos repetidos — falta **auditoria temporal** (`borda_cortada`, *flicker*
   de paleta, estabilidade de área/altura, deriva de pivô `base_y`, fechamento de loop).
6. O rig FK sozinho não cobre **movimento orgânico / mudança de perspectiva** (capa, fogo, cabelo, rotações 4–8
   direções, *smear frames* de ataque) — falta uma **ponte de *in-betweening* / geração externa ou local** plugada nos
   *keyframes* e `worldPoses` que o Paprika já calcula.

---

## 4. Plano prático de melhorias para o Paprika (em 3 camadas)

### Camada 1 — Ganhos determinísticos de altíssimo impacto (100% dentro do Paprika, sem IA)

São melhorias puramente algorítmicas que elevam imediatamente a qualidade da animação no Paprika:

1. **`reframe_sprite` (ou modo em `edit_frames` / `update_sprite`):**
   - Parâmetros: `scale` (`1.0–3.0`) ou `gridWidth`/`gridHeight` alvo, `anchor` (`center`, `bottom`, `left`, `right`,
     `top`, `bottom-left`, etc.) e `fill` (`transparent`, índice de paleta, `edge-extend`).
   - Desloca todos os cels de todas as camadas em números inteiros (nunca reamostra) **e soma o mesmo `(dx, dy)` às
     raízes do rig FK** (`parentId: null`), preservando 100% da animação existente.
2. **`interpolate_rig` (interpolação de *keyframes* FK + presets de ciclo):**
   - Dado um conjunto de quadros-chave esparsos no rig (ex.: quadros `0`, `3`, `6` e opcionalmente `loop: true` que
     trata o quadro `N` como igual ao `0`), preenche automaticamente os quadros intermediários:
     - Interpolação angular pelo menor arco (`shortest-angle`), com curvas de *easing* (`linear`, `ease-in`,
       `ease-out`, `ease-in-out`, `overshoot`/antecipação).
     - Suporte a `lockBones` (ex.: `["head"]`, equivalente ao *fixed-head* do PixelLab, travando rotação absoluta da
       cabeça em espaço de mundo enquanto o torso balança).
     - Presets paramétricos opcionais de ciclos básicos (`idle`, `walk`, `run`, `jump`, `attack_slash`) gerando poses
       iniciais prontas sobre um rig padrão (`root → torso → head / arm_l / arm_r / leg_l / leg_r`).
3. **Qualidade de rasterização e pós-composição no `bake_rig` (e no `spriteRaster`):**
   - **Rotação limpa para pixel art:** trocar ou oferecer modo `rotationFilter: "nearest" | "rotsprite" | "clean_edge"`
     (amostragem *RotSprite* — upscale 3× com Scale2x/EPX, rotação e downsample — ou *cleanEdge* para evitar buracos e
     degraus quebrados em braços/espadas girados).
   - **Pós-processamento opcional no `bake_rig`:**
     - `cleanupOrphans`: remove pixels isolados de 1 px gerados por rotação.
     - `postOutline`: aplica contorno externo seletivo **na silhueta composta final** (em vez de manter contornos
       internos duplicados sobrepostos entre ombro/braço/torso).
     - **Suporte a *smear frame*:** ferramenta ou opção de gerar arco de movimento (*motion smear*) entre duas posições
       de uma ponta de osso (`tip` do quadro `t-1` ao quadro `t`, ex.: ponta da espada), pintado com índices da paleta
       da arma/efeito.
4. **Modo *Pixelate* / recuperação de grade no `import_sprite`:**
   - Novo bloco opcional `pixelate: { mode: "auto_grid" | "pixeloe" | "k_centroid", targetWidth?, targetHeight?, maxColors?: 24, sharedPalette?: true, cleanAlpha?: true }`.
   - Quando `src` for uma folha ou lista de quadros vinda de rascunho/IA, calcula uma **única paleta em OKLab sobre
     todos os quadros** (`sharedPalette: true`, padrão 24 cores) e aplica alfa binário, eliminando *flicker* já na
     importação.
5. **Auditoria temporal nativa no `preview_animation` (e `lint_design`):**
   - Expandir o retorno de diagnóstico do `preview_animation` (que hoje só lista `staticTransitions`) com:
     - `clippedEdges`: quadros cujos pixels opacos encostam na borda do grid (sinaliza necessidade de `reframe_sprite`).
     - `pivotDrift`: variação de `baseY` (linha inferior da silhueta) e salto de centro de massa entre frames.
     - `areaStability`: razão `minArea / maxArea` e `minHeight / maxHeight` (detecta encolhimento/explosão).
     - `paletteFlicker`: pixels estáticos que trocam de índice de cor entre quadros consecutivos ou cores usadas em
       apenas 1 quadro.
     - `loopSeam`: distância estrutural e de pivô entre o último quadro da tag e o primeiro quando `repeat != 1`.

### Camada 2 — Fluxo híbrido: Paprika como orquestrador de *keyframes* e *pose-guides* para IA

Esta é a maior oportunidade estratégica do Paprika: **o Paprika já possui tudo que falta às interfaces web de IA**
(paleta indexada, camadas, rig FK com `worldPoses`, *onion skin*, *tags* e exportação para Godot). Em vez de substituir
o editor por uma caixa-preta, o Paprika pode plugar qualquer motor de animação (Pixel Engine API, PixelLab API,
`pixely` local, ou ComfyUI/Wan2.1) num fluxo fechado:

1. **No Paprika:** o artista/agente monta o sprite-base (paleta indexada fechada), aplica `reframe_sprite` (`1.5×`) e
   cria **2 ou 3 *keyframes*** (usando `pose_rig` + pequenos ajustes manuais) ou exporta a sequência de **`worldPoses`**
   (esqueleto 2D por quadro) + a **paleta exata** + um **roteiro temporal estruturado** (`estado inicial → transições
   → loop`).
2. **Motor externo ou local (plugin / provedor plugável):**
   - Recebe `keyframes` (ou `frame_0` + `worldPoses` + `actionPrompt` + `frameCount` + `palette`).
   - Gera os quadros intermediários ou o ciclo orgânico completo (capa, cabelo, partículas, perspectiva).
3. **Retorno limpo ao Paprika:**
   - Importa o resultado como nova camada ou novo sprite com `import_sprite(..., palette: originalPalette, paletteMatch: "nearest")`
     + `sharedPalette`, garantindo zero deriva de cor.
   - Roda `preview_animation` com auditoria temporal + *onion skinning*.
   - Artista/agente usa `paint_pixels` para polir os 10% finais e exporta com `export_sprite(format: "sheet", json: "godot")`.

### Camada 3 — Se o Paprika quiser embutir um motor próprio leve (local / ONNX)

Se no futuro o Paprika quiser rodar interpolação/animação localmente sem depender de API paga em nuvem, o aprendizado
das 14 fontes e do `pixely` aponta uma receita bem definida:

- **Nunca use VAE contínuo** para pixel art nativa: opere em **espaço de pixel** com **Flow Matching + `x-prediction`**
  (linha [JiT](https://arxiv.org/abs/2511.13720) / [U-JiT](https://arxiv.org/abs/2611.04764) /
  [PixelDiT](https://arxiv.org/abs/2511.20645)).
- **Saída como classificação sobre a paleta do sprite** (os mesmos ≤ 256 índices que o Paprika já usa no modo
  `indexed`!) + canal de alfa binário.
- **Comece por *in-betweening* ancorado em 2 quadros** (`quadro_inicio`, `quadro_fim`, `t ∈ (0,1)` + mapa opcional de
  ossos 2D do `get_rig`/`worldPoses`): é dramaticamente mais fácil de treinar, exige muito menos parâmetros, não sofre
  *drift* ([FramePack](https://arxiv.org/abs/2504.12626)) e fecha loops automaticamente quando `quadro_fim = quadro_inicio`.
- **Destile para poucos passos (4–8 passos, CFG = 1.0)** para rodar em ONNX Runtime / WebGPU no próprio editor.

---

## 5. Ordem sugerida de implementação no Paprika

| Prioridade | Melhoria no Paprika | Esforço | Impacto imediato |
|---|---|---|---|
| **1** | `reframe_sprite` (canvas ancorado + deslocamento automático das raízes FK) | Baixo | Elimina `borda_cortada` e prepara qualquer sprite para animação |
| **2** | Diagnósticos temporais no `preview_animation` (`clippedEdges`, `pivotDrift`, `areaStability`, `paletteFlicker`, `loopSeam`) | Baixo | Fecha o loop de feedback para humanos e agentes |
| **3** | `interpolate_rig` (interpolação FK entre *keyframes* + *easing* + `lockBones` + fechamento de loop) | Médio | Transforma o rig atual do Paprika num animador real com pouquíssimas chamadas |
| **4** | `bake_rig` com filtro *RotSprite*/*cleanEdge*, limpeza de pixels órfãos, contorno externo pós-composição e *smear arc* | Médio | Tira o aspecto "recorte girado" do rig *cutout* sem precisar de IA |
| **5** | Modo `pixelate` no `import_sprite` (*auto-grid* / *PixelOE* / *K-centroid* + paleta OKLab conjunta na folha) | Médio | Permite importar artes de rascunho/IA em pixel art 1:1 limpo e sem *flicker* |
| **6** | Ponte plugável de *keyframes* / `worldPoses` para motor neural (`pixely` local, Pixel Engine, PixelLab ou ComfyUI) | Médio–Alto | Resolve movimentos orgânicos (capa, fogo, rotações 4–8 dir) mantendo o Paprika no controle |

---

## 6. Fontes de referência

- **Alvo principal:** [Pixel Engine (`pixelengine.ai/#how-to`)](https://pixelengine.ai/#how-to) · Vídeo [Why AI is so bad at pixel art animation](https://www.youtube.com/watch?v=fsH4T9JjUpo) · Guias `/guides/animate`, `/guides/reframe`, `/guides/pixelate`, `/guides/connect` · API `/docs/api-reference` e `/docs/mcp`.
- **Plataformas:** [PixelLab](https://www.pixellab.ai/) · [Retro Diffusion](https://www.retrodiffusion.ai/) ([pixel-art-fixer](https://github.com/Retro-Diffusion/pixel-art-fixer)) · [Ludo.ai](https://ludo.ai/) · [Scenario](https://www.scenario.com/) · [God Mode AI](https://www.godmodeai.co/).
- **Artigos científicos:** [Sprite Sheet Diffusion (`arXiv:2412.03685`)](https://arxiv.org/abs/2412.03685) · [ToonCrafter (`arXiv:2405.17933`)](https://arxiv.org/abs/2405.17933) · [Framer (`arXiv:2410.18978`)](https://arxiv.org/abs/2410.18978) · [AniDoc (`arXiv:2412.14173`)](https://arxiv.org/abs/2412.14173) · [LVCD (`arXiv:2409.12960`)](https://arxiv.org/abs/2409.12960) · [FramePack (`arXiv:2504.12626`)](https://arxiv.org/abs/2504.12626) · [JiT (`arXiv:2511.13720`)](https://arxiv.org/abs/2511.13720) · [U-JiT (`arXiv:2611.04764`)](https://arxiv.org/abs/2611.04764) · [PixelFlow (`arXiv:2504.07963`)](https://arxiv.org/abs/2504.07963) · [PixelDiT (`arXiv:2511.20645`)](https://arxiv.org/abs/2511.20645) · [SD-πXL (`arXiv:2410.06236`)](https://arxiv.org/abs/2410.06236).
- **Open-source:** [Wan2.1-FLF2V-14B](https://huggingface.co/Wan-AI/Wan2.1-FLF2V-14B-720P) · [PixelOE](https://github.com/KohakuBlueleaf/PixelOE) · [Proper Pixel Art](https://github.com/KennethJAllen/proper-pixel-art) · [Piskel](https://www.piskelapp.com/) · [aseprite-mcp](https://github.com/diivi/aseprite-mcp).
