# Delegação de código ao inkling local

`delegar.py` manda uma tarefa (Markdown em `tarefas/`) e arquivos de contexto ao Inkling-2-Mini servido por sglang
(`http://127.0.0.1:30000/v1`, container `inkling`). Recebe o arquivo completo, grava, roda o teste e devolve o erro
até passar (no máximo `--max` voltas). Imprime só o resumo, o que economiza tokens de quem delega. Quem delega
revisa o resultado: nesta rodada, a revisão achou um kappa com a fórmula errada, uma checagem de PNG de 8 bytes contra
uma assinatura de 4 e falta de centralização antes do PCA.

```bash
python3 -I experiments/agentes/inkling_dev/delegar.py --tarefa experiments/agentes/inkling_dev/tarefas/<tarefa>.md \
  --saida caminho/arquivo.py --contexto a.py b.py --teste "comando que sai com 0 se ok" --log experiments/agentes/inkling_dev/log.jsonl
```

O inkling ocupa ~29 GB da RTX 5090 e não roda junto com um treino do pixely (`docker stop inkling` antes de treinar).

Arquivos escritos assim: `pixely/avaliar_sinteticos.py`, `pixely/pixely/report.py` (adaptação ao v0.4),
`experiments/avaliacao/gosto/{banco,web,mcp_gosto,votar_classificador,treinar}.py` e o rascunho de `datasets/v4/DATASHEET.md`
(a última versão dele perdeu o começo do arquivo e foi completada na revisão).
