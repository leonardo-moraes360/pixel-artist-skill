# Avaliação: trocar 100% da stack por Go (2026-12-02)

**Resultado:** não migrar. O treino, o export e a síntese 3D continuam em Python. Go continua no binário `pixely`
(MCP e inferência). Status: avaliação, sem mudança de código.

## Fonte avaliada

Vladimir Vivien, "Go in the AI/ML Landscape: A Practical Guide" (Medium, 27/11/2025). O artigo deixa pesquisa e
treino com Python e defende Go para produção: binário único, pouca memória, concorrência, inicialização rápida e
tipagem forte. Bibliotecas citadas:

- base: Gonum, Golearn e Gorgonia (o autor diz que a Gorgonia está pouco ativa);
- deep learning: GoMLX e GoPJRT (XLA em CPU, GPU NVIDIA e TPU), Gonb (notebooks), GoCV, onnx-gomlx e Hugot;
- LLM, agentes e MLOps: SDKs, MCP Go-SDK, Ollama, LocalAI, yzma, Argo, Dagger e KubeFlow.

## Situação do repositório

- **Go** ([cmd/pixely/](../../cmd/pixely/), [internal/](../../internal/)): MCP e inferência ONNX via
  `onnxruntime_go`, com os modelos embutidos e a paridade conferida contra
  [internal/testdata/goldens/](../../internal/testdata/goldens/). Já segue a divisão que o artigo recomenda.
- **Python** ([treino/](../../treino/), cerca de 7,8 mil linhas): treino do crítico e do gerador (torch/CUDA),
  montagem dos datasets (numpy, PIL, scipy), export para ONNX e síntese 3D com Blender.

## Bloqueios para 100% Go

1. **Blender.** [treino/pixely/sintese3d/render.py](../../treino/pixely/sintese3d/render.py) usa `bpy`, que só
   tem API em Python. Em Go o caminho seria chamar `blender --python ...` como subprocesso, ou seja, ainda haveria
   Python. O render 3D é a única fonte de sintético aprovada.
2. **Export para ONNX.** O onnx-gomlx converte ONNX para GoMLX e volta: serve para ajustar um modelo que já veio
   de ONNX, não para exportar uma arquitetura nova criada em GoMLX. Treinar em Go quebraria o caminho de
   [treino/pixely/exportar.py](../../treino/pixely/exportar.py) até o `onnxruntime_go` e os goldens. A
   alternativa seria inferir com GoMLX/PJRT no binário, o que troca o runtime e refaz toda a paridade.
3. **Treino.** O ecossistema do GoMLX é muito menor. Não há equivalente direto ao que usamos de gradient
   checkpointing ([treino/pixely/gerador/modelo.py](../../treino/pixely/gerador/modelo.py)), quantização do
   onnxruntime e `transformers` ([experiments/avaliacao/gosto/dino.py](../../experiments/avaliacao/gosto/dino.py)).
   Não está confirmado se o PJRT CUDA suporta a RTX 5090 (Blackwell); isso precisa de teste antes de qualquer
   decisão.
4. **Custo sem ganho no produto.** Reescrever o código de pesquisa e reproduzir as métricas de g03/g04 não muda
   nada para quem usa a skill: o que é distribuído já é o binário Go.

## O que pode ir para Go

- Partes de dataset que não dependem de torch nem de Blender (manifesto, atribuições, checagem de licença,
  recortes com `image` e gonum). Ganho pequeno; só compensa se o objetivo for reduzir dependências no CI.
- Piloto isolado de GoMLX, se houver interesse: retreinar só o crítico e comparar métrica e tempo na 5090. É um
  teste, não um plano de migração.

## Referências

- Arquitetura do binário: [docs/desenvolvimento/binario.md](../desenvolvimento/binario.md)
- Release de modelos: [docs/desenvolvimento/release.md](../desenvolvimento/release.md)
- Pacote de treino: [treino/README.md](../../treino/README.md)
