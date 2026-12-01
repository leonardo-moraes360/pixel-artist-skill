Implemente o sistema de VOTO CEGO do "gosto aprendido" em `experiments/avaliacao/gosto/`. Só biblioteca padrão do Python 3.12
(sqlite3, http.server, json, html, uuid, shutil, argparse, random, math). Nada de Flask, FastAPI ou SDK do MCP.
Tudo roda local: o servidor web escuta SÓ em 127.0.0.1 (as referências não têm licença aberta e não podem sair da máquina).

Arquivo pedido nesta tarefa: indicado em "Arquivo a escrever". São quatro arquivos no total (o pedido vem um por vez):
`banco.py`, `web.py`, `mcp_gosto.py`, `votar_classificador.py`.

## banco.py
- `DB = experiments/avaliacao/gosto/dados/votos.db`; imagens copiadas para `experiments/avaliacao/gosto/dados/imagens/<item_id>_<asset|ref>.png`
  (caminhos relativos a este arquivo; crie as pastas).
- Tabelas:
  - `itens(id TEXT PK (uuid4 hex[:12]), lote TEXT, descricao TEXT, asset TEXT, ref TEXT NULL, origem TEXT, criado_em TEXT ISO)`
  - `votos(item_id TEXT, votante TEXT, nota INTEGER CHECK(nota BETWEEN 0 AND 3), criado_em TEXT, PRIMARY KEY(item_id, votante))`
- Funções: `conectar()`, `postar_item(asset_path, ref_path=None, lote='', descricao='', origem='')` (copia os PNGs, valida que
  abrem como PNG pela assinatura `\x89PNG`, devolve id), `votar(item_id, votante, nota)` (upsert), `pendentes(votante)`
  (itens sem voto desse votante), `item(item_id)`, `resultados(votante_a='dono', votante_b_prefixo='classificador:')` que só
  considera itens com voto do dono E de um classificador e devolve: n, concordância exata, concordância ±1, kappa de Cohen
  ponderado quadrático, correlação de Spearman, matriz 4×4 (linhas = dono), por classificador.
- `exportar_json(caminho)` grava itens + votos.
- NOMES = ['ruim', 'razoável', 'bom', 'excelente'] (nota 0..3).

## web.py
`python3 -I experiments/avaliacao/gosto/web.py [--porta 8765]` -> ThreadingHTTPServer em 127.0.0.1.
- `GET /` página HTML (CSS embutido, sem JS externo): pega um item ALEATÓRIO entre `pendentes('dono')`. Mostra a referência
  (se houver) e o asset lado a lado, ampliados por fator inteiro até ~384 px de altura, com `image-rendering: pixelated`,
  fundo xadrez para transparência, lote e descrição pequenos embaixo. Quatro botões (ruim, razoável, bom, excelente) que
  fazem POST e recarregam; atalhos de teclado 1-4. Mostra "faltam N". Sem pendentes: mensagem e link para /resultados.
  NUNCA mostre o voto do classificador nesta página.
- `POST /api/voto` JSON {item_id, nota} -> votar(item_id, 'dono', nota). Valide nota 0..3 e item existente (400 se não).
- `GET /img/<item_id>/<asset|ref>` serve o PNG (404 se não houver). Valide o item_id com regex `^[0-9a-f]{12}$`.
- `GET /resultados` página com a tabela de `resultados()` e a matriz 4×4 por classificador. Só itens que os dois votaram.
- Escape todo texto com `html.escape`.

## mcp_gosto.py
Servidor MCP mínimo por stdio (JSON-RPC 2.0, uma mensagem JSON por linha em stdin/stdout; logs só em stderr).
- `initialize` -> {"protocolVersion": <a do pedido ou "2025-06-18">, "capabilities": {"tools": {}}, "serverInfo": {"name": "gosto", "version": "0.1.0"}}
- `notifications/initialized` (sem resposta), `ping` -> {}.
- `tools/list` -> três ferramentas com inputSchema JSON Schema:
  - `postar_item`: {asset: string (caminho absoluto de PNG), referencia?: string, lote?: string, descricao?: string, origem?: string} -> texto com o id.
  - `listar_pendentes`: {votante?: string (padrão 'dono')} -> texto com a contagem e os ids.
  - `resultados`: {} -> texto JSON de resultados().
- `tools/call` -> {"content": [{"type": "text", "text": ...}], "isError": bool}. Erros de ferramenta voltam com isError true;
  método desconhecido -> erro JSON-RPC -32601.

## votar_classificador.py
`pixely/.venv/bin/python -I experiments/avaliacao/gosto/votar_classificador.py --run pixely/runs_v4/w64 [--modelo experiments/avaliacao/gosto/modelo_<run>.npz]`
- NUNCA lê votos do dono (consulta só `pendentes('classificador:<nome do run>')`).
- Para cada item pendente: features como em `experiments/avaliacao/gosto/treinar.py` (função `extract` de lá processa itens; reaproveite
  as funções `preprocess` e a lógica de features para UMA imagem: refatore importando `treinar` e usando o mesmo cálculo).
- Se `--modelo` existir (npz com mu, sd, V (PCA) e w da regressão logística), nota = quartil da probabilidade nos cortes
  0,25/0,5/0,75; senão, nota pela probabilidade de 'limpo' do pixely nos mesmos cortes. Grava votar(id, 'classificador:<run>', nota).
- Imprime quantos itens votou.

## Observação para testes
`banco.py` deve aceitar a variável de ambiente `GOSTO_DADOS` (pasta que substitui `experiments/avaliacao/gosto/dados`), lida em tempo
de chamada (função `_dados()`), para os testes usarem uma pasta temporária.
