# Como contribuir

Obrigado pelo interesse. O repositório tem quatro partes com regras diferentes: a **skill** (`plugins/pixel-artist/`),
o **binário** `pixely` (`cmd/`, `internal/`), o **treino** dos modelos (`treino/`, `datasets/`) e os **experimentos**
(`experiments/`). Ao participar, você concorda com o [Código de Conduta](CODE_OF_CONDUCT.md).

## Antes de começar

- Bugs e ideias: abra uma issue com o problema, como reproduzir e o resultado esperado.
- Vulnerabilidades: **não** abra issue; siga o [SECURITY.md](SECURITY.md).
- Mudanças grandes: abra uma issue antes do PR para alinhar a abordagem.

## Fluxo

1. Faça um fork e crie uma branch a partir da `main` (`feat/...`, `fix/...`, `docs/...`, `data/...`).
2. Um objetivo por PR. Commits coesos, em português. **Não adicione linhas de coautoria.**
3. No PR, descreva o que mudou, como foi validado e o que ficou pendente. O CI roda só os jobs da área alterada (job
   `plano`) e o check `resultado` precisa passar.

## Skill

- A skill só muda com aprovação do mantenedor (seção 9 do `SKILL.md`). Proponha em
  `docs/propostas/AAAA-MM-DD-assunto.md`: problema, evidência, texto proposto e critério verificável. Registre a
  proposta no índice [docs/propostas/README.md](docs/propostas/README.md).
- Ao mudar o `SKILL.md`, aumente a `version` em `plugins/pixel-artist/.claude-plugin/plugin.json` (semver) e
  registre no [CHANGELOG.md](CHANGELOG.md).
- Antes do PR: `claude plugin validate .` e `claude plugin validate ./plugins/pixel-artist`.

## Binário (Go)

- Go conforme o `go.mod`, cgo ligado. `make modelos ort` prepara os modelos e o ONNX Runtime;
  `make test` roda os testes, inclusive a paridade com os goldens. Guia: [docs/desenvolvimento/compilar.md](docs/desenvolvimento/compilar.md).
- `gofmt`, `go vet` e `staticcheck` limpos. Arquitetura e especificação: [docs/desenvolvimento/binario.md](docs/desenvolvimento/binario.md).
- Mudança de comportamento do revisor ou do gerador precisa de goldens novos e justificativa no PR.

## Treino

- Python ≥ 3.12. `pip install -e "treino[treino,dev]"` e rode de `treino/` (`python -m pixely...`).
  Sem `sys.path`, sem dependências novas sem justificativa.
- `ruff check` e `pytest` limpos.
- **Splits** por grupo de origem; não mova itens entre splits para melhorar métricas.
- **Avaliação**: escolha configurações pela validação; o teste é avaliado uma vez por configuração final
  (`python -m pixely.critico.eval_test`). Informe treino/validação/teste e baseline no PR e atualize o
  [MODEL_CARD](treino/MODEL_CARD.md).
- **Pesos e dados** não vão para o git: checkpoints e imagens ficam nas Releases (ver
  [docs/desenvolvimento/release.md](docs/desenvolvimento/release.md)).

## Datasets

- Só licenças abertas e verificáveis por item: CC0, CC BY, CC BY-SA, OGA-BY, GPL 2/3, LGPL, AGPL, MIT, Unlicense,
  0BSD, WTFPL, Apache-2.0, BSD, Zlib, ISC, EUPL, MPL. Nada NC ou ND, nada sem licença declarada (inclusive "Other").
- Até o v7 (baseline): nada gerado por IA (fonte com commit ou upload anterior a 2023-01-01; síntese própria só por
  render 3D de modelo com licença aberta, marcada `sintetico=1`).
- A partir do v8: pixel art e pseudo pixel art sintéticas geradas por IA são aceitas, marcadas com `sintetico=1` e
  `origem_sintetica=ia:<modelo>@<versão>`, normalizadas para a grade real, só no split de treino e com as
  salvaguardas de [docs/propostas/2026-12-03-sintetico-ia.md](docs/propostas/2026-12-03-sintetico-ia.md).
- Cada item com `licenca`, `autoria` e `url` em `metadata.csv`; regenere `ATRIBUICOES.md` com
  `python -m pixely.dataset.atribuicoes datasets/vN`. O CI confere as duas coisas
  (`treino/scripts/checar_licencas.py`).
- Não inclua arte de terceiros sem licença nem personagens ou marcas protegidas.

## Licença

Ao contribuir, você concorda que sua contribuição de código e documentação será licenciada sob a
[Licença MIT](LICENSE). Itens de dataset mantêm a licença da fonte original.
