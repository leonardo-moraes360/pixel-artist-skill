# Proposta (pendente de aprovação): textura procedural com `tools/textura.py`

**Status:** pendente. Nada foi aplicado ao `SKILL.md`. A ferramenta já está em `tools/textura.py`, documentada no
`tools/README.md`.
**Origem:** F. Cunha, *Procedural texturing for pixel art* (TU Delft, 2025), algoritmo de arranjo de elementos com
código MIT (`franciscunha/pixel-art-texturing`), reimplementado em numpy, scipy e Pillow, com fluxo automático e cor
pela rampa acrescentados.

## Evidência
- Fraquezas relatadas pelos subagentes nos lotes votados: "hera em diagonais regulares bem visíveis" (tile de muro,
  lote misto); "a textura domina o valor" (urso); "massa de pelo sem fios" (cavalo); textura de pelo "mais limpa e
  regular que a da referência" (raposa). Cada subagente reescreve a textura do zero, com resultado variável.
- A §6 já pede linhas de fluxo, aglomerados de 2–5 px que seguem a forma e nenhuma cor fora da rampa, mas não dá um
  meio de fazer isso de forma consistente.
- No teste da ferramenta: a casca de um tronco e as escamas de um peixe ficaram com **zero cor nova**. As escamas seguem
  o eixo do corpo em padrão de tijolo, e as mechas do lobo ficaram contidas na máscara do corpo.

## Regra proposta
**95 (§6, Sombreamento e técnicas, depois de "Dithering com moderação").** Textura de material repetitivo (casca, escama,
pena, telha, pelo, folhagem, pedra) é feita por **arranjo de elementos**, nunca pixel a pixel aleatório. Desenhe um
elemento pequeno (2–5 px) que represente o traço do material, apontando para a direita (e, se o material pedir, uma
variante diagonal). Depois aplique com `tools/textura.py` sobre a peça já sombreada:
- **orientação:** as linhas de fluxo da passada 1 (`--fluxo traços.json`) ou `--fluxo-auto contorno` (segue a forma:
  escama, pena, telha) ou `--fluxo-auto eixo` (casca, pelo comprido);
- **posição:** `aleatoria` para material natural e `empacotada` (tijolo) para padrão regular;
- **cor:** `--cor escuro` (próximo tom mais escuro da rampa do material). A ferramenta não cria cor nova;
- **densidade:** comece em 0,6–0,9; em peça pequena (< 10 px no menor lado) ou em `chibi`, use 0,3–0,5 ou não texturize.
A textura vem **depois** do valor pela forma e **não** muda o valor médio da massa (regra 90, proposta de anatomia). Sem
Python, faça o mesmo à mão: elementos repetidos, orientados pelo fluxo e coloridos com o tom vizinho da rampa.

**96 (§10, ferramentas).** Acrescentar `textura.py` à lista, com o uso do `tools/README.md`.

## Como medir
No próximo lote de voto cego, os mesmos briefs de material texturizado (árvore, peixe, telhado, animal de pelo) feitos
com e sem a regra 95, comparados em pares. A regra fica se a versão com textura vencer na maioria.
