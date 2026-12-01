# Mudanças

Formato inspirado em [Keep a Changelog](https://keepachangelog.com/pt-BR/1.1.0/). Versões do binário seguem
`vX.Y.Z`; a versão da skill fica no `plugin.json`.

## [0.1.0] - não publicada

Primeira versão do binário `pixely`.

### Adicionado
- Binário `pixely` (Go) com os modelos ONNX embutidos (crítico v0.5 fp16, categoria fp16, gerador g02 int8) e o ONNX
  Runtime 1.32 embutido.
  - MCP por stdio com as ferramentas `revisar_sprite`, `gerar_direcao`, `proximo_quadro` e `licencas`, a skill como
    recurso (`skill://pixel-artist/SKILL.md`) e como prompt.
  - CLI: `pixely revisar`, `pixely gerar`, `pixely licencas` e `pixely versao`.
- Paridade com a inferência Python que o binário substitui:
  - revisor: JSON idêntico em 135 de 135 casos;
  - crítico: diferença 0;
  - gerador: 100% dos pixels iguais com o mesmo ruído na mesma CPU dos goldens (o int8 varia com o kernel da CPU).
- Cache por conteúdo (pixels + parâmetros + versão dos modelos) em memória e em disco.
- Skill 0.14.0: o revisor passa a ser chamado pelo MCP (`revisar_sprite`) ou por `pixely revisar`, e o plugin declara
  o MCP em `.mcp.json`.
- CI:
  - PR com job `plano`, que escolhe os jobs pela área alterada;
  - release por tag com atestação;
  - gitleaks, CodeQL (Go, Python, Actions) e Dependabot.
- `install.sh --binario`, com SHA256 conferido.
- Guias novos: `docs/desenvolvimento/compilar.md` (outros sistemas e arquiteturas) e `docs/desenvolvimento/release.md`.

### Mudado
- Reestruturação do repositório:
  - `pixely/` virou `treino/`, pacote Python instalável, sem `sys.path`;
  - os datasets foram para `datasets/vN`;
  - os experimentos foram agrupados por tema;
  - resultados de quantização, integração e gerador foram para `docs/resultados/`.
- Imagens dos datasets e checkpoints `.pt` saíram da árvore e agora ficam nas Releases `dataset-v1..v5` e
  `pesos-historicos` (`datasets/MANIFESTO.json`, `python -m pixely.dataset.baixar`).
- README, AGENTS, CONTRIBUTING e SECURITY reconciliados com o código.

### Removido
- Inferência Python substituída pelo binário: `revisor.py`, `predict.py` (movido para os estudos em
  `experiments/avaliacao/pixely_estudos/`), `export.py`, `gerador/amostrar.py`, `gerador/inferencia.py`,
  `integracao/servico.py`, `integracao/medir.py`, os scripts de quantização e o workflow `publicar-pixely`.
- 53 itens do ContentDB com licença "Other (Free/Open)", fora da política, saíram dos metadados dos datasets v4 e v5
  e não foram redistribuídos (lista em `datasets/v4/REMOVIDOS_LICENCA.txt` e `datasets/v5/REMOVIDOS_LICENCA.txt`).
  O crítico v0.5 foi treinado com eles (0,02% do v4); a próxima versão treina sem.
