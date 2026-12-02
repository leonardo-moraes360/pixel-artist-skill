# Desempenho da síntese 3D

Medições de [docs/notas/2026-12-02-sintese3d-desempenho.md](../../docs/notas/2026-12-02-sintese3d-desempenho.md).

- `amostra.json`: 13 entradas do catálogo, 12 personagens de todos os tipos de opção (39 trabalhos em 3 alturas).
- `banco.json`: 32 entradas de 13 modelos sorteados (semente 7), grupos inteiros (96 trabalhos).
- `medir.sh`: roda um lote num catálogo e imprime o tempo de parede.
- `cmp_lote.py`: compara dois lotes sprite a sprite (alfa, aceite, luminância interna e da borda, saturação, cores).

A versão antiga dos scripts sai do git: `for f in render pixelizar montar lote; do git show 91e2c92b:treino/pixely/sintese3d/$f.py > antigo/$f.py; done`.
