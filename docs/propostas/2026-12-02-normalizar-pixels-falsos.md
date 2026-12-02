# Proposta (aprovada e aplicada): normalizar imagens com pixels falsos antes de medir

**Status:** aprovada pelo dono em 2026-12-02 e aplicada (plugin 0.15.0).
**Origem:** estudo de guias sobre pixel art com IA de difusão:
[imagetools](https://imagetools.com.br/en/blog/pixel-art-with-ai-prompts) e
[anijam](https://www.anijam.ai/blog/how-to-make-pixel-art-with-ai/),
[civitai](https://civitai.com/articles/8444/the-ultimate-guide-parameters-and-prompts-for-pixel-art-in-ai),
[aipixelart](https://aipixelart.net/blog/advanced-ai-pixel-art-techniques) e
[oreate](https://discover.oreateai.com/discover/how-to-generate-authentic-pixel-art-using-ai-without-losing-the-retro-aesthetic).
Civitai e aipixelart tratam só de prompt (estilo, "16x16", paletas nomeadas) e não trazem pós-processamento.

## Problema
Os guias concordam num ponto. A geração por difusão sai em 1024 px ou mais, com "pixels" de tamanho variável,
desalinhados e com bordas borradas. Para virar pixel art, a imagem precisa ser reduzida à grade real, quantizada e
ampliada de volta só com nearest em fator inteiro. O imagetools chama a grade irregular de "the most common mistake";
o anijam manda alinhar a imagem à grade "before doing any manual touch-ups".

A skill já cobre o resto: paleta mestre quantizada e ≤ 64 cores (§2), alfa binário, sem AA acidental (§6), a classe
`reamostrado` do crítico (§8), detalhe compatível com a resolução (§1) e preview e engine com nearest (§7, §8). Não
havia, porém, um meio de **medir** uma referência com pixels falsos:
- a §1 só dizia que referência com grade irregular ou JPEG "é alvo de estilo, não de técnica";
- `imagem.NativeScale` do binário (`internal/engine/imagem/imagem.go`) detecta só ampliação nearest **exata** por
  fator inteiro, então uma imagem de difusão com células de ~7,9 px cai em k = 1;
- o `extract.py` mede o borrão como se fosse pixel, e a ficha de referência sai errada.

O oreate sugere reduzir com nearest para 64, 128 ou 256 px e depois indexar a paleta. Com fator não inteiro ou grade
desalinhada, porém, o nearest amostra um pixel por célula, às vezes na borda borrada, e duplica ou pula células
(mixels). A ferramenta abaixo mede o período e a fase antes de reduzir. A limpeza de órfãos e doubles que o oreate
cita já está na §6.

## Mudança
1. **`tools/normalizar.py`** (numpy e Pillow, sem scipy):
   - período e fase da grade em cada eixo, pela componente de Fourier da energia de borda entre colunas e linhas;
     entre os picos, escolhe o período **mais grosso** cujo erro de reconstrução fica perto do mínimo, para não cair
     num divisor do período real;
   - cada célula vira a mediana do miolo (descarta 25% de cada lado, onde ficam o borrão e o halo do JPEG);
   - alfa binário; cor para a paleta dada (`--paleta`, mais próxima em L\*a\*b\*) ou, sem paleta, agrupamento por
     ΔE < `--limiar` (padrão 6) com a cor mais frequente do grupo como centro;
   - imprime `confianca_grade`: abaixo de ~0,18 não há grade, e a imagem é ilustração com filtro.
2. **SKILL.md §4:** parágrafo "Pixels falsos: normalize antes de medir". A §1 (hiper) passa a apontar para ele, e a
   §10 lista a ferramenta.
3. `tools/README.md` com o uso; plugin 0.15.0.

## Evidência (validação sintética, 2026-12-02)
Quatro sprites nativos do repositório (`internal/testdata/goldens/revisor/000.png`,
`internal/testdata/goldens/gerador/1_0_esperado.png` e `0_1_esperado.png`, `experiments/replicacao/ruivo/saidas/ruivo_v6.png`),
ampliados por 3, 4,37, 7,9, 12,6 e 15,3 com deslocamento aleatório e quatro degradações, num total de 80 casos.
Acerto = fração de pixels com a cor exata do original, com `--paleta` = paleta do original.

| degradação | escala | período certo (±0,4%) | acerto mín. / médio | confiança mín. |
|---|---|---|---|---|
| alfa, nítido | todas | 20/20 | 1,000 / 1,000 | 0,91 |
| alfa, blur gaussiano | todas | 20/20 | 1,000 / 1,000 | 0,62 |
| opaco, blur + JPEG 80 | ≥ 7,9 | 12/12 | 0,980 / 0,997 | 0,45 |
| opaco, blur + JPEG 80 | 3 a 4,37 | 8/8 | 0,852 / 0,900 | 0,38 |
| opaco, blur + JPEG 60 | ≥ 7,9 | 12/12 | 0,957 / 0,986 | 0,28 |
| opaco, blur + JPEG 60 | 3 a 4,37 | 8/8 | 0,800 / 0,852 | 0,23 |

- Imagens sem grade (elipses borradas com ruído e JPEG 85, 1024 px, 4 casos): confiança 0,09–0,095, com o aviso
  "sem grade clara". O pico fica no bloco 8×8 do JPEG, o que confirma que o limiar não pode ser muito mais baixo.
- Sem `--paleta`, o agrupamento manteve 38 de 40 e 27 de 33 cores. Tons a menos de 6 ΔE se fundem, então passe a
  paleta mestre quando ela existir ou baixe `--limiar`.
- Tempo: até ~3 s numa imagem de 1100 × 2000 px.

**Limites:** o JPEG em célula pequena (3–4 px, menor que o bloco 8×8) perde de 10% a 20% dos pixels, e a saída precisa
de limpeza à mão. As degradações são sintéticas. Falta medir em gerações reais de Midjourney e SD, com grade que
varia ao longo da imagem; a ferramenta assume grade uniforme por eixo.

## Como medir no uso
Na próxima referência ou rascunho de IA que entrar num experimento, rode a ficha (`extract.py`) e o revisor antes e
depois de normalizar. A regra fica se a ficha da versão normalizada bater com a leitura no zoom (paleta, rampas,
contorno) e o revisor deixar de acusar só `reamostrado`.
