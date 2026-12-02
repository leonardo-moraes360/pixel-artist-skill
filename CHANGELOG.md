# Mudanças

Formato inspirado em [Keep a Changelog](https://keepachangelog.com/pt-BR/1.1.0/). Versões do binário seguem
`vX.Y.Z`; a versão da skill fica no `plugin.json`.

## [Não lançado]

### Adicionado
- Skill 0.15.0: `tools/normalizar.py` recupera a grade de imagens com pixels falsos (difusão, upscale suave, JPEG)
  antes de medir a referência (§4). Proposta em `docs/propostas/2026-12-02-normalizar-pixels-falsos.md`.

## [0.2.0] - 2026-12-02

Gerador novo (g04) embutido no binário. Crítico e categoria seguem os do pixely v0.5.

### Adicionado
- Gerador **g04** (pacote de modelos `pixely-v0.6`), treinado no dataset v6 com canvas 64 e ~33M parâmetros.
  - A saída é a classificação de cada pixel sobre a paleta da origem, com até 256 cores. O resultado só usa cores do
    sprite de entrada, por construção.
  - A origem espelhada entra no modelo, o que melhora a troca esquerda ↔ direita.
  - Acerto de cor por pixel na validação do v6, contra o g02 da v0.1.0:
    - personagens compostos: trocar direção de 0,21 para 0,73 e próximo quadro de 0,31 para 0,83;
    - personagens detalhados: trocar direção de 0,27 para 0,40 e próximo quadro de 0,43 para 0,50.
  - O int8 usa `reduce_range` (pesos de 7 bits). Sem isso, em CPUs AVX2 sem VNNI, o kernel int8 satura e a saída
    diverge. A qualidade fica igual à do fp32. Detalhes em `docs/resultados/gerador.md`.
- `treino/pixely/gerador/onnx_ref.py`: referência Python da inferência ONNX, passo a passo igual ao Go. Ela gera os
  goldens do gerador: 100% dos pixels iguais ao Go nos 6 casos, em modo estrito.
- Treino do gerador:
  - `--paleta` (g04) e `--ckpt` (gradient checkpointing);
  - avaliação do bloco A (altura ≥ 48);
  - `--carga` também na avaliação;
  - pares do v6 separados entre compostos e detalhados.

### Mudado
- `meta.json` do pacote ganhou `gerador.paleta` e `gerador.entradas`. O binário escolhe o formato do gerador por eles
  e continua lendo pacotes antigos (g02).
- O gerador ficou mais lento e maior: ~1,3 s por geração de 8 passos em CPU (4 threads) e +23 MB no binário.
- `install.sh --binario` procura a última Release `vX.Y.Z` em vez da marcada como "Latest". Uma Release de dataset
  tinha ficado com essa marca e quebrava a instalação. A release do binário passa a sair com `--latest`.

### Corrigido
- `.gitignore`: a regra do layout antigo (`pixely/`) escondia arquivos novos em `treino/pixely/`.

## [0.1.0] - 2026-12-01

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
