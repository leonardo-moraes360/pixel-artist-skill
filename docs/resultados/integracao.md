# Integração: serviço persistente, cache e passos do gerador (2026-12-01)

> **Registro histórico.** Os scripts citados aqui (inferência, serviço e medições em Python) foram substituídos pelo binário `pixely` (`cmd/`, `internal/`) e saíram do repositório; o código está no histórico do git (commit `14be4ac8`). Treino e export continuam em `treino/` (`python -m pixely.gerador.treinar`, `python -m pixely.exportar`).

Hoje a skill chama `revisor.py` e `amostrar.py` como processos novos a cada vez. Esta pasta mede o que se ganha
mantendo os modelos carregados num processo que fica aberto, com cache de resultados, e usando menos passos no
gerador. Os modelos são os formatos escolhidos em `quantizacao/README.md`: crítico fp16 e gerador int8 parcial, no
ONNX Runtime.

## Arquivos
| arquivo | o que faz |
|---|---|
| `servico.py` | processo persistente: uma requisição JSON por linha no stdin, uma resposta por linha no stdout (`revisar`, `gerar`, `estado`). Cache LRU em memória e, opcionalmente, em disco (`--cache-dir`) |
| `medir.py` | CLI a frio × serviço (falta, acerto, sprite regravado, disco após reinício), equivalência com a CLI, passos do gerador |
| `resultados.json`, `passos_extra.json`, `painel_passos.png` | números e painel desta medição |

Chave do cache: SHA-256 dos **pixels RGBA** + operação + parâmetros + hash do arquivo do modelo. O mesmo sprite salvo
de outro jeito também acerta, e um modelo novo gera chaves novas, então não há o que invalidar à mão.

## Resultados (CPU, 4 threads; 30 sprites de `geracoes/` no revisor, 5 no gerador)

| caminho | revisor | gerador (32 passos) |
|---|---|---|
| CLI a frio (como hoje) | **1,33 s** | **4,92 s** |
| serviço, sem cache | 26 ms (51× mais rápido) | 0,91 s (5,4×) |
| serviço, cache em memória | 0,12 ms | 0,13 ms |
| serviço, cache em disco (após reiniciar) | 0,14 ms | — |

- Na CLI, quase todo o tempo é inicialização: o `import torch` sozinho leva 0,9 s, e o revisor trabalha só ~26 ms.
- O serviço leva **1,1 s para ficar pronto**, uma vez só, e ocupa **751 MB** de memória. Quase toda essa memória é o
  PyTorch, que o revisor ainda usa para a rede de categoria e para os tensores. Portar esse resto para numpy + ONNX
  derruba a memória e o tempo de início.
- O cache acertou 30 de 30 na segunda passada, 10 de 10 com o sprite regravado em outro PNG e 30 de 30 em disco depois
  de reiniciar.
- **Equivalência:** o revisor do serviço (fp16 no ONNX) deu o mesmo (defeito, estado) que a CLI (PyTorch fp32) em 10
  de 10 sprites.

### Passos de amostragem do gerador (int8, 32 pares do teste de cada conjunto)
| passos | LPC: acerto de cor | v5: acerto de cor | v5: cores médias por sprite (alvo 33) | tempo relativo |
|---|---|---|---|---|
| 32 | 0,869 | 0,309 | 28,0 | 1× |
| **8** | **0,881** | **0,311** | 27,8 | **¼** |
| 4 | 0,882 | 0,304 | 26,8 | ⅛ |
| 2 | 0,877 | 0,275 | 25,7 | — |
| 1 | 0,839 | 0,215 | 23,0 | — |

- **8 passos não perdem nada** e ficam 4× mais rápidos. No LPC, ficam até um pouco melhores: com menos passos de
  Euler, a saída fica mais perto da previsão média, que a métrica exata por pixel favorece.
- Abaixo de 4 passos, a saída do v5 perde cor e detalhe (`painel_passos.png`; colunas: origem, 32, 8, 2, 1 e alvo).
  Com 1 passo aparecem artefatos.
- Gerador no serviço com 8 passos (padrão do `servico.py`): ~0,23 s por sprite, contra 4,9 s hoje.

## Sem PyTorch (pacote ONNX)
`exportar.py` gera `runs_gerador/pacote/` com crítico fp16 (10 MB), categoria fp16 (10 MB), gerador int8 parcial
(11 MB) e `meta.json` (metadados e hash de cada modelo). O revisor foi separado em núcleo numpy (`pixely/imagem.py`,
`_Base` em `revisor.py`) e dois backends: `Pixely` (PyTorch, como antes) e `PixelyOnnx`. `gerador/inferencia.py` é o
gerador em numpy + ONNX. `servico.py` agora roda só com o pacote, sem PyTorch.

| | com PyTorch | sem PyTorch |
|---|---|---|
| CLI `revisor.py` por chamada | 0,92 s / 709 MB | **0,24 s / 195 MB** (`--onnx runs_gerador/pacote`) |
| serviço: início / memória | 1,1 s / 751 MB | **0,21 s / 240 MB** |
| serviço: revisar sem cache / com cache | 26 ms / 0,12 ms | 15 ms / 0,1 ms |
| serviço: gerar (8 passos) | ~0,23 s | 0,22 s |

Equivalência em 40 sprites de `geracoes/`: o revisor reorganizado com PyTorch dá **JSON idêntico** ao original
(40/40). O ONNX dá os mesmos vereditos em 39/40; a diferença é um caso no limite do limiar (`contorno_preto` 0,36 com
limiar 0,35). O núcleo usa sigmoid em float32, como o torch; em float64, uma probabilidade mudava na 3ª casa.

## Recomendação
1. **Serviço persistente** para a skill: o revisor fica 51× mais rápido e o gerador 5×, ou ~20× com 8 passos. É a base
   do MCP da proposta do binário.
2. **Cache por pixels em memória + disco**: custa pouco, e o LLM repete revisões de sprites que não mudaram.
3. **Gerador com 8 passos** por padrão.
4. ~~Tirar o PyTorch do caminho de inferência~~: feito (seção acima).

Como a skill passa a chamar isso: `docs/propostas/2026-12-01-integracao-pixely-na-skill.md` (aguarda aprovação do
dono).

## Como reproduzir (de `pixely/`)
```bash
python3 -I quantizacao/gerador_q.py ...   # gera runs_gerador/g02/onnx/gerador_int8_parcial.onnx
python3 -I quantizacao/critico_q.py ...   # gera runs_gerador/critico_v05_onnx/critico_fp16.onnx
CUDA_VISIBLE_DEVICES= python3 -I integracao/medir.py --n 30 --n-cli 10
python3 -I integracao/exportar.py            # com PyTorch, uma vez: gera runs_gerador/pacote
python3 -I pixely/revisor.py sprite.png --onnx runs_gerador/pacote --realismo chibi
echo '{"op": "revisar", "png": "sprite.png", "realismo": "chibi"}' | python3 -I integracao/servico.py --cache-dir ~/.cache/pixely
```
