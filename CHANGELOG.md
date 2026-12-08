# Mudanças

Formato inspirado em [Keep a Changelog](https://keepachangelog.com/pt-BR/1.1.0/). Versões do binário seguem
`vX.Y.Z`; a versão da skill fica no `plugin.json`.

## [Não lançado]

### Adicionado
- Gerador v2 (`128×128`, 8 direções + *keyframes* + `--subpixel` PixelDiT): suporte completo no binário Go (`internal/models`, `internal/engine/gerador`, `internal/engine`, `internal/mcp`, `cmd/pixely`) e no treino/export Python (`modelo_paleta.py`, `treinar.py`, `exportar.py`, `onnx_ref.py`), com paridade Go × Python `1,0000`, latência CPU `1,25 s` (4 threads, 8 passos, CFG=1,4) e pacote de modelos **`pixely-v0.10`** publicado (`g11b --subpixel` + Crítico v0.6).
- `pixely normalizar` / `normalizar_sprite` (Fase 1 de animação): `--enquadrar` (`--escala` 1,0–3,0, `--ancora` `centro|base|esquerda|direita|topo`, `--preenchimento` `transparente|solido:#rrggbb|estender-borda`) preservando escala nativa 1:1 com retorno de `(offset_x, offset_y)`, e `--sheet WxH` para extração de paleta mestre unificada em OKLab sobre toda a folha (`internal/engine/imagem/oklab.go`, `internal/engine/normalizar/enquadrar.go`).
- `pixely checar` / `checar_sprite` (Fase 1 de animação): auditoria temporal em `--sheet`/`--quadros` (`flicker_paleta`, `estabilidade_area`, `estabilidade_altura`, `deriva_pivo`) e fechamento de loop com `--loop` (`fechamento_loop`), calibrada em 105 folhas reais do split de validação do `v7` (< 4% falso alerta; 100% revocação em corrupções sintéticas).
- Skill **0.19.0** (Fase 2 de animação): §7 atualizada com tabela conciliada (`idle` 4–8, `walk` 4/6–8, `run` 4–8, `ataque` 3–6 retrô / 8–12 fluido, `pulo` 5, `morte` 6–8), roteiro de movimento em 3 estágios físicos, pose inicial em movimento, enquadramento pré-animação (`--enquadrar`) e polimento pós-auditoria temporal (§7, §8, §10). Proposta atualizada em `docs/propostas/2026-12-06-animacao-ciclos-completos-e-keyframes.md`.
- Datasets `datasets/v7s` (síntese 3D Fase 2: 36.872 sprites em 8 direções, 100% com normal map OpenGL `_n.png`, paleta adaptativa e variantes modulares) e `datasets/v7_critico` (307.819 itens unificando `v7` + `v5` com 4 níveis nativos de `modo` para o crítico v0.6), catálogos `catalogo_v7s*.json`, `build_critico_v06.py`, suporte a 4 níveis de `modo` no crítico (`critico/train.py`), preparação do gerador Fase 2 (96/128 px, 8 direções, `--espelhar-ausentes`) e pipeline OKLab/azimute em `experiments/ia_sintetico/`.
- Notas de 2026-12-05/06 em `docs/notas/` e proposta `docs/propostas/2026-12-06-animacao-ciclos-completos-e-keyframes.md`.
- Teste Go (`internal/models/models_test.go`) garantindo que `v6s` esteja presente nas atribuições e licenças embutidas.

### Corrigido
- `plugins/pixel-artist/hooks/hooks.json`: aviso de `SessionStart` passa a orientar `./install.sh --so-binario` (evitando conflito com a trava de cópia duplicada quando o plugin já está instalado).
- `install.sh`: documenta `--so-binario`, rejeita opções `--*` desconhecidas, aceita `Linux/arm64`, avisa se `~/.local/bin` não estiver no `PATH` e evita registrar MCP `pixely` duplicado ou falhar em reexecuções quando o plugin ou o MCP já existem no Claude Code.
- `scripts/package_antigravity.sh` e `README.md`: o tarball `pixel-artist-antigravity.tar.gz` agora empacota a raiz `pixel-artist/` (em vez de `pixel-artist-antigravity/`) e o README orienta extrair em `~/.gemini/config/plugins/`.
- Atribuições embutidas do `pixely`: `exportar.py` (`--dados-gerador v6,v6s`), `Makefile` (`modelos`) e `.github/workflows/release.yml` (`.cache/build/docs/`) agora incluem `datasets/v6s/ATRIBUICOES.md` e a nota de `v6s` em `LICENCAS.md`.
- CI de dados (`.github/workflows/pr.yml`) e `atribuicoes.py`: cobertura completa de licenças e paridade de `ATRIBUICOES.md` para `v6`, `v6s`, `v7`, `v7s` e `v7_critico` (preferindo `metadata.csv.gz` e preservando notas de `v6_render3d`/`v7_render3d`), além de atualização dos docs defasados (`README.md`, `AGENTS.md`, `SECURITY.md`, `treino/README.md`, `docs/desenvolvimento/`).

## [0.4.0] - 2026-12-05

Gerador `g08c` (`pixely-v0.8`) com CE ponderada em `t` e Classifier-Free Guidance (eliminando o chuvisco nos detalhados em 8 passos), auditoria de sprites modulares no `pixely` (`checar`/`normalizar`), síntese 3D Fase 2 (5/8 direções e normal maps OpenGL), retomada completa de treino e skill `0.18.0`.

### Adicionado
- Gerador **g08c** (pacote de modelos `pixely-v0.8`, `cfg_padrao=1.4`, 8 passos de Euler): recorde em todas as linhas dos detalhados (`v6_pares`: 0,420 / 0,532; `v6_pares_a48`: 0,418 / 0,565, +0,019 em direção sobre `g06b`) e salto na limpeza pelo revisor `pixely` (`limpo_antes` de 0,397–0,407 para 0,474–0,476, quase igual ao alvo real 0,481–0,496; `P(chuvisco)` de 0,094–0,115 para 0,051–0,069), mantendo `critico.onnx` e `categoria.onnx` idênticos ao `pixely-v0.7` e 100% de paridade estrita Go × Python nos 6 goldens.
- Suporte a **Classifier-Free Guidance (CFG)** no `exportar.py`, `onnx_ref.py` e no binário Go `pixely` (`--cfg` na CLI, parâmetro `cfg` no MCP `gerar_direcao`/`proximo_quadro`, inferência em lote `B=2` em 1 chamada ONNX por passo).
- `pixely checar` / `checar_sprite`: auditoria de sprites modulares (`--camadas`, `--normal-map` OpenGL +Y up / Z > 0,5 / alfa 1:1, `--mascara`, `--tipo peca` com orçamento empírico de 4–12 cores, `--permitir-alfa-sombra` para sombra nos pés, `--rampas-isoladas` + `--mascara-rampa` para *palette swap*, e `sem_borda_cortada` em sprite único).
- `pixely normalizar` / `normalizar_sprite`: `--compor` para compor camadas alinhadas antes de `--limpar-furos` e `--contorno-seletivo`, evitando costuras escuras internas.
- Skill **0.18.0**: orçamento empírico de cores por tipo de asset (§2.5: peça modular isolada 4–12 cores, personagem estilizado 20–40 cores, realista até paleta mestre HD) e documentação das novas opções modulares de `checar_sprite` e `normalizar_sprite` (§8, §10). Proposta em `docs/propostas/2026-12-05-sprites-modulares-pixely.md`.
- Treino do gerador (`modelo.py`, `modelo_paleta.py`, `treinar.py`): `--ce-pow` (ponderação `(1-t)^p` na cross-entropy), `--p-cfg` / `--cfg`, `--drop`, `--wd`, `--aum-cor` (rotação de matiz em OKLab preservando luminância `L`), `--salvar-cada` e `--retomar` (`ultimo.pt` atômico com rede, EMA, otimizador, scheduler e passo).
- Síntese 3D Fase 2 (`treino/pixely/sintese3d/`): `--direcoes 4|5|8` (incluindo diagonais isométricas `sl`/`nl`), `--normal-map` (passagem `Normal` do Cycles -> normal map OpenGL `_n.png` com alfa 1:1) e `--espelhar-diagonais` (espelha `so`/`o`/`no` invertendo canal R no normal map), com teste ponta a ponta validado pelo binário Go (`treino/tests/test_sintese3d_fase2.py`).
- Scripts dos experimentos de sintético de IA em `experiments/ia_sintetico/` e handoff em `docs/handoffs/2026-12-05-gerador-detalhados-e-ia-sintetica.md`.

## [0.3.0] - 2026-12-04

Zero Python no fluxo padrão (`checar`, `normalizar`, leitura nativa de JPEG), gerador `g06b` (`pixely-v0.7`), fechamento da triagem `v0.2.0` (G8/G9/item 11), suporte ao Antigravity, release multiplataforma e skill `0.17.0`.

### Adicionado
- Gerador **g06b** (pacote de modelos `pixely-v0.7`, pré-treino no `v6s` + ajuste fino no `v6`): acerto de cor nos compostos sobe de 0,730 para 0,808 (trocar direção) e de 0,834 para 0,873 (próximo quadro), mantendo `critico.onnx` e `categoria.onnx` idênticos ao `pixely-v0.6` e 100% de paridade Go × Python nos 6 goldens.
- `pixely`: `--espelhar` no `gerar` / `gerar_direcao` (G8, grava a lateral oposta espelhada), ordenação automática de sementes pelo crítico quando `--sementes > 1` (G9, com `rank`, `limpo`, `defeitos_confirmados` e `isolados`) e `--ref` no `revisar` / `revisar_sprite` (item 11, calibração relativa contra referências aprovadas do projeto).
- Skill 0.17.0: binário `pixely` como caminho padrão de normalização (`normalizar_sprite` / `pixely normalizar`) e checks da §8 (`checar_sprite` / `pixely checar`, incluindo cena e spritesheet); precedência de paleta mestre HD definida no guia de estilo do projeto (§2.5); exemplos de referência protegida (§4); separação entre prancha de conceito (`bones` opcional, `status: "pendente"` no log) e asset de produção (§8–§9); limite de 64×64 do gerador e checagem de `pixely versao` documentados. Proposta em `docs/propostas/2026-12-04-rodada3-e-fluxo-binario.md`.
- `pixely`: leitura nativa de JPEG (`image/jpeg`), parser universal de paleta (`.gpl`, `.hex`, `.txt`, `.json`, `.png`, inline) com quantização CIELAB, subcomandos/ferramentas MCP `checar` (`checar_sprite`: §8, modo cena e `--sheet`/`--quadros`) e `normalizar` (`normalizar_sprite`: grade automática ou `--tamanho WxH`, `--chroma-key`, mediana do miolo, paleta CIELAB, limpeza opcional e contorno seletivo), além de `--paleta` opcional no `revisar`.
- Empacotamento e instalação para Antigravity (`scripts/package_antigravity.sh`, `install.sh --antigravity`), hook `SessionStart` avisando se `pixely` faltar no `PATH`, proteção contra cópia duplicada e venv em `install.sh --with-deps`, e matriz de release multiplataforma (`linux/amd64`, `linux/arm64`, `darwin/arm64`).
- CI: job `dados` cobrindo `datasets/v1..v7` + `v6s`, salvaguardas de `sintetico=1` em `checar_licencas.py` e escopo Go `./cmd/... ./internal/...`.
- Skill 0.16.0: informações obrigatórias para rodar a skill (assunto, realismo, resolução, tipo e vista, paleta e,
  conforme o asset, direções e enquadramento). Se faltarem, o agente pergunta por formulário ou numa lista numerada
  com os padrões sugeridos (§1). Proposta em `docs/propostas/2026-12-02-parametros-obrigatorios.md`.
- Skill 0.15.0: `tools/normalizar.py` recupera a grade de imagens com pixels falsos (difusão, upscale suave, JPEG)
  antes de medir a referência (§4). Proposta em `docs/propostas/2026-12-02-normalizar-pixels-falsos.md`.

## [0.2.1] - 2026-12-02

Triagem dos atritos do primeiro uso da v0.2.0 ([docs/propostas/2026-12-02-atritos-pixely-v0.2.0.md](https://github.com/leonardo-moraes360/pixel-artist-skill/blob/main/docs/propostas/2026-12-02-atritos-pixely-v0.2.0.md)).
Os modelos não mudam.

### Adicionado
- `revisar`: o JSON ganhou `probabilidades` (P de cada defeito), `abaixo_do_limiar` (os 3 defeitos mais prováveis
  abaixo de 0,35, com a região do mapa) e `confianca` (as 3 categorias e os 3 modos mais prováveis). As chaves
  antigas não mudam.
- `gerar`: o JSON ganhou `saidas` (por arquivo: semente, tamanho, caixa, cores, altura nativa, razão de altura e
  pixels descartados fora do quadro), `altura_entrada`, `segundos`, `sobrescritos` e `avisos` (altura nativa abaixo
  de 48, fora da faixa de treino). `arquivos` continua igual.
- `gerar --prefixo` e `--recortar` (CLI e MCP).

### Mudado
- `gerar` devolve a saída no tamanho, na escala e na posição da entrada, com os pés na mesma linha. Até a v0.2.0 a
  saída saía recortada pela silhueta, em escala nativa, com tamanho diferente por semente; `--recortar` mantém esse
  comportamento.
- `gerar --saida` aceita um arquivo `.png` quando há uma semente. Antes, `--saida gen.png` criava uma pasta chamada
  `gen.png`.
- `gerar` recusa `--de` igual a `--para` na tarefa `direcao`: o modelo nunca foi treinado com a mesma direção.
- Ajuda da CLI, descrições do MCP e README explicam o `limpo`, os limites do gerador (64×64, altura de 48 a 62 px, 8
  passos) e aceitam `hiper-realista` na grafia da skill (o binário já normalizava o hífen).
- O cache do revisor ganhou a versão do esquema do JSON na chave, para não servir relatórios gravados pela v0.2.0.
- Release do binário sai com o título "pixely vX.Y.Z (binário)", para não se confundir com os pacotes de modelos.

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
