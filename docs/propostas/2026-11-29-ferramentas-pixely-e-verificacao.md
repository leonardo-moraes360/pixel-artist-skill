# Proposta (pendente de aprovação): ferramentas da skill, pixely como verificador e lições da rodada 13

**Status:** itens 11–18 aprovados e aplicados em 2026-11-29 (plugin 0.2.0: `SKILL.md`, `tools/`, `pixely/pixely/export.py`). Item 19 segue como pesquisa.
**Origem:** dataset pixely v2 e modelo v0.2 (PR #3, Release `pixely-v0.2`), rodada 13 da raposa (PR #4,
`experiments/replicacao/raposa/skill-feedback.jsonl`, caso 13) e revisão do plugin em 2026-11-29.
**Relação com a proposta anterior:** complementa `2026-11-29-ml-local-e-medicao.md` (10 itens, ainda pendente). As rodadas
12 e 13 reforçam aquela proposta; nada nelas a contradiz. Os itens abaixo continuam a numeração dela (11 em diante).

## A. Defeitos do plugin (corrigem resultado errado; não mudam regra de estilo)

### 11. Recorte fixo da raposa nas ferramentas
`tools/zoom.py`, `tools/overlay.py`, `tools/disc.py` e `tools/extract.py` usam o recorte do experimento da raposa como
constante (`OX, OY = 57, 30` e `box=(57, 30, 193, 234)`). Com outro personagem ou outro canvas, as ferramentas medem a
área errada **sem erro aparente**.

Proposta:
- recorte padrão = bbox da silhueta (canal alfa) de cada imagem; `--crop x0,y0,x1,y1` só quando o usuário quiser fixar;
- coordenadas de caixa relativas ao bbox, e o script imprime o recorte que usou;
- os marcos do `extract.py` (olhos, nariz, boca, botas), hoje calibrados para a raposa, passam a vir de um arquivo de
  âncoras do personagem; sem esse arquivo, o script avisa e não mede marcos.

### 12. A skill não cita as próprias ferramentas
O plugin distribui `tools/`, mas o `SKILL.md` não menciona nenhuma. Proposta de texto para a §8 (ou §10 da proposta anterior):

> Quando houver Python com numpy, scipy e Pillow, meça em vez de estimar com as ferramentas em `tools/`: `extract.py`
> (ficha da referência por código), `zoom.py` (ampliação lado a lado), `overlay.py` (borda de um material, IoU e chamfer),
> `disc.py` (distância de estilo até uma referência). Sem Python, siga as mesmas verificações a olho e declare isso.

## B. pixely como segundo verificador

### 13. Distribuir o pixely para quem instala a skill
Hoje o pixely está em `pixely/` na raiz do repositório, fora do plugin: quem instala a skill não o tem. A Release
`pixely-v0.2` já tem o zip dos pesos + `.sha256`.

Proposta:
- incluir no pacote da Release (`pixely/pixely/export.py`) os scripts de inferência (`predict.py`, `train.py`,
  `corrupt.py`; o `predict.py` importa do `train.py`), para o zip funcionar sozinho;
- a skill instrui: baixar o zip da Release, **conferir o SHA256**, rodar `python3 -I predict.py sprite.png --run <pasta>`;
  `torch.load` com `weights_only=True` (já é o padrão do código);
- sem pixely disponível, a skill segue com o discriminador de referência e a inspeção visual, e declara isso.

### 14. Como ler a saída do pixely (regra para a §8)
Evidência (MODEL_CARD v0.2, teste avaliado uma vez): crítico 0,858, F1 de flat 0,78, pillow 0,86, bandas 0,79. Mas, na
raposa, o pixely dá à **própria referência** pillow 0,33 e classifica o chibi como `hiper_realista` (0,78).

Proposta:
- usar o crítico de forma **relativa**: aceitar a versão nova se o defeito mais provável for `limpo` **ou** se nenhum
  defeito subir mais que 10% em relação à versão anterior e à referência; nunca reprovar por limite fixo;
- não usar a cabeça de `modo` como juiz (`hiper_realista` tem F1 0,46); a categoria serve só como indício;
- combinar com a regra 9 da proposta anterior (dois verificadores): exploit pego por um deles reprova a mudança.

## C. Lições da rodada 13

### 15. Sombreamento por distribuição de tons: excluir a área de detalhes desenhados (§6)
Na raposa, a mancha escura no topo da cabeça vinha do histograma local de tons: os tons escuros de pálpebras e
sobrancelhas da referência entravam na cota do pelo, e os olhos ainda eram desenhados por cima. Excluir as áreas de olhos e
nariz do histograma levou o erro da cabeça de 16,4 para 15,0 (média 12,9 → 12,6), sem regressão nos dois verificadores.

Texto proposto:
> Ao copiar a proporção de tons da referência para uma peça, exclua da contagem as áreas que viram detalhe desenhado
> (olhos, boca, marcas). Senão a cota escura do detalhe é gasta no material e aparece como mancha.

### 16. Medir as regiões vizinhas ao corrigir uma região (§8.3)
A regra atual ("ataque a pior região a cada rodada") aprovaria a primeira tentativa da rodada 13: o erro do topo da cabeça
caiu de 15,8 para 10,9, mas a mancha migrou para entre os olhos (erro 3,6 → 8,0).

Texto proposto:
> Ao atacar uma região, meça também as vizinhas e a peça inteira antes e depois. Num sombreamento que conserva a proporção
> de tons, o defeito costuma migrar em vez de sumir.

### 17. Duplicidades de contorno como razão da referência (§8.4)
O check atual pede "≤ 2% (ou ≤ a taxa da referência)". A v13 tem 794 cantos em L contra 696 da referência (+14%), e o
check não mostra isso. Proposta: o painel de checks imprime a razão `gerado / referência` e a regra passa a ser ≤ 1,0× a
referência quando houver referência; 2% só sem referência.

## D. Licença (§4)

### 18. Referência visível não é dado de treino
A §4 já proíbe reproduzir personagens protegidos. Falta separar **referência** de **dado**: imagens só "visíveis" (Pinterest,
repostagens) não podem virar dataset, ajuste de modelo ou asset distribuído. Para dataset, só fontes com licença por item
(CC0, CC BY, CC BY-SA, OGA-BY, GPL), com atribuição registrada; NC e ND não entram. Foi a regra aplicada no pixely v2
(`datasets/v2/DATASHEET.md`).

## E. Lacuna que pede pesquisa antes de virar regra

### 19. Anatomia de animais e antropomórficos
A §3 só cobre o cânone humano (7,5 cabeças). O pixely v2 já distingue `animal` e `antropomorfico` (F1 0,71 e 0,89 no
teste), e a raposa é antropomórfica, mas a skill não diz como construir focinho, orelhas, pernas digitígradas ou cauda como
contrapeso. **Não proposto como texto agora:** regras de anatomia precisam de fonte (como o cânone humano teve). Próximo passo
sugerido: pesquisa com fontes de anatomia comparada e de design de criaturas, e uma proposta própria.

## Evidência e arquivos
- `treino/MODEL_CARD.md` (v0.2), `datasets/v2/DATASHEET.md`, Release `pixely-v0.2`.
- `experiments/replicacao/raposa/skill-feedback.jsonl` (caso 13), `experiments/replicacao/raposa/README.md`.
- `plugins/pixel-artist/skills/pixel-artist/tools/*.py` (constantes de recorte).

## Ordem sugerida
1. Itens 11 e 12 (defeito do plugin; sem mudança de regra de estilo).
2. Itens 13 e 14 (pixely para quem instala a skill).
3. Itens 15–18 (texto da skill).
4. Item 19 (pesquisa, depois proposta própria).
5. SkillOpt quando houver 20+ casos (hoje: 13).
