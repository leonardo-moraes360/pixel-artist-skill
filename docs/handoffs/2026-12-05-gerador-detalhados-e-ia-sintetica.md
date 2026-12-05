# Handoff: gerador nos detalhados e sintético de IA (2026-12-05)

Período coberto: 2026-12-02 a 2026-12-05. O objetivo era subir o acerto do gerador nos personagens **detalhados**,
preso em ~0,40 (trocar direção) e ~0,51 (próximo quadro) na validação real do v6/v7.

## Onde estamos

- **Gerador em uso:** g06b, aceito pelo dono em 2026-12-03 como sucessor do g04. Os pesos estão em
  `pesos-historicos/pixely-gerador-g06b.tar`. Ainda **não foi exportado** para ONNX nem para o binário: precisa da
  entrada de paleta da origem, a mesma pendência do g04.
- **Baseline sem IA publicado:** dataset v7 (Release `dataset-v7`, sha256 no `datasets/MANIFESTO.json`) e PR #63, já
  mergeado. O v7 é o v6 mais o Hero of Allacrost, o Valyria Tear e os add-ons do Wesnoth com upload anterior a 2023.
  Bloco A: de 681 para 707.
- **Diretriz nova (dono, 2026-12-03):** do v8 em diante, pixel art e pseudo pixel art sintéticas de IA são aceitas,
  marcadas e só no treino. Proposta: [docs/propostas/2026-12-03-sintetico-ia.md](../propostas/2026-12-03-sintetico-ia.md).
- **Decisão pendente do dono:** aumentar o quadro do gerador para 96×96 e treinar com os personagens de IA de 768 px,
  ou parar o sintético e manter o g06b. Ver "Próximo passo".

## O que foi tentado e o resultado

Acerto exato por pixel na união das silhuetas, na validação real. Tabelas completas em
[docs/resultados/gerador.md](../resultados/gerador.md) (g06 a g06h; o g07 ainda não está lá).

| rodada | o que mudou | detalhados (direção / próximo quadro) | veredito |
|---|---|---|---|
| g04 | baseline anterior | 0,397 / 0,498 | — |
| g06b | pré-treino em render 3D (v6s) + ajuste fino real | 0,407 / 0,512 | adotado |
| g06c | ajuste fino com 90% detalhados | 0,413 / 0,524 | empate |
| g06d | + matiz e translação (`--aum`) | 0,377 / 0,518 | pior |
| g06e | + classe "copiar a origem" (`--copia`) | 0,412 / **0,537** | único ganho, só no próximo quadro |
| g06f | copiar com deslocamento 5×5 (`--desloc 2`) | 0,413 / 0,522 | empate |
| g06g | 4 direções na entrada (`--vistas`) | 0,395 / 0,493 | pior |
| g06h | argmax straight-through (`--st`) | 0,409 / 0,521 | empate |
| g07a | 40% de IA (v8_ia_mv) na mistura | 0,407 / 0,528 | empate |
| g07b | pré-treino só IA + ajuste fino real | 0,414 / 0,529 | empate |

Conclusões:
- Truques de treino e de arquitetura não mudam o patamar dos detalhados (diferenças de 0,01 a 0,02).
- 64 passos de Euler não melhoram nada. Com tolerância de 1 px, a distância para os compostos continua: não é efeito
  da métrica.
- No próximo quadro dos detalhados, **copiar a origem** ainda ganha de todos os modelos com tolerância de 1 px (0,795).
- O sintético de IA a 512 px também não ajudou. Suspeitas: o estilo sai simples demais (~40 cores, pouco padrão
  miúdo) e o quadro de 64×64 descarta justamente os personagens mais detalhados.

## Dados

- **Coleta de fontes abertas:** duas rodadas com 7 agentes (GitHub, distros, catálogos, sites de assets, datasets de
  artigos). As fontes com acesso automático estão esgotadas, e só ~30 personagens foram achados. Relatórios na Library
  do projeto (`resumo_coleta.md`, `resumo_coleta_rodada2.md`). Nota de literatura:
  [docs/notas/2026-12-03-literatura-detalhe-pixel-art.md](../notas/2026-12-03-literatura-detalhe-pixel-art.md).
- **Sintético de IA, pipeline escolhido:** MV-Adapter T2MV-SDXL (Apache-2.0) com o LoRA pixel-art-xl. Ele gera 4 vistas
  em azimute conhecido (0° frente, 90° esquerda, 180° costas, 270° direita), e a direção vem da câmera, sem
  classificador. Os lados foram conferidos no olho. Antes dele falharam:
  - SDXL turnaround: ordem das vistas aleatória;
  - FLUX.1-schnell: sem grade de pixel;
  - híbrido FLUX → SDXL: rótulo de direção não fecha, só 63% mesmo com 113 rótulos manuais.
- **Volumes locais** (em `treino/raw_ia/`, fora do git):
  - `mv2/` e `mv1/`: 2.968 personagens a 768 px, altura ~85 células. Não cabem no quadro 64×64; ficam guardados para
    um gerador maior.
  - `mv3_512/`: 5.000 personagens a 512 px, 4.042 com as 4 vistas.
  - `runs_gerador/dados/v8_ia_mv_pares.npz`: 4.333 personagens e 17.180 vistas, com paleta comum ≤ 48 cores, só treino.
- **Runpod (incidente):** dois pods geraram ~3.500 personagens, mas o auto-stop dentro do pod falhou. Eles rodaram até
  zerar o saldo (US$ 24,17 gastos) e foram apagados com os dados. Saldo em −US$ 0,09. Lição registrada na memória do
  projeto: volume de rede ou busca imediata dos arquivos, e encerrar pela MCP.

## Código

- Já no main (PR #63):
  - `treino/pixely/dataset/build_v7.py`;
  - as flags `--aum`, `--copia`, `--desloc`, `--vistas` e `--st` do `treinar.py` e do `modelo_paleta.py`.
- **Sem commit:**
  - `experiments/ia_sintetico/`: `gerar_multivista.py`, `processar_mv.py`, `pares_ia.py`, `classificador_direcao.py`,
    `ajustar_classificador.py`, `gerar_turnaround.py`, `repixelar.py` e `processar.py`;
  - em `treino/pixely/gerador/treinar.py`, a correção que permite conjunto sem animação (sem pares de próximo quadro).
- Código de terceiros: `treino/terceiros/MV-Adapter` (clone @ 4277e001, fora do git; o dono liberou o uso).
- Dependências novas no `treino/.venv`: diffusers, transformers, accelerate, peft, jaxtyping, omegaconf, einops,
  trimesh, opencv-python-headless, imageio e typeguard.
- Modelos baixados no cache do HF: SDXL base, sdxl-vae-fp16-fix, pixel-art-xl, mv-adapter e FLUX.1-schnell (32 GB,
  hoje sem uso).

## Próximo passo (decisão do dono)

1. **Recomendado: gerador com quadro 96×96.** Treinar com os 2.968 personagens de 768 px, que estão na faixa da meta
   do projeto (48 a 128 células). O treino fica ~2,3× mais pesado (tokens 48² contra 32²) e precisa de pares reais
   recolocados em 96, de nova avaliação e de exportação com quadro novo.
2. Alternativa barata: encerrar o sintético e manter o g06b. Nesse caso, exportar o g06b (entrada de paleta no ONNX
   e no Go).
3. Em qualquer caso: commitar `experiments/ia_sintetico/` e a correção do `treinar.py`, registrar g07a e g07b no
   `gerador.md` e rodar `graphify update .`.
