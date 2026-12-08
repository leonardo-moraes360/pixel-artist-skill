# Fila de treino prioritária: Crítico v0.6 (`v7_critico`) e Gerador v2 (128×128, 8 direções + *keyframes*) (2026-12-07)

Execução da fila preparada em [2026-12-05-complemento-datasets-v7-v7s-ia.md](2026-12-05-complemento-datasets-v7-v7s-ia.md)
e da Fase 3 de [2026-12-06-animacao-ciclos-completos-e-keyframes.md](../propostas/2026-12-06-animacao-ciclos-completos-e-keyframes.md).

## 1. Crítico v0.6 em `datasets/v7_critico` (concluído)

- **Correções no pipeline de treino/teste:**
  - [train.py](../../treino/pixely/critico/train.py): `TrainStream` passa explicitamente `MODOS` aos workers e `meta_of`
    grava `versao = "v0.6"` quando `mapa=True` e `estilizado` está presente nos modos.
  - [eval_test.py](../../treino/pixely/critico/eval_test.py): passou a restaurar `T.set_modos(mk['modos'])` e `mapa` do
    checkpoint antes de avaliar o split `teste`.
- **Treino local (`treino/runs/v06`):** `PIXELY_WORKERS=28`, 90 épocas × 65.536 amostras, concluído em **33,6 min** na
  RTX 5090 local (GPU a ~309 W / 62 °C).
- **Resultados no teste (`v7_critico`, 21.875 sprites, 0 itens `Other`):**
  - Crítico: **F1 macro `0,689`** (`v0.5: 0,680`), **acerto exato `0,607`** (`0,602`), **F1 `limpo` `0,725`** (`0,719`),
    **mIoU mapa (val) `0,388`** (`0,376`).
  - Destaques por classe: `preto_puro` `0,676` (+0,109), `doubles` `0,592` (+0,048), `chuvisco` `0,722` (+0,033),
    `rgb_float` `0,532` (+0,031), `degraus` `0,685` (+0,024), `grade` `0,874` (+0,012).
  - Categoria: **acc `0,787` / F1 macro `0,559`** (`v0.5: 0,739 / 0,540`), com `cenario` `0,408` (+0,087) e `ui` `0,776`
    (+0,195).
  - Modo (4 níveis nativos): **F1 macro `0,670`** (`chibi 0,628`, `estilizado 0,601`, `realista 0,797`,
    `hiper_realista 0,654`).
- Registrado no [MODEL_CARD.md](../../treino/MODEL_CARD.md).

## 2. Binário Go liberado para `Lado` dinâmico (64/96/128), 8 direções e *keyframes*

- [models.go](../../internal/models/models.go): `Meta.Gerador` lê `lado`, `n_dirs`, `escala` e `keyframes` do
  `meta.json` (retrocompatível com pacotes v0.8).
- [gerador.go](../../internal/engine/gerador/gerador.go): adicionados `Direcoes8`, `DirecaoOposta`, `Opcoes`,
  `NovoComOpcoes`, `PrepararLado`/`PrepararPosicaoLado`, `RuidoLado`, `PaletaUniao` e `InterpolarKeyframesCanvasCFG`.
- [engine.go](../../internal/engine/engine.go), [mcp.go](../../internal/mcp/mcp.go) e [main.go](../../cmd/pixely/main.go):
  usam `Lado` e 4/8 direções do modelo carregado, liberam `--espelhar` para diagonais simétricas e implementam
  `InterpolarKeyframes` (exposto no MCP quando `meta.json` tiver `keyframes: true` e via CLI `--tarefa interpolar_keyframes --fim <png>`).
- **Paridade Go × Python verificada (`1,0000`):** teste `TestGeradorV2Paridade128D8KeyframesLocal` em
  [gerador_test.go](../../internal/engine/gerador/gerador_test.go) contra [onnx_ref.py](../../treino/pixely/gerador/onnx_ref.py)
  em ONNX 128×128 / 8 direções / *keyframes* + CFG=1,4 (`direcao_128_d8_cfg = 1,0000`, `keyframes_128_d8_cfg = 1,0000`),
  além de `1,0000` mantido nos 6 goldens do v0.8.

## 3. Gerador v2 (128×128 híbrido `escala=2`, 8 direções + *keyframes* + CFG)

- **Implementação em Python:**
  - [modelo.py](../../treino/pixely/gerador/modelo.py) e [modelo_paleta.py](../../treino/pixely/gerador/modelo_paleta.py):
    tarefa 2 (`interpolar_keyframes`), canal `src2` (4 canais do keyframe final), condicionamento `kf_mlp(emb_tempo(pos_kf))`
    inicializado em zero e máscara de foreground incluindo `src2`, com suporte total a CFG e união de paleta `src + src2`.
  - [treinar.py](../../treino/pixely/gerador/treinar.py): `tuplas_kf`, amostragem em `FluxoGPU2` com reversão temporal
    (50%), `--keyframes`, `--p-kf 0.25`, `--p-prox 0.25` e avaliação dedicada em `conjunto_fixo2`/`avaliar`.
  - [exportar.py](../../treino/pixely/exportar.py) e [onnx_ref.py](../../treino/pixely/gerador/onnx_ref.py): export
    `PassoPaletaKF` / `PassoPaletaKFCFG` (mantendo `kf_mlp` em fp32 na quantização int8) e `meta.json` com `lado`,
    `n_dirs`, `escala` e `keyframes`.
  - Cobertura de testes em [test_gerador_v2.py](../../treino/tests/test_gerador_v2.py) (`96×96` e `128×128`, 8 dirs,
    *keyframes* e export ONNX).
- **Fila encadeada concluída (`treino/runs_gerador/g10/encadear.sh`, `--carga 0.65`, ~7 h total):**
  1. **`g10a` (pré-treino, 30.000 passos, 3h30):** `v7s_pares_128_d8` (0,65, por grupo) + `v8_ia_mv_128_oklab` (0,35, por grupo),
     com `--aum-cor` (`perda_v = 0,0464`, `perda_ce = 0,1320`).
  2. **`g10b` (ajuste fino real, 30.000 passos a partir de `g10a/ema.pt`, `lr=1.5e-4`, sem `--aum-cor`, 3h29):**
     `v7_compose_pares_128_d8` (0,25) + `v7_pares_128_d8_esp` (0,60) + âncora leve `v7s_pares_128_d8` (0,10) +
     `v8_ia_mv_128_oklab` (0,05) (`perda_v = 0,0362`, `perda_ce = 0,0653`).
- **Resultados na validação real (128×128, 8 passos, CFG=1,4) × baseline anterior `g09a` (128×128 sem `v7s`/`v8_ia`/keyframes):**
  - `v7_compose_pares_128_d8`: direção IoU `0,907` / acc `0,428` (`g09a: 0,417`), próx. quadro IoU `0,962` / acc `0,556`,
    **`interpolar_keyframes` IoU `0,916` / acc `0,455`** (vs cópia `0,795` / `0,343`, **+11,2 pp**).
  - `v7_pares_128_d8_esp`: direção IoU `0,830` / acc `0,215` (`g09a: 0,208`), próx. quadro IoU `0,863` / acc **`0,355`**
    (`g09a: 0,299`, **+5,6 pp**), `interpolar_keyframes` IoU `0,768` / acc `0,160`.
  - `v7_pares_128_d8_esp_a48`: direção IoU `0,812` / acc `0,189` (`g09a: 0,175`), próx. quadro IoU `0,879` / acc **`0,359`**
    (`g09a: 0,295`, **+6,4 pp**), `interpolar_keyframes` IoU `0,798` / acc `0,154`.
  - `v7_pares_128_d8_esp_a65` (> 64 px): direção IoU **`0,713`** (`g09a: 0,646`, **+6,7 pp**), próx. quadro IoU **`0,723`**
    (`g09a: 0,687`, **+3,6 pp**), `interpolar_keyframes` IoU `0,707`.
  - `v7_pares_128_d8_esp_diag` (diagonais): direção IoU **`0,708`** (`g09a: 0,622`, **+8,6 pp**), próx. quadro IoU **`0,665`**
    (`g09a: 0,615`, **+5,0 pp**), `interpolar_keyframes` IoU `0,670`.
  - **Observação:** no `128×128` com `--escala 2` (`stride=2` + upsample `nearest`), a silhueta e as poses nos painéis saem
    coerentes (incluindo monstros > 64 px e diagonais), mas o gargalo de 2× reduz o acerto exato pixel a pixel nos
    sprites pequenos/médios frente ao `g08c` (`64×64` `escala=1`). Fica em aberto avaliar export/benchmark de `g10b`
    ou um teste `96×96` com `--escala 1` (DiT puro sem downsample 2×) antes de promover a Release oficial.
