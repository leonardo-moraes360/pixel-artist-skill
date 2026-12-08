# Binário `pixely`: arquitetura e especificação do port

O binário `pixely` (Go) é o MCP do pixel-artist. Ele embute os modelos ONNX do pixely e roda no ONNX Runtime (cgo).
Substitui a inferência em Python, que era `revisor.py`, `predict.py`, `gerador/inferencia.py` e
`integracao/servico.py`. Treino e export para ONNX continuam em Python.

## Pacotes
| pacote | responsabilidade |
|---|---|
| `cmd/pixely` | CLI. Só liga os pacotes. Subcomandos: `mcp`, `revisar`, `checar`, `normalizar`, `gerar`, `licencas`, `versao` (versão via `-ldflags -X main.versao`) |
| `internal/mcp` | JSON-RPC 2.0 por stdio, no protocolo `2025-06-18`, ecoando a versão do cliente. Métodos: `initialize`, `ping`, `tools/list`, `tools/call`, `resources/list`, `resources/read`, `prompts/list`, `prompts/get`. Notificações não têm resposta. Erros: -32700, -32600, -32601, -32602, -32603. Ferramentas: `revisar_sprite`, `checar_sprite`, `normalizar_sprite`, `gerar_direcao`, `proximo_quadro`, `licencas`. Recurso: `skill://pixel-artist/SKILL.md`. Prompt: `pixel-artist` |
| `internal/engine` | inferência e checks determinísticos, em subpacotes |
| `internal/engine/ort` | inicializa o ONNX Runtime. A biblioteca nativa embutida (zstd) é carregada por `memfd_create` no Linux; nos outros sistemas, vai para o cache do usuário com o sha256 conferido. Cria sessões a partir de bytes |
| `internal/engine/imagem` | PNG e JPEG para NRGBA (equivalente a `convert('RGBA')` do PIL), `native_scale`, `to_array`, `place_native`, `fit_canvas`, `hue_rotate` (HLS, half-even), Lab D65, `binary_erosion` (cruz, borda 0), EDT exato com índices, `unique` RGB lexicográfico, parser universal de paleta (`.gpl`, `.hex`, `.txt`, `.json`, `.png`, inline) e quantização CIELAB |
| `internal/engine/revisor` | port 1:1 do revisor em 3 camadas (spec abaixo) |
| `internal/engine/checar` | checks determinísticos da §8 sem Python: alfa binário (`--permitir-alfa-sombra`), buracos internos + fechamento morfológico de raio 2, cantos em L, isolados, `sem_borda_cortada`, aderência à paleta mestre, painel cor \| silhueta \| cinza, checks de cena (port de `tools/planos.py`), spritesheet/quadros e auditoria modular (`--camadas`, `--normal-map` OpenGL, `--mascara`, `--tipo peca`, `--rampas-isoladas` + `--mascara-rampa`) |
| `internal/engine/normalizar` | port de `tools/normalizar.py` em Go (detecção de período/fase ou tamanho alvo `WxH`, chroma-key, mediana do miolo, alfa binário, quantização CIELAB, composição de camadas `--compor`, limpeza opcional de furos/órfãos e contorno seletivo) |
| `internal/engine/gerador` | `preparar`, Euler (8 passos por padrão), saída por índice da paleta da origem (`g04+`), Classifier-Free Guidance em lote `B=2` (`g08c`, `--cfg`), `--espelhar` (lateral oposta) e ordenação automática pelo crítico quando `--sementes > 1` |
| `internal/models` | `go:embed` dos `.onnx` (zstd), `meta.json`, `LICENCAS.md`, `ATRIBUICOES.md` (`v7_critico`, `v6` e `v6s`), `MODEL_CARD.md` e `SKILL.md`. `make modelos` baixa o pacote da Release `pixely-v0.9` (sha256 fixado em `internal/models/MANIFESTO`). Sem os dados, o binário ainda compila (`Disponivel() == false`) e os testes que dependem deles são pulados |
| `internal/cache` | LRU em memória + disco (`os.UserCacheDir()/pixely`). Chave: sha256 dos pixels RGBA + forma + operação + parâmetros + hash dos modelos |

## Modelos (pacote `exportar.py`)
| modelo | entradas | saídas |
|---|---|---|
| `critico.onnx` (fp16 por dentro, E/S fp32) | `x` f32 [B,4,64,64], `c` i64 [B] | `logits` f32 [B,12], `mapa` f32 [B,12,64,64] |
| `categoria.onnx` (fp16) | `x` f32 [B,4,64,64] | `logits` [B,10], `modo` [B,3] |
| `gerador.onnx` (int8 dinâmico, `g08c`) | `xt`, `src` f32 [B,4,64,64], `t` f32 [B], `ds`, `dt`, `ta` i64 [B], `pal` f32 [B,K,3], `pm` f32 [B,K], `dc` f32 [B] (CFG) | `x0` f32 [B,4,64,64], `logits` f32 [B,1+K,64,64] |

O `meta.json` traz:
- `critico`: `defeitos` (13, com `limpo` primeiro), `condicoes` (desconhecido, chibi, estilizado, realista,
  hiper_realista), `critic_canvas` 64 e `mapa`.
- `categoria`: `categorias` (10), `modos` e `cat_canvas`.
- `gerador`: `paleta`, `cfg`, `cfg_padrao` (1,4 no `g08c`) e `entradas`.
- `versao`: hash de cada `.onnx`.

## Revisor (spec do port; fonte: `revisor.py` do PR #46)
- **Limiares:**

  | constante | valor |
  |---|---|
  | `LIMIAR_HIPOTESE` | 0,35 |
  | `LIMIAR_REGIAO` | 0,5 |
  | `CONFIRMA` | 0,15 |
  | `INVALIDA` | 0,05 |
  | `MAX_MUDANCA` | 0,35 |
  | `MAX_VOLTAS` | 4 |
  | `MAX_RETORNOS` | 2 |

  O `REGRA` (12 textos) é copiado ao pé da letra.
- **`preparar`:** zera os pixels com alfa 0 (o alfa parcial fica, porque o modelo detecta `alfa_parcial`). Depois
  recorta pela caixa do alfa e só então aplica `native_scale` e `a[::k, ::k]`. Imagem toda transparente é erro.
- **Janelas:**
  - Se a imagem cabe em 64×64, é uma janela só, centralizada.
  - Senão, janelas de 64 com passo de 32. Os offsets são `range(0, H-64+1, 32)` mais `H-64`, sem repetição e
    ordenados. Janelas sem nenhum pixel opaco ficam de fora.
  - O mapa é recortado de volta para a área de cada janela e tirado em média onde há sobreposição.
- **Avaliar:**
  - `p = sigmoid(logits)` em float32, com média entre janelas arredondada para 4 casas.
  - `limpo = média_B(prod_K(1 − p))`.
  - `c` = índice do realismo, ou 0.
- **Categoria:** `fit_canvas` seguido de softmax e argmax. A saída é o nome da categoria e o `modo` (como no
  Python) e, desde a v0.2.1, `confianca` com as 3 classes mais prováveis de cada cabeça. Sprite maior que 64 é
  amostrado de k em k pixels (`k = ceil(lado/64)`), sem filtro: a categoria de sprites grandes é menos confiável.
- **Camada 1:** cada defeito com `p ≥ 0,35` vira hipótese. A região é `mapa ≥ 0,5`; se ficar vazia, vale todo o
  opaco, com `do_mapa = false`.
- **Camada 2:**
  - Testa só as hipóteses aberta, instável ou inconclusiva. Defeito sem correção vira `apenas_modelo`.
  - A partir da 2ª volta, a região é todo o opaco.
  - `mud = changed_frac`:
    - `mud == 0` → `invalidada`.
    - `mud > 0,35` → `apenas_modelo`.
    - Senão, `queda = p − p_corrigida`:
      - `queda ≥ 0,15` e `p_corrigida < 0,7·p` → `confirmada`.
      - `queda < 0,05` → `invalidada`.
      - Entre os dois → `inconclusiva`, ou `apenas_modelo` quando chega a 4 voltas.
  - As strings de evidência seguem o formato Python: `:.0%`, `:.1%`, `:.2f`.
- **Camada 3:**
  - Só para hipóteses `confirmada` e `apenas_modelo`: com a imagem espelhada e com `hue_rotate(0,06)`, se o mínimo
    das duas probabilidades for `< 0,21`, a hipótese vira `instavel` e volta à camada 2.
  - No chibi, `contorno_preto` vira `invalidada`.
  - Se `flat` e `rgb_float` sobrevivem juntos, uma nota de conflito vai para `rgb_float`.
- **Laço:**
  - Até 4 voltas. As correções confirmadas são aplicadas em sequência e a camada 1 roda de novo ("surgiu depois das
    correções").
  - Há convergência quando os estados não mudam e nenhuma hipótese está aberta ou inconclusiva. Só então roda a
    camada 3, com até 2 retornos. Se o laço sai por `MAX_VOLTAS`, a camada 3 não roda.
  - A categoria vem da imagem preparada, não da corrigida.
  - Ordem final: confirmada, apenas_modelo, instavel, inconclusiva, invalidada; depois `-prob`.
- **Correções** (só na região):
  - `chuvisco`: pixel opaco, sem vizinho igual e dentro da erosão do opaco recebe a moda dos vizinhos. Em empate, vale
    a primeira cor na ordem dy, dx de −1 a 1.
  - `alfa_parcial`: na região, alfa `≥ 128` vira 255 e o resto vira 0. Depois, todo pixel com alfa 0 é zerado.
  - `contorno_preto`: alvos são a borda (opaco − erosão) com L* < 25. A fonte é o opaco fora da borda com L* ≥ 25. Cada
    alvo recebe a cor do pixel de menor L* do material do vizinho mais próximo (EDT com índices). Materiais vêm de
    `materials()`.
  - `preto_puro`: alvos são pixels com R+G+B < 30. A fonte é o resto.
  - `reamostrado`, `grade` e `rgb_float`: paleta com as até 32 cores mais frequentes cuja contagem é
    `≥ max(2; 0,004·n)`. A região é encaixada nessa paleta. Com menos de 2 cores, nada muda.
- **`materials`:**
  - k-means em (a*, b*) das cores únicas, com `k = max(1, min(4, n_cores//2))` e 12 iterações.
  - A inicialização é `default_rng(0).choice(n, k, replace=False)`. Para paridade exata, portar o PCG64 e o
    `Generator.choice`, conferidos contra `internal/testdata/goldens/rng_choice.json`.
  - Pixels escuros (L* < 22) recebem −2.
- **JSON:** `realismo`, `categoria`, `modo`, `escala_desfeita`, `tamanho` [W,H], `limpo_antes`, `limpo_depois`,
  `voltas`, `retornos` e `defeitos[]`. Cada item de `defeitos` tem `defeito`, `estado`, `prob` (3 casas),
  `prob_apos_correcao`, `regiao` (`caixa_xyxy` | null, `pixels`, `do_mapa`), `evidencia[]` e `regra`. As coordenadas
  são da imagem preparada.
- **Campos só do Go (v0.2.1):** `probabilidades` (P de cada defeito, 3 casas, da primeira avaliação),
  `abaixo_do_limiar[]` (até 3 defeitos com 0 < P < 0,35, em ordem de P, com `mapa_max`, `criterio` e `regiao`: a
  caixa do `mapa ≥ 0,5` ou, se vazia, do pico do mapa, `≥ 0,8 × máximo` nos pixels opacos) e `confianca`
  (`categoria[]` e `modo[]` com `nome` e `p`). Não mudam a revisão; os testes de paridade comparam só as chaves do
  Python. O cache do revisor leva a versão do esquema (`rel-v0.2.1`) na chave.
- **Painel:** original | mapa (cor do argmax onde o máximo é ≥ 0,5) | corrigida, sobre xadrez 200/235 em células de
  2 px, com separadores brancos de 2 px e zoom ×4.

## Gerador
- `preparar`: binariza o alfa em 128, desfaz a escala **antes** do recorte, falha se passar de 64 e põe os pés na base
  (`y0 = 62 − H`, x centralizado).
- `para_array`: RGB pré-multiplicado em [−1, 1] e alfa como `2a − 1`.
- Euler: `ts = linspace(1, 0, passos+1)`, com `x ← x + (tn − t)·(x − x0)/t` a cada passo. O último passo usa `x0`.
- Paleta (`g04+`, `meta.json` com `gerador.paleta`): códigos RGB únicos dos pixels opacos da origem
  (`r<<16 | g<<8 | b`), em ordem crescente, no máximo 256; `pal` = RGB em [−1, 1] e `pm` = 1. No último passo, argmax
  dos `logits` por pixel (classe 0 = transparente, k ≥ 1 = cor k−1): a saída só usa cores da origem, sem encaixe.
  Com `gerador.cfg` (`g08c`), cada passo roda em lote `B=2` (`dc=0` condicionado e `dc=1` sem condição) combinando os
  logits pela escala `--cfg` (`cfg_padrao=1.4`, `1` desliga). Referência Python: `treino/pixely/gerador/onnx_ref.py`.
- `para_rgba` (g02, sem `gerador.paleta`): alfa é o canal > 0, e o RGB é encaixado na paleta única do sprite de
  origem (distância quadrática).
- Depois, recorte pela caixa do alfa (`Gerar`, usado na paridade). Desde a v0.2.1 o `engine` usa `GerarCanvas` e
  `Restaurar`: a saída volta no tamanho, na escala e na posição da entrada (o pixel em `(yb, xb)` do canvas volta para
  a origem do recorte), e o que cair fora do quadro da entrada é descartado e contado em `fora_do_quadro`. Com
  `recortar`, o engine grava a saída recortada, como antes. Com `--espelhar` (`esquerda`/`direita`), grava também a
  lateral oposta espelhada; com `--sementes > 1`, ordena as variantes pelo crítico (`rank`, `limpo`,
  `defeitos_confirmados` e `isolados`).
- `de == para` na tarefa `direcao` é recusado: o treino sorteia pares com `d != e`.
- Direções: costas, esquerda, frente, direita. Tarefas: direcao, proximo_quadro.

## Paridade (testes Go contra `internal/testdata/goldens/`)
| alvo | critério |
|---|---|
| imagem | vetores intermediários iguais (preparada, `hue_006`, materiais) |
| crítico | logits e mapa com diferença < 1e-3 |
| revisor | (defeito, estado) iguais em ≥ 95% dos casos (45 sprites × 3 realismos), com relatório das diferenças |
| gerador | com o ruído injetado, ≥ 99% dos pixels iguais ao PNG esperado na mesma classe de CPU dos goldens (`PIXELY_PARIDADE_ESTRITA=1`); o int8 dinâmico do ONNX Runtime escolhe o kernel pela CPU (AVX-512 VNNI, AVX2), e os 8 passos ampliam a diferença, então em outra CPU o teste exige só paleta, tamanho ±4 px e média ≥ 60% |

Os goldens do crítico e do revisor vieram de `pixely/scripts/gerar_goldens.py` (commit `b19f2ef4`), rodado uma vez antes de a inferência Python sair do repositório; regenerá-los exige esse commit. Os PNGs esperados do gerador (`g08c`) saem de `python -m pixely.gerador.onnx_ref --pacote <pacote> --goldens ../internal/testdata/goldens/gerador`, com os mesmos `*_src.png` e `*_ruido.npy`.
