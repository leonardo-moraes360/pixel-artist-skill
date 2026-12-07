# Complemento dos datasets: `v7s`, `v7_pares`, `v8_ia` (OKLab) e `v7_critico` (2026-12-05)

Execução sequencial das 5 ações levantadas na auditoria dos datasets ([v5](../../datasets/v5/DATASHEET.md), [v6](../../datasets/v6/DATASHEET.md), [v6s](../../datasets/v6s/DATASHEET.md), [v7](../../datasets/v7/DATASHEET.md) e [raw_ia](../../docs/handoffs/2026-12-05-gerador-detalhados-e-ia-sintetica.md)).

## 1. Síntese 3D Fase 2 (`v7s`: 8 direções, normal map OpenGL, paleta adaptativa e pares modulares)

- **Bug corrigido no Blender 5 EXR:** o Blender 5 grava a passagem Normal em canais separados (`Normal.X`, `Normal.Y`, `Normal.Z`). [pixelizar.py](../../treino/pixely/sintese3d/pixelizar.py) só procurava a chave `'Normal'` empacotada e gerava 0 normal maps em renders reais (embora o teste `.npz` passasse). Corrigido em `ler()`, coberto por teste novo em [test_sintese3d_fase2.py](../../treino/tests/test_sintese3d_fase2.py) e validado ponta a ponta com `pixely checar --normal-map` (`valido: true`, 0 alfa faltando/sobrando, `b_medio: 213.25`).
- **Paleta adaptativa e metadados:** piloto em GPU confirmou que modelos texturizados (`oga_*`) passam com 100% de aceite até 96 cores (`limpo_medio=0,640` em 64 cores), enquanto modelos low-poly (`kaykit`, `kenney`, `quaternius`) começam a sofrer `rgb_float` acima de 44 cores. [lote.py](../../treino/pixely/sintese3d/lote.py) e [montar.py](../../treino/pixely/sintese3d/montar.py) passaram a aceitar `cores_sorteio` por entrada do catálogo, `--versao`, `--fonte` e `--variante` (gravada em `extra` para pareamento modular `(base, overlay)`).
- **Catálogos gerados:**
  - [catalogo_v7s.json](../../treino/pixely/sintese3d/catalogo_v7s.json): 761 entradas (190 grupos), ordenadas por prioridade, somando variantes modulares `base`/`equipado` nos 5 personagens KayKit (junto a `qt_universal` e `oga_modular`) e faixas de paleta `36–84` (`oga_*`), `28–56` (`khronos`/`qt_universal`) e `24–44` (low-poly).
  - [catalogo_v7s_foco.json](../../treino/pixely/sintese3d/catalogo_v7s_foco.json): 247 entradas de alto valor (`kaykit_modular` 40, `oga_detalhado` 95, `qt_universal_modular` 24, `khronos` 3, `animais` 85) × 3 alturas (`62`, `96`, `128`) = 741 trabalhos com `--direcoes 5 --espelhar-diagonais --normal-map --gpu --paralelo 1` (respeitando a VRAM livre da RTX 5090).
- **Resultado final ([datasets/v7s/DATASHEET.md](../../datasets/v7s/DATASHEET.md)):** 741/741 trabalhos concluídos em 60,1 min (0 erros/OOMs) → **36.872 sprites** em 66 grupos (65 com `h ≥ 96`), **100% com normal map OpenGL (`_n.png`)**, 8 direções equilibradas, `n_cores` p10/p50/p90 = **25/38/67** (**38/56/75** nos OGA detalhados; contra 21/24/30 no `v6s`), 9 grupos com variantes modulares (`variante=` em `extra`) e **0 violações de licença**.
  - `v7s_pares_64_d8.npz`: 271 pers.-anim., 11.794 quadros (5.991 diagonais).
  - `v7s_pares_96_d8.npz`: 557 pers.-anim., 24.445 quadros (12.298 diagonais).
  - `v7s_pares_128_d8.npz`: **734** pers.-anim., **36.523** quadros (**18.316 diagonais**, 5.102 colunas 2+ dirs).

## 2. Empacotamento `v7_pares` (64 / 96 / 128 px, 4 e 8 direções)

Gerados em `treino/runs_gerador/dados/` a partir de [datasets/v7](../../datasets/v7/DATASHEET.md) via [pares_v5.py](../../treino/pixely/gerador/pares_v5.py):

| arquivo | lado | dirs | personagens-animações | quadros | diagonais | colunas 2+ dirs |
|---|---:|---:|---:|---:|---:|---:|
| `v7_pares.npz` | 64 | 4 | 814 | 7.671 | 0 | 2.097 |
| `v7_compose_pares.npz` | 64 | 4 | 1.720 | 37.476 | 0 | 10.812 |
| `v7_pares_96_d8.npz` | 96 | 8 | 932 | 8.638 | 523 | 2.327 |
| `v7_pares_128_d8.npz` | 128 | 8 | 986 | 9.105 | 584 | 2.460 |
| `v7_compose_pares_{96,128}_d8.npz` | 96/128 | 8 | 1.720 | 37.476 | 0 | 10.812 |

## 3. Fontes reais do Bloco A e espelhamento de ausentes no treino

- Adicionada a flag `--espelhar-ausentes` (estritamente no split `treino`, preservando `validacao` e `teste` intactos) em [pares_v5.py](../../treino/pixely/gerador/pares_v5.py), recuperando ~70 conjuntos laterais únicos e ~70 diagonais únicos (sobretudo Wesnoth realista e BrowserQuest):
  - `v7_pares_96_d8_esp.npz`: **999** personagens-animações, 9.382 quadros (**1.010 diagonais**, 677 espelhados no treino).
  - `v7_pares_128_d8_esp.npz`: **1.058** personagens-animações, 9.935 quadros (**1.138 diagonais**, 758 espelhados no treino; Wesnoth em 167 conjuntos).
- Confirmado que todos os modelos 3D aceitos localmente (`oga/manifesto.json`, incluindo `oga_golem`) já estão no catálogo; pedidos manuais em [PEDIDOS_PERMISSAO.md](../../datasets/v6/PEDIDOS_PERMISSAO.md) seguem pendentes de decisão/envio do dono.

## 4. Pipeline sintético de IA (`v8_ia`): câmera 30°, OKLab e filtro de azimute

- [gerar_multivista.py](../../experiments/ia_sintetico/gerar_multivista.py): adicionada `--elevacao` (padrão `30.0°`, substituindo `0°` fixo) e registro de `elevacao_deg` no JSON.
- [pares_ia.py](../../experiments/ia_sintetico/pares_ia.py): substituído `MEDIANCUT` RGB por k-médias em **OKLab** (`--quant oklab`), adicionado suporte a `--lado 96/128` (formato esparso) e filtro geométrico/cromático contra rotação de azimute de 90° e pares L/R inconsistentes.
- Pacotes gerados (64 cores em OKLab, só treino):
  - `v8_ia_mv_96_oklab.npz` e `v8_ia_mv_128_oklab.npz` (`mv1` + `mv2`, 768 px): **2.687 personagens** (10.727 vistas); descartados 40 por `azimute_rot90`, 257 por `lr_inconsistente`, 16 por `< 2` vistas.
  - `v8_ia_mv_64_oklab.npz` (`mv3_512`): **3.487 personagens** (13.859 vistas); descartados 148 por `azimute_rot90` e 475 por `lr_inconsistente`.

## 5. Base unificada `datasets/v7_critico` e 4 níveis de `modo` no crítico (`v0.6`)

- [train.py](../../treino/pixely/critico/train.py): `MODOS` passa a ser detectado dinamicamente (`chibi`, `estilizado`, `realista`, `hiper_realista`) e `cond_de()` mapeia `'estilizado': 2` nativamente sem depender do sorteio artificial sobre `realista`.
- [build_critico_v06.py](../../treino/pixely/dataset/build_critico_v06.py): unifica `datasets/v7` + `datasets/v5` via hardlinks, deduplica por MD5 da imagem, realinha splits por `grupo` (0 vazamento) e normaliza `modo` na escala de 4 níveis:
  - **307.819 itens** em **27.879 grupos** (treino `267.140` / val `18.804` / teste `21.875`).
  - Modos: `realista` 133.973 · `estilizado` **128.305** · `chibi` 39.799 · `hiper_realista` 5.742.
  - Categorias preservadas: `cenario` **4.068** (3.890 cenas opacas; vs. 678 no `v4`), `efeito` 2.457, `ui` 3.854, `tile` 64.848, `prop` 66.966, `animal` 9.079, `opaco` **74.859**.
  - Validação: `treino/scripts/checar_licencas.py datasets/v7_critico` → **307.819 itens conferidos, 0 fora da regra**.
- Testes novos em [test_dataset_complemento.py](../../treino/tests/test_dataset_complemento.py) e [test_sintese3d_fase2.py](../../treino/tests/test_sintese3d_fase2.py): 6/6 passando.
