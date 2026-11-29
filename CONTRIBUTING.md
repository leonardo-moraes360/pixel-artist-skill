# Como contribuir

Obrigado pelo interesse. Este repositório tem três partes com regras diferentes: a **skill** (`plugins/pixel-artist/`), o **pixely** (`pixely/`) e os **experimentos** (`experiments/`). Ao participar, você concorda com o [Código de Conduta](CODE_OF_CONDUCT.md).

## Antes de começar

- Bugs e ideias: abra uma issue descrevendo o problema, como reproduzir e o resultado esperado.
- Vulnerabilidades: **não** abra issue; siga o [SECURITY.md](SECURITY.md).
- Mudanças grandes: abra uma issue antes do PR para alinhar a abordagem.

## Fluxo

1. Faça um fork e crie uma branch a partir da `main` atualizada (`feat/...`, `fix/...`, `docs/...`, `data/...`).
2. Mantenha cada PR focado em um objetivo; não misture mudanças não relacionadas.
3. Commits coesos, com mensagem descritiva em português. **Não adicione linhas de coautoria.**
4. Abra o PR descrevendo o que mudou, como foi validado e o que ficou pendente.

## Skill (`plugins/pixel-artist/skills/pixel-artist/SKILL.md`)

- A skill só muda com aprovação do mantenedor (seção 9 do `SKILL.md`). Proponha a mudança como arquivo em `docs/propostas/AAAA-MM-DD-assunto.md`, com: o problema observado, a evidência (caso no `skill-feedback.jsonl`, imagem, métrica), o texto proposto e o critério verificável que passa a valer.
- Mantenha o frontmatter (`name`, `description`) válido e a `description` curta.
- Rode antes do PR:
  ```bash
  claude plugin validate .
  claude plugin validate ./plugins/pixel-artist
  ```
- Ao mudar a skill, aumente `version` em `plugins/pixel-artist/.claude-plugin/plugin.json` (semver).

## pixely

- **Dados**: só itens com licença aberta e verificável (CC0, CC-BY, CC-BY-SA, OGA-BY, GPL). Registre fonte, commit fixo, licença e autoria em `metadata.csv` e atualize `data/ATRIBUICOES.md` e `data/DATASHEET.md`. Não inclua arte de terceiros sem licença, nem personagens ou marcas protegidas.
- **Splits**: o split é por grupo de origem. Não mova itens entre splits para melhorar métricas.
- **Treino**: escolha configurações pela **validação**; o teste é avaliado uma vez por configuração final (`pixely/eval_test.py`). No PR, informe as métricas de treino/validação/teste, o baseline e o diagnóstico de over/underfitting (`pixely/report.py`). Atualize o `MODEL_CARD.md`.
- **Pesos**: publique `best.pt` e `pixely_weights.json` do mesmo checkpoint; arquivos acima de 50 MB vão em Release, não no git.

## Código

- Python 3.11+, dependências em `pixely/requirements.txt`; sem dependências novas sem justificativa.
- Scripts devem rodar com `python3 -I` (sem depender do diretório atual) e aceitar caminhos por argumento.
- Não versionar arquivos gerados (`dist/`, `__pycache__/`, `pixely/raw/`).

## Licença

Ao contribuir, você concorda que sua contribuição de código e documentação será licenciada sob a [Licença MIT](LICENSE). Itens de dataset mantêm a licença da fonte original.
