# Releases

| tag | o que publica | como |
|---|---|---|
| `vX.Y.Z` | binário `pixely` (`linux/amd64`, `linux/arm64`, `darwin/arm64`), `pixel-artist.zip` (claude.ai), `pixel-artist-antigravity.tar.gz` (Antigravity), `SHA256SUMS` e atestação de proveniência | push da tag; `.github/workflows/release.yml` |
| `pixely-v0.x` | modelos: pacote ONNX (`pixely-v0.9-onnx.tar`) que o binário embute | manual (abaixo) |
| `dataset-vN` | imagens, metadados e atribuições de cada dataset | manual |
| `pesos-historicos` | checkpoints `.pt` do crítico v0.1 a v0.5 | manual |

## Binário

1. Na `main` atualizada, registre a versão no [CHANGELOG.md](../../CHANGELOG.md) (seção `## [X.Y.Z]`). A seção vira a
   nota da Release.
2. `git tag vX.Y.Z && git push origin vX.Y.Z`.
3. O workflow:
   - cria o rascunho da Release com `pixel-artist.zip` e `pixel-artist-antigravity.tar.gz`;
   - baixa os modelos e o ONNX Runtime em cada runner (`linux/amd64`, `linux/arm64`, `darwin/arm64`), conferindo os sha256 dos manifestos;
   - roda os testes e compila com a versão injetada;
   - empacota `pixely_vX.Y.Z_<os>_<arch>.tar.gz` com o binário, `LICENSE` e os documentos preparados em `.cache/build/docs/` (`LICENCAS.md`, `MODEL_CARD.md`, `ATRIBUICOES.md`, incluindo `v6s`);
   - gera o `SHA256SUMS` e a atestação de proveniência, e publica a Release como `latest`.
4. Confira: `gh attestation verify pixely_vX.Y.Z_linux_amd64.tar.gz --repo leonardo-moraes360/pixel-artist-skill`.

## Modelos (quando houver crítico ou gerador novo)

```bash
cd treino
python -m pixely.exportar --run runs/v06 --gerador runs_gerador/g08c --dados-critico v7_critico --dados-gerador v6,v6s --cfg-padrao 1.4 --saida runs_gerador/pacote
cd runs_gerador/pacote
tar --sort=name --owner=0 --group=0 --numeric-owner --mtime='AAAA-MM-DD 00:00Z' -cf ../pixely-v0.9-onnx.tar \
  critico.onnx categoria.onnx gerador.onnx meta.json LICENCAS.md MODEL_CARD.md ATRIBUICOES.md
cd .. && sha256sum pixely-v0.9-onnx.tar
gh release create pixely-v0.9 pixely-v0.9-onnx.tar --title "modelos pixely-v0.9" --latest=false
```

Depois:
1. Atualize `MODELOS_TAG`/`MODELOS_ARQ` no `Makefile` e o sha256 em `internal/models/MANIFESTO`.
2. Gere goldens novos se o comportamento mudar de propósito (gerador: `python -m pixely.gerador.onnx_ref`).
   Se só o gerador mudou, mantenha `critico.onnx` e `categoria.onnx` do pacote anterior: a reexportação não sai
   byte a byte igual (o hash muda) e não há o que ganhar.
3. Rode `make modelos test`.
4. Corte uma tag `vX.Y.Z` do binário.

## Datasets e pesos

Imagens e checkpoints não vão para o git. Para publicar um dataset novo:
1. Gere o `.tar` com os documentos, o `metadata.csv.gz` e `images/`.
2. Publique numa Release `dataset-vN`.
3. Registre a URL e o sha256 em `datasets/MANIFESTO.json`.

Releases de modelos, datasets e pesos saem com `--latest=false`: a marca "Latest" fica com o binário (`vX.Y.Z`).
O `install.sh --binario` (e `--so-binario`) procura a última tag `v*`, então não quebra se a marca for parar em outra Release.

O `python -m pixely.dataset.baixar vN` baixa e confere.
