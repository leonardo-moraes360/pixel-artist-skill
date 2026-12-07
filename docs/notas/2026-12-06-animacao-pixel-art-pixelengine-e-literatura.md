# Pesquisa: animação completa de pixel art — Pixel Engine e 14 fontes adicionais (2026-12-06)

Levantamento feito a partir de [pixelengine.ai/#how-to](https://pixelengine.ai/#how-to) e expandido com 14 fontes
complementares (plataformas de produção, artigos científicos e projetos open-source) para definir o novo objetivo do
projeto: evoluir o `pixel-artist` e o `pixely` de troca de direção / próximo quadro 1-a-1 em 64×64 para **animação
completa de sprites em pixel art nativo** (ciclos de 4–16 quadros, *keyframes*, enquadramento pré-animação e auditoria
temporal).

Complementa a nota anterior de detalhe fino em geração de sprites
([2026-12-03-literatura-detalhe-pixel-art.md](2026-12-03-literatura-detalhe-pixel-art.md)) e dialoga diretamente com os
resultados do gerador ([gerador.md](../resultados/gerador.md)), o handoff mais recente
([2026-12-05-gerador-detalhados-e-ia-sintetica.md](../handoffs/2026-12-05-gerador-detalhados-e-ia-sintetica.md)) e o
complemento de datasets `v7s`/`v8_ia` ([2026-12-05-complemento-datasets-v7-v7s-ia.md](2026-12-05-complemento-datasets-v7-v7s-ia.md)).
A proposta de integração como objetivo do projeto está em
[2026-12-06-animacao-ciclos-completos-e-keyframes.md](../propostas/2026-12-06-animacao-ciclos-completos-e-keyframes.md).

---

## 1. Análise detalhada da fonte-alvo: Pixel Engine (`pixelengine.ai/#how-to`)

A seção `#how-to` da página inicial (*"How It Works"*) apresenta o vídeo-guia do criador Todd,
[Why AI is so bad at pixel art animation (and how to fix it)](https://www.youtube.com/watch?v=fsH4T9JjUpo), resumindo
por que geradores genéricos falham em animação de pixel art (falta de grade uniforme, *mixels*, anti-aliasing/gradiente
acidental e incoerência temporal quadro a quadro) e como a plataforma resolve o fluxo completo nos seus quatro guias
oficiais e na API/MCP:

### 1.1 Fluxo de trabalho e guias oficiais

- **Results Guide (`pixelengine.ai/guides/animate` — *Pixel Engine 1.1*):**
  - **Roteiro temporalmente denso e objetivo:** descrever física do movimento, não humor ou aparência. Estrutura
    explícita: *estado inicial → ação com transições (`begins by…`, `then…`, `as they…`) → conclusão/retorno ao repouso
    ou loop*. Prompts curtos (`< 15` palavras) são reescritos automaticamente para 25–50 palavras via `/enhance-prompt`
    (o modelo foi treinado com legendas de 30–50 palavras).
  - **Pose inicial condiciona o ciclo:** uma pose já em ação gera ciclos dinâmicos (corrida/galope/caminhada) muito
    melhores do que partir de uma pose estática ereta.
  - **Orçamento de quadros por ação:** ataque `8–12`, *idle* `4–8`, corrida `4–8`, caminhada `6–8`, morte `6–8`.
    Comparação empírica de golpe de espada mostrou 4 e 16 quadros como piores e 10 como ótimo.
  - **Teto de cores por quadro:** padrão **24 cores** (`2–256`). Baixo demais funde sombreamento; alto demais provoca
    **cintilação (*flicker*)** na quantização quadro a quadro.
  - **Iteração esperada:** rerodar 3–4 vezes ajustando contagem de quadros e prompt faz parte do fluxo normal.
- **Reframe Guide (`pixelengine.ai/guides/reframe`):**
  - Ferramenta gratuita no navegador para expandir o canvas ao redor de um sprite recortado justo antes de animar
    (escala `1.0x–3.0x`, recomendada `1.3x–1.8x`; âncora na base para pulos ou no lado oposto ao ataque; fundo
    transparente, sólido ou `edge-extend`). Sem espaço livre, a animação sai comprimida ou estática — o mesmo problema
    de `borda_cortada` identificado no nosso levantamento modular
    ([2026-12-05-sprites-modulares-pixely.md](../propostas/2026-12-05-sprites-modulares-pixely.md)).
- **Pixelate Guide (`pixelengine.ai/guides/pixelate`):**
  - Separa modo **pixel art nativo** (`<= 256×256` em v1.1; até `320×320` em v1.5) do modo **detalhado**
    (`256–2048 px`). A aba *Pixelate* detecta grade, remove anti-aliasing, reduz à resolução nativa e quantiza a paleta
    (padrão 24–32 cores) preservando transparência.
- **Editor integrado e MCP (`pixelengine.ai/guides/connect`, `/docs/mcp`, `/docs/api-reference`):**
  - **Editor Piskel embutido** no app para limpeza manual imediata de pixels soltos e ajuste de quadros/FPS sem ciclo
    de exportar/importar.
  - **Servidor MCP remoto** (Streamable HTTP + OAuth 2.1, com preview visual via MCP Apps UI) expondo 7 ferramentas:
    `generate_sprite`, `animate_sprite`, `pixelate_image`, `remove_background`, `check_balance`, `list_recent_jobs`,
    `get_job`.
  - **API REST com 4 capacidades centrais:**
    1. `POST /animate`: `pixel-engine-v1.5` (até `320×320`, `3–16` quadros inclusive ímpares, **CFG destilado em 1.0**,
       saída em WebP/GIF/spritesheet horizontal com opção `remove_background` embutida) e `v1.1` (`<= 256×256`, `2–16`
       quadros pares). Também há `POST /animate-batch` (2–10 jobs sequenciais no mesmo container GPU quente).
    2. `POST /keyframes`: interpolação condicionada em múltiplos quadros-chave (`total_frames` 3–20), cada um com
       `index`, `strength` (`0.0–1.0`) e `placement` (`offset_x/y`, `flip_h/v`).
    3. `POST /generate-image`: modelo próprio `pe_image_v1` (16–128 px nativos) ou modelos de referência externa
       (`nb_flash_2_1`, `oai_gpt25_high`) com até 14–16 imagens de referência e `pixel_config` (`colors` ou `palette`
       hex experimental).
    4. `POST /pixelate`, `POST /remove-background` e `POST /enhance-prompt`.
  - **Modelo de negócio:** nuvem paga por créditos (`$0` 100 créditos/mês; Plus `$12`/2.000; Pro `$20`/4.000; Ultra
    `$60`/12.000; animação custa 20–26 créditos e leva ~90 s). Não oferece rotação multi-direção dedicada nem validação
    de camadas modulares ou normal maps.

---

## 2. Mais 14 fontes levantadas

### 2.1 Plataformas e ferramentas de produção (5 fontes)

| # | Fonte | O que resolve e técnica principal | Lição direta para o `pixel-artist` / `pixely` |
|---|---|---|---|
| 1 | **[PixelLab](https://www.pixellab.ai/)** (API v2 + servidor MCP) | Geração alinhada à grade, **animação guiada por esqueleto** (`/v2/animate-with-skeleton`) e por texto, rotações 4/8-direções (`/v2/rotate`), opção de **cabeça fixa** (*fixed-head*), paleta forçada, tilesets Wang e MCP oficial (`api.pixellab.ai/mcp`). | Condicionar animação em **esqueleto/pose** e permitir travar a cabeça/identidade reduz drasticamente a ambiguidade de movimento — encaixa com a base de ossos (`bones`) da skill e com a `sintese3d`. |
| 2 | **[Retro Diffusion](https://www.retrodiffusion.ai/)** (Astropulse) + **[pixel-art-fixer](https://github.com/Retro-Diffusion/pixel-art-fixer)** | Modelos 1:1 nativos (12 px a 512 px), plugin Aseprite + plataforma/API/MCP, *K-centroid downscaling*, contorno inteligente 1 px, tiling contínuo, spritesheets importáveis direto na timeline do Aseprite e ferramenta open-source de recuperação de grade. | Combinar geração/normalização 1:1 com importação direta em timeline do Aseprite (deixando os 10% finais de polimento para o artista) e avaliar *K-centroid* no `normalizar_sprite`. |
| 3 | **[Ludo.ai — Sprite Generator](https://ludo.ai/)** | Pipelines *Forge Pixel* (Micro, 8/16/32-bit), text/image-to-animation, **interpolação de keyframes** (até 3 poses-chave: início, meio, fim), **transferência de movimento a partir de vídeo** (*motion transfer*), CLI e MCP. | *Motion transfer* (extrair pose/esqueleto de um clipe curto ou de um render 3D da `sintese3d`) e interpolação de 2–3 keyframes cobrem ações complexas sem exigir prompts longos. |
| 4 | **[Scenario — Pixel Lock & Sprite Sheets](https://www.scenario.com/)** | **Pixel Lock** para travar grade e paleta entre estados, conversão de conceito estático em sequências multi-quadro e rotações isométricas 8-dir em folhas uniformemente espaçadas sem deriva de estilo. | Reforça a necessidade de travar grade, escala e paleta **na folha inteira** (não quadro a quadro) para eliminar deriva entre estados. |
| 5 | **[God Mode AI](https://www.godmodeai.co/)** | Converte sprite estático em loops retro para câmeras *side-scrolling*, *top-down* e isométrica, incluindo VFX de partículas e exportação estruturada para Godot, Unity, Phaser e **Spine**. | Explicitar o tipo de câmera/projeção e oferecer exportação de metadados de animação (JSON com pivô, FPS e flags de loop) facilita o uso imediato em engines como Godot. |

### 2.2 Artigos científicos — animação de sprites, keyframes e consistência temporal (6 fontes)

| # | Fonte | Ideia central e arquitetura | Aplicação no `pixely` |
|---|---|---|---|
| 6 | **[Sprite Sheet Diffusion: Generate Game Character for Animation](https://arxiv.org/abs/2412.03685)** (Hsieh et al., dez/2024; rev. mar/2025) | Adapta arquitetura estilo *Animate Anyone* para folhas de sprites 2D: **ReferenceNet** (trava aparência/identidade do personagem), **Pose Guider** leve (sequência de poses) e módulo de atenção temporal, treinados em pares `(referência, sequência de poses, sequência de ação)`. | Separa claramente *identidade* (sprite de referência + paleta) de *movimento* (sequência de poses/esqueletos), permitindo um gerador muito mais compacto e controlável do que texto livre. |
| 7 | **[ToonCrafter: Generative Cartoon Interpolation](https://arxiv.org/abs/2405.17933)** (Xing et al., SIGGRAPH Asia 2024) | Interpolação generativa entre quadro inicial e final usando priors de vídeo adaptados a arte 2D, tratando movimentos não-lineares, desoclusões e aceitando esboços intermediários opcionais. | Modelo de referência para a ferramenta proposta `interpolar_keyframes`: gerar os quadros intermediários entre duas poses desenhadas pela skill (ou entre `quadro_0` e ele mesmo em loops). |
| 8 | **[Framer: Interactive Frame Interpolation](https://arxiv.org/abs/2410.18978)** (Wang et al., ICLR 2025) | Interpolação controlada por **trajetórias de pontos-chave** (*keypoints* arrastáveis) ou modo automático (*autopilot*) sobre difusão I2V. | Mostra uma alternativa leve ao esqueleto completo: guiar a interpolação com poucos pontos-chave (mão/arma, pé, cabeça) para desambiguar arcos de golpe e pulo. |
| 9 | **[AniDoc: Animation Creation Made Easier](https://arxiv.org/abs/2412.14173)** (Meng et al., CVPR 2025) | Pipeline unificado de animação 2D (referência do personagem + keyframes/esboços + *in-betweening* + colorização) usando correspondência explícita de pontos (*CoTracker*) para manter identidade sob mudanças fortes de pose e escala. | Correspondência explícita entre referência e quadros-alvo evita perda de traços pequenos (olhos, brasões, fivelas), um dos gargalos dos personagens detalhados no `pixely`. |
| 10 | **[LVCD: Reference-based Lineart Video Colorization with Diffusion Models](https://arxiv.org/abs/2409.12960)** (ACM TOG / SIGGRAPH Asia 2024) | *Reference Attention* + mistura sobreposta sequencial para colorizar sequências com grandes movimentos mantendo estabilidade cromática temporal sem *flicker*. | Inspira tanto atenção temporal cruzada ao quadro-âncora quanto a **auditoria de *flicker* de paleta** em `checar_sprite --sheet`. |
| 11 | **[FramePack: Frame Context Packing and Drift Prevention in Next-Frame-Prediction Video Diffusion Models](https://arxiv.org/abs/2504.12626)** (Zhang & Agrawala, abr/2025) | Empacotamento de contexto em custo $O(1)$ independente do comprimento do vídeo + **amostragem bidirecional invertida com endpoints âncora** para eliminar acúmulo de erro (*exposure bias* / *drift*) em predição quadro a quadro, rodando até em ~6 GB de VRAM. | Ataca diretamente o maior limite do nosso `proximo_quadro` atual: encadear predições degrada o sprite (encolhimento G3 e ruído). Ancorar o quadro final (ou o próprio `quadro_0` em ciclos fechados) elimina o *drift*. |

### 2.3 Arquiteturas em espaço de pixel sem VAE e ecossistema open-source (3 fontes agregadas)

| # | Fonte | Ideia central e recursos | Aplicação no `pixely` |
|---|---|---|---|
| 12 | **[Pixel-space video generation with U-JiT](https://arxiv.org/abs/2611.04764)** (Vallaeys, Verbeek & Cord, 2026) + **[JiT: Back to Basics](https://arxiv.org/abs/2511.13720)** (Li & He, MIT, 2025) | Estende a predição direta de dados limpos (**x-prediction**, já adotada no `pixely`) para **vídeo diretamente em espaço de pixel, sem VAE 3D**, combinando hierarquia estilo U-Net com Transformer (**U-JiT**). | Caminho arquitetural mais alinhado ao `pixely` para passar de 1 quadro em 64×64 para sequências de 4–16 quadros em 96×96 / 128×128 sem perder a nitidez 1:1 nem introduzir VAE. |
| 13 | **[PixelFlow](https://arxiv.org/abs/2504.07963)** (Chen et al., 2025) + **[PixelDiT](https://arxiv.org/abs/2511.20645)** (NVIDIA, 2025) | **PixelFlow**: flow matching em cascata multiescala direto no espaço de pixel (estrutura em baixa resolução no ruído alto, refinamento na resolução final). **PixelDiT**: DiT de dois níveis (nível *patch* para semântica global + nível *pixel* para textura fina via AdaLN). | Resolve o salto quadrático de custo de tokens quando o gerador do `pixely` sobe de 64×64 para 96×96, 128×128 ou 256×256 mantendo inferência viável em CPU/ONNX. |
| 14 | **Ecossistema open-source de apoio:** **[Wan2.1-FLF2V-14B](https://huggingface.co/Wan-AI/Wan2.1-FLF2V-14B-720P)** (interpolação aberta primeiro-último quadro), **[PixelOE](https://github.com/KohakuBlueleaf/PixelOE)** (expansão de contorno sensível a contraste antes do *downscale*), **[Proper Pixel Art](https://github.com/KennethJAllen/proper-pixel-art)** (recuperação de grade por bordas), **[Piskel](https://www.piskelapp.com/)** e **[aseprite-mcp](https://github.com/diivi/aseprite-mcp)** | *Wan2.1-FLF2V* oferece *teacher* aberto para gerar dados sintéticos de interpolação (na linha de `v8_ia`); *PixelOE* e *Proper Pixel Art* melhoram a pixelização preservando contornos finos; *Piskel* e *aseprite-mcp* fecham o loop de polimento final. | Útil em duas frentes: (a) melhorar `normalizar_sprite` para contornos finos em artes externas; (b) gerar pares sintéticos de animação e integrar o retoque final via MCP do Aseprite. |

---

## 3. Quadro comparativo: Pixel Engine × Ecossistema × `pixel-artist` / `pixely`

| Dimensão | Pixel Engine (`pixelengine.ai`) | PixelLab / Retro Diffusion / Ludo | `pixel-artist` + `pixely` (hoje) | Meta proposta para o projeto |
|---|---|---|---|---|
| **Execução e custo** | Nuvem, pago por créditos (~90 s/animação) | Nuvem/assinatura (exceto extensão legada) | **100% local, offline, CPU (~0,15 s), MIT/aberto** | Manter **local, aberto e offline** como diferencial central |
| **Escopo de animação** | Ciclos 3–16 quadros por texto + `/keyframes` (3–20) | Esqueleto, texto, keyframes (3), *motion transfer* | Apenas 1 passo (`proximo_quadro`) sem ação nem keyframes | **Ciclos 4–16 quadros + `interpolar_keyframes` + guia de ação/pose** |
| **Resolução nativa** | Até `256×256` (`v1.1`) / `320×320` (`v1.5`) | 12–512 px (varia por modo) | Limitado a `64×64` no gerador | **96×96 → 128×128** (e arquitetura escalável até `256×256`) |
| **Controle de espaço (*reframe*)** | Nativo no app e na API (`scale`, `anchor`, `fill`) | Parcial / manual | Manual (detecta `borda_cortada` só depois) | **Determinístico em `normalizar_sprite --enquadrar` (Fase 1)** |
| **Consistência de paleta e *flicker*** | Quantização por quadro (padrão 24; *flicker* se subir) | Paleta forçada / *Pixel Lock* | Saída já na paleta da origem (vantagem estrutural) | **Paleta conjunta da folha + auditoria de *flicker*/pivô/loop em `checar_sprite --sheet`** |
| **Multi-direção, módulos e normal map** | Sem rotação dedicada, sem módulos, sem normal map | PixelLab faz 4/8-dir; sem normal map/módulos | **4/8-dir em `v7s`, camadas modulares, normal maps OpenGL, crítico 3 camadas** | Preservar e estender para animação de sprites modulares (`--base_camada`) |
| **Edição fina integrada** | Piskel embutido + MCP | Plugin Aseprite / MCP | Skill desenha + `pixely` MCP revisa/checa | Fluxo completo com **roteiro temporal + Aseprite/Piskel/MCP** |

---

## 4. Síntese dos aprendizados acionáveis

1. **Vitórias rápidas sem treino neural (binário Go + skill):** *reframe* determinístico pré-animação, orçamento de
   quadros e roteiro temporalmente denso na skill, paleta unificada por folha e **auditoria temporal** em
   `checar_sprite --sheet` (flicker de paleta, salto de pivô/centro de massa, estabilidade de área contra o bug G3 e
   fechamento de loop).
2. **Arquitetura do gerador v2:** manter nossa maior vantagem (espaço de pixel sem VAE + `x-prediction` + saída na
   paleta da origem), mas evoluir de 1-quadro autorregressivo para **sequência conjunta / interpolação ancorada entre
   keyframes** (FramePack / ToonCrafter) com arquitetura hierárquica em espaço de pixel (**U-JiT** / **PixelDiT** /
   **PixelFlow**), condicionamento por **ação + esqueleto** (Sprite Sheet Diffusion / PixelLab) aproveitando os ossos da
   `sintese3d` (`v7s` em 96/128 px) e destilação de poucos passos/CFG=1.0 (como no Pixel Engine `v1.5`) para continuar
   rápido em CPU.
3. **Posicionamento do projeto:** não competir em "gerador pago genérico na nuvem", e sim ser a **pilha aberta, local e
   auditável** de criação + animação + verificação de pixel art para agentes (skill + `pixely` MCP + editor local).
