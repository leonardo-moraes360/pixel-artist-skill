# Proposta: como a skill passa a chamar o pixely (revisor e gerador)

Status: **proposta, aguarda aprovação do dono** (seção 9 do `SKILL.md`). Base: medições em `docs/resultados/integracao.md`
e `docs/resultados/quantizacao.md` (2026-12-01).

## Situação hoje
A skill manda rodar `python3 -I pixely/revisor.py sprite.png --realismo <nível>` a cada asset (§ verificação e § pixely
v0.5). Cada chamada sobe um processo novo com PyTorch: **0,92 s e 709 MB** só para o revisor, que trabalha ~20 ms. O
gerador (`amostrar.py`) leva 4,9 s por sprite. A skill ainda não usa o gerador, porque ele não generaliza fora do LPC.

## O que já está pronto (PR desta proposta)
- `revisor.py --onnx <pacote>`: o mesmo revisor sem PyTorch (ONNX Runtime + numpy). **0,24 s e 195 MB** por chamada.
  Vereditos iguais ao do PyTorch em 39 de 40 sprites; a única diferença foi um caso no limite do limiar.
- `integracao/exportar.py`: gera o pacote com o crítico fp16, a categoria fp16, o gerador int8 parcial e um
  `meta.json` com os hashes. São 31 MB no total (os pesos `.pt` somam 80 MB).
- `integracao/servico.py`: processo persistente sem PyTorch, com cache por pixels em memória e disco. Inicia em 0,21 s
  e ocupa 240 MB. Revisar leva 15 ms (0,1 ms com cache) e gerar leva 0,22 s com 8 passos.

## Proposta em 3 fases

### Fase 1: CLI sem PyTorch (mudança mínima na skill)
- Release `pixely-v0.5-onnx` com o pacote (`critico.onnx`, `categoria.onnx`, `meta.json`, scripts) e `SHA256SUMS`.
  Dependências: `numpy`, `scipy`, `Pillow`, `onnxruntime`. Não precisa de PyTorch.
- Texto do `SKILL.md`, onde hoje está `python3 -I pixely/revisor.py sprite.png --realismo <nível>`:
  > `python3 -I pixely/revisor.py sprite.png --onnx pacote --realismo <nível>` (sem PyTorch; ~0,25 s por imagem).
  > Sem o pacote, o caminho antigo (`--run runs/v05`, PyTorch) continua valendo.
- Ganho: o revisor fica 4× mais rápido e usa 3,6× menos memória por chamada. A instalação também fica mais leve
  (onnxruntime ~20 MB contra PyTorch ~700 MB).

### Fase 2: servidor MCP do pixely (processo persistente)
Um agente não consegue manter um pipe aberto entre comandos do shell. Quem mantém um processo vivo e conversa com ele é
o cliente MCP. Por isso o processo persistente certo para a skill é um **servidor MCP stdio**. O `servico.py` já fala
uma requisição JSON por linha; falta embrulhá-lo em JSON-RPC do MCP, como já foi feito no MCP mínimo de
`experiments/avaliacao/gosto/`.
- Ferramentas: `revisar_sprite(png, realismo)`, `gerar_direcao(png, de, para, sementes)`,
  `proximo_quadro(png, direcao, sementes)`. Entrada e saída por caminho de arquivo (menos tokens que base64).
- Declarado no `.mcp.json` do plugin `pixel-artist`, para o Claude Code subir o servidor junto com a skill.
- Cache em `~/.cache/pixely`, com chave pelos pixels + parâmetros + hash do modelo. Sprite já revisado sai em ~0,1 ms,
  e modelo novo invalida o cache sozinho.
- Texto da skill: "com o MCP `pixely` disponível, use `revisar_sprite`; sem ele, a CLI da fase 1".
- O gerador entra na skill **só quando generalizar** (depois do dataset v6). Até lá a ferramenta existe, mas a skill
  não manda usá-la.

### Fase 3: binário único em Go
Como em `docs/propostas/2026-12-01-binario-go-mcp.md`. O pacote ONNX e o protocolo das ferramentas são os mesmos da
fase 2; muda só o executável.

## O que precisa de aprovação
1. Fase 1: trocar o comando do revisor no `SKILL.md` e no `tools/README.md`, e publicar a Release `pixely-v0.5-onnx`.
2. Fase 2: criar o servidor MCP e declarar o `.mcp.json` no plugin. Isso muda a instalação do plugin.
3. Quando o gerador entra no fluxo da skill (critério sugerido: no voto cego, saídas do gerador para sprites da
   skill aprovadas em ≥ 60%).
