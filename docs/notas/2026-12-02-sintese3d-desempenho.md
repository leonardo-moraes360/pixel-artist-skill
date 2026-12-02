# Síntese 3D: tempo por trabalho (2026-12-02)

Otimização do pipeline de [`treino/pixely/sintese3d/`](../../treino/pixely/sintese3d/) que gera o v6s
([proposta](../propostas/2026-12-01-sintese-3d-96-128.md), [datasheet](../../datasets/v6s/DATASHEET.md)). Um trabalho
é 1 personagem × 1 animação × 1 altura: 4 direções × 8 quadros = 32 sprites. As opções do CLI, o `catalogo_v6s.json`
e o formato de saída (`feito.json`, `metadata.csv`, `images/`, `--juntar`) não mudaram.

## Resultado

Máquina inteira livre (32 threads, RTX 5090), banco de 96 trabalhos: 32 entradas do catálogo de 13 modelos sorteados
(Quaternius, OGA `.blend`, Kenney Protagonists), alturas 48/56/62, `--gpu --clarear 1.8 --saturar 1.3
--cores-sorteio 20 36`, cache do pixely desligado.

| lote | configuração | parede (96 trab.) | trabalhos/hora |
|---|---|---|---|
| original | `--paralelo 4 --threads 4` (a do lote em curso) | 442 s | ~780 |
| novo | `--paralelo 4 --cpu 12 --threads-critico 2` (padrão) | 60 s (55 s até o último `feito.json`) | ~5.800–6.300 |
| novo | `--paralelo 6 --cpu 16` | 61 s | igual |
| novo | `--paralelo 8 --cpu 20` | 62 s | igual |

Com 4, 6 ou 8 sessões a vazão é a mesma e o render por trabalho cresce na mesma proporção (2,4 s, 3,6 s, 4,8 s): o
gargalo passou a ser a GPU, e a CPU sobra.

Por etapa, um trabalho (Knight do KayKit a 56 células):

| etapa | original, máquina carregada | original, máquina livre | novo, CLI isolado (livre) | novo, dentro do lote (média de 96) |
|---|---|---|---|---|
| render | 6,3 s | 2,8 s | 2,7 s | 2,4 s (4 sessões dividindo a GPU) |
| pixelizar | 2,8 s | 1,4 s | 0,8 s | 0,3 s |
| montar (crítico) | 16,2 s | 5,1 s | 0,8 s | 0,9 s |
| total | 25,3 s | 9,2 s | 4,3 s | 3,6 s, com as etapas em paralelo |

`corrigir_cor.py` na amostra de 39 partes (cache desligado): 50,5 s → 7,7 s, saída idêntica (`diff -r`).

## O que mudou

- **Crítico persistente** ([`critico.py`](../../treino/pixely/sintese3d/critico.py)): `pixely revisar` recarregava os
  modelos ONNX a cada sprite. Um `pixely mcp` aberto (ferramenta `revisar_sprite`, o mesmo relatório JSON) revisa os 32
  sprites em 1,4 s contra 15,8 s, com relatórios idênticos. Sem mudança no binário Go.
- **Sessão do Blender por modelo** (`render.py --servir`): importar glTF/FBX e consertar materiais custa 0,25 a 1,3 s;
  a cena preparada vai para um `.blend` em `/dev/shm` e é recarregada a cada animação (30 a 70 ms), o que também impede
  pose ou trilha NLA de uma animação vazar para a seguinte. As 3 alturas de uma animação reusam ação, caixa, luzes e o
  BVH do Cycles. O catálogo tem 246 grupos (modelo + opções) para 2.223 trabalhos: ~9 trabalhos por sessão.
- **Algoritmos**: `caixa()` e `deslocamentos()` leem os vértices com `foreach_get` e repetem o arredondamento do
  mathutils (produto em float32, soma em double, soma sequencial em float32), 3 a 5× mais rápidos e com resultado
  idêntico bit a bit. No `pixelizar.py`, a rampa por célula (`colorsys`) virou `rampas()` vetorizada, com os mesmos
  tipos intermediários; o k-médias usa a mesma ordem de soma, agrupa por `argsort` estável e para quando a atribuição
  não muda. PNG e `pixelizar.json` idênticos ao código antigo para os mesmos EXR.
- **Disco**: EXR em `/dev/shm`, sem compressão (`--exr-codec NONE`; o CLI continua com ZIP).
- **Concorrência**: o `lote.py` virou pipeline. `--paralelo` sessões renderizam grupos inteiros enquanto `--cpu`
  processos (spawn) fazem pixelizar + montar em processo, cada um com seu crítico; `--fila` limita os trabalhos
  renderizados à espera. Falta de memória passageira na GPU tenta o trabalho de novo.

## Equivalência

Duas amostras, comparadas sprite a sprite pelo id com [`cmp_lote.py`](../../experiments/sintese3d_desempenho/) (catálogos, `medir.sh` e instruções na mesma pasta):

- **Amostra de 12 personagens** (39 trabalhos: KayKit Knight, Kenney Mini alien e knight, Protagonists com
  `--anim-arquivo`/`--pele`, OGA Animated Human e Brigand `.blend` com `--sem-material`, OGA Modular com `--mostrar`,
  Quaternius Base e Universal com `--extra-modelo`, Fox, Beaver e Cow com `--encaixe lado --sem-ilhas 4`).
- **Banco** acima (96 trabalhos, outros 13 modelos).

| | alfa diferente | aceite | luminância interna | luminância da borda | saturação | cores |
|---|---|---|---|---|---|---|
| amostra, orig × orig (controle) | 0 de 1.099 | 88,46% × 88,46% | 118,38 × 118,30 | 42,54 × 42,57 | 0,469 × 0,470 | 25,55 × 25,53 |
| amostra, orig × novo | 0 de 1.102 | 88,46% × 88,78% | 118,38 × 118,46 | 42,54 × 42,61 | 0,469 × 0,468 | 25,55 × 25,47 |
| banco, orig × novo (3 rodadas) | 0 de 2.442 / 2.436 / 2.442 | 80,92% × 80,79 / 80,57 / 80,92% | 104,86 × 104,72 / 104,92 / 104,84 | 36,79 × 36,74 / 36,80 / 36,74 | 0,369 × 0,369 / 0,369 / 0,370 | 27,08 × 27,03 / 27,06 / 27,08 |

- A silhueta sai idêntica em todos os sprites. No render, o alfa bruto dos EXR também é idêntico (diferença máxima 0).
- A cor muda em ~40% dos pixels entre duas rodadas quaisquer, inclusive do código original contra ele mesmo: as
  passagens do Cycles na GPU variam 1e-5 entre execuções e isso desloca o k-médias. Com os mesmos EXR, pixelizar e
  crítico dão saída idêntica, então a diferença de cor vem só do render.
- Aceite e métricas ficam dentro da variação entre rodadas (as três rodadas novas do banco variam ±6 sprites em 3.072).

## Para usar

Mesmo comando do lote em curso; os padrões novos (`--cpu 12 --threads-critico 2 --fila 24`) servem para esta máquina.
O lote é retomável: dá para parar o antigo e relançar com os scripts novos.

```bash
sintese3d_local/.venv/bin/python treino/pixely/sintese3d/lote.py treino/pixely/sintese3d/catalogo_v6s.json sintese3d_local/lote \
  --alturas 48 56 62 --paralelo 4 --threads 4 --gpu --clarear 1.8 --saturar 1.3 --cores-sorteio 20 36
```

Próximo ganho só reduzindo o trabalho da GPU (super 6 × 16 amostras por quadro), o que muda a saída e fica fora deste
escopo.
