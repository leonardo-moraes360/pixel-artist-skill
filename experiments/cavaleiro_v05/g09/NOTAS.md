# NOTAS: g09 (skill pixel-artist 0.5.0)

## Parâmetros resolvidos
`modo=realista · detalhe=alto · res=cena 320×180 (cavaleiro: cabeça 10,4 px, em pé equivaleria a ~73 px; sentado ocupa ~51 px) · tipo=cena (4 planos: frente florida / árvore + cavaleiro / prado e lavouras / colina, vila e castelo) · paleta=mestre própria, 62 cores (sem guia de estilo no projeto) · luz=baixa, da DIREITA, sob nuvens de tempestade · criatividade=alta (variados: enquadramento, ponto de vista, luz, clima de paleta, escala, padrões quebrados, detalhe narrativo; roteiro.py --seed 209)`

Suposições: não há guia de estilo nem referência. Por isso modo, detalhamento e paleta seguem os padrões da skill para `tipo=cena`. A ferramenta é código (Python + Pillow), não Aseprite.

## Roteiro escolhido: 3 (de 4)
Antes da chuva, com câmera alta, diagonal forte, paleta vermelho × verde com verde dominante e personagem médio. O caminho entra pela lateral direita. O porquê está em `roteiros.md`: melhor leitura em cinza (céu escuro × chão iluminado), ponto focal na diagonal, cabeça de 10 px legível e maior distância da composição-padrão.

## Padrões quebrados (§6)
1. **Caminho entrando pela lateral** (o padrão sorteado): ele sai da borda direita por trás do tronco, estreita até a vila e sobe fino até o portão do castelo.
2. **Luz vindo da direita**, baixa, e não do alto à esquerda. As faces claras das torres, casas, copa e armadura estão do lado direito, e as sombras projetadas vão longas para a esquerda.
3. **Árvore (massa principal) do lado direito**, não emoldurando a esquerda.
4. Também quebrados: o personagem está virado para a esquerda (olha para o castelo), e o horizonte está alto, por volta de 37% da altura, fora do meio.

## Detalhe narrativo
Um **cabrito fugido da vila** mordisca a **pluma vermelha do elmo** que o cavaleiro tirou e largou na grama. A cena conta que ele veio pelo caminho e está parado há tempo bastante para um bicho da vila chegar perto. O que vem depois fica sugerido: a chuva que se forma e o dono do cabrito que vai aparecer. O detalhe lê no tamanho nativo (pelo claro sobre a grama, ΔL 14,8) e é menor e menos contrastado que o cavaleiro.

## Paleta (62 cores, todas da paleta mestre; 0 fora dela)
| Rampa | Cores |
| --- | --- |
| céu de tempestade | S0 #1e2233, S1 #2c3247, S2 #3f475e, S3 #5a6478, S4 #7f8b98, S5 #c9c3a6 (brecha de sol) |
| fundo (serra, colina, castelo, vila) | F0 #56637a; H2 #46566a, H0 #4f6270, H1 #5f767a; C0 #4a5266, C1 #646e80, C2 #808a92; V0 #717a84, V1 #939690; R0 #6e4e58, R1 #96605c |
| lavouras e prado distante | D0 #8c9670, D1 #a8a678, Fa0 #5d8574, Fa1 #79a184 |
| prado do meio | M0 #2f6f5a, M1 #3f8f63, M2 #62ab73 |
| grama esmeralda | E0 #0d3b35, E1 #146448, E2 #1d8c57, E3 #34b56a, E4 #7ad67e |
| copa | E0, T1 #1f5a44, T2 #2f7a4c, T3 #4f9e52, T4 #8cc35a |
| casca, couro, cabelo | B0 #2a2228, B1 #4a3a36, B2 #6e5640, B3 #98805a |
| caminho | P0 #8a6f4f, P1 #b6976a, P2 #dcc28c, Pf #b9ae8e (distante) |
| aço e contorno | A0 #1c2030 (contorno), A1 #3c4458, A2 #68748a, A3 #a4aebc, A4 #e8eef0 (especular pontual) |
| vermelho (tabardo, pluma, papoulas) | Rd0 #4a1424, Rd1 #8a1f2c, Rd2 #c8323a, Rd3 #ef6a4a |
| pele | K0 #8a4a3a, K1 #c07a5a, K2 #e8b08a |
| cabrito | B2, G1 #d6c6a6, G2 #f0e6cc |
| flores | Y0 #c88a28, Y1 #f2c53a, Wf #f4f0e0, Vi0 #6a3a8a, Vi1 #a46ad0, Bl #5a8ae0, Pk #f08ab0 (+ Rd2/Rd3) |

## Como foi construído (resumo do `gerar_cena.py`)
- **Céu:** ruído suave quantizado na rampa S, com dithering só nas divisas entre tons. Na altura do horizonte as nuvens perdem contraste. A brecha de sol à direita usa S5.
- **Fundo:** a serra tem 1 tom. A colina tem a encosta direita na luz e a esquerda na sombra, com grupos de copas e sebes de 1 tom. O castelo tem muralha com ameias, 4 torres, seteiras, portão e bandeira, com luz à direita. A vila tem 11 casas de telhado de duas águas e uma igreja. Tudo com sombra de contato.
- **Chão:** lavouras em faixas com sulcos e sebes → prado do meio → grama esmeralda. A rampa é escolhida pela profundidade, com dithering ordenado só na faixa de transição. Dentro de cada rampa, os tons clareiam de forma contínua com a distância (névoa em gradiente). Os tufos crescem com a proximidade: 1 px longe, 2 no meio, 3 perto, 4 na borda de baixo. As flores repetem o mesmo motivo cada vez menor (1 px → 2 px → cruz de 5 → cruz de 7).
- **Continuidade entre planos:** o caminho estreita da borda direita (~32 px) até 1 px no portão do castelo. A fileira de árvores isoladas diminui com a distância (r 4 → 2), e as flores e tufos repetidos em escala decrescente fazem o mesmo papel.
- **Árvore:** tronco com sombreamento cilíndrico (luz da direita), sulcos de casca e oclusão da copa no alto. A copa é uma união de lóbulos com normal de esfera e aglomerados de folhas de 3–5 tons, com buracos de céu e folhas soltas.
- **Sombras projetadas para a esquerda:** a do tronco é longa e se desfaz em dithering na ponta. A do cavaleiro, a do elmo e a do cabrito ficam no tom da rampa do chão. A copa projeta manchas no canto inferior esquerdo, que fazem de moldura escura. Há oclusão de contato onde o corpo, o tronco e as casas tocam o chão.
- **Cavaleiro:** ossos primeiro (`J`), depois peças (cápsulas, elipses e polígonos) em ordem de profundidade. Cada peça é sombreada por um campo contínuo: profundidade até a borda → normal → luz. Esse campo é quantizado na rampa do material com uma distribuição fixa de tons. Peças com menos de 6 px de largura levam 2 tons. O contorno é seletivo: na borda voltada para a luz, o tom mais escuro do próprio material; na borda de sombra e na de baixo, A0. Peças do mesmo material sobrepostas ganham contorno interno. Uma limpeza remove doubles, buracos de 1–3 px e órfãos.

## Checks da skill
**Paleta e entrega** (`checks.py` → `checks.json`)
- 62 cores distintas, todas na paleta mestre (≤ 64).
- PNG em RGB, opaco, com 0 pixels semitransparentes.
- `cena_x4.png` é ampliado 4× por nearest.

**`planos.py --perfil`** (saídas em `planos.txt`)
- Fundo = colina + castelo, caixa `40,10,180,66`; frente = linhas `150,180`; foco = cavaleiro, caixa `205,104,262,160`.
  - Razões fundo/frente: contraste **0,48** (faixa 0,3–0,5) ✔, saturação **0,27** (≤ 0,6) ✔, detalhe **0,33** (faixa 0,25–0,5) ✔.
  - Contraste do foco 19,9 ≥ fundo 9,5 ✔.
- Perfil (12 faixas, de cima para baixo): 0,312 · 0,290 · 0,299 · 0,359 · 0,461 · 0,524 · 0,682 · 0,593 · 0,774 · 0,688 · 0,709 · 0,705.
  - **Salto máximo 0,38 log2** (≤ 0,6) ✔, entre as faixas 7 e 8.
  - O perfil cresce de forma aproximadamente monotônica, com dois pequenos recuos: a faixa 7, prado do meio mais liso que a faixa do caminho, e a faixa 9.
- Caixa larga `0,8,200,66`, que inclui o céu de nuvens: contraste 0,57 ✘ (saturação 0,28 e detalhe 0,30 passam).
- Caixa padrão da ferramenta (20–45% da altura, que pega a copa): contraste 0,66 ✘ e detalhe 0,60 ✘. A própria ferramenta pede para passar a caixa certa nesse caso.

**Pose pelos ossos** (`ossos_x4.png`: ossos em ciano, juntas em magenta, apoios em amarelo; números em `ossos.json`)
- **Linha de ação:** pelve(245,146) → meio da coluna(248,133) → fossa(245,120) → topo da cabeça(244,106). É uma curva em C com as costas contra o tronco e a cabeça inclinada para o castelo ✔.
- **Ângulos:**
  - joelho dobrado (para cima) **69,4°** e joelho da perna deitada **119,6°**, ambos na faixa de 60–120° ✔;
  - cotovelo apoiado no joelho **81,9°**;
  - cotovelo do braço de apoio 135,5°;
  - quadris 45° e 147,5°.
  - Nenhum membro está reto e paralelo a outro ✔.
- **Apoios:** pelve, os dois pés e a mão direita encostam no chão; nos quatro, o pixel logo abaixo é o tom de contato E0. As costas tocam o tronco em 26/26 linhas ✔.
- **Cânone** (cabeça 10,4 px):
  - topo→fossa 14,3 (alvo 13,8) ✔;
  - ombros 18,2 (2 cab = 20,8 → ~0,85× em 3/4) ✔;
  - coxa e canela da perna dobrada 20,6 (2 cab) ✔;
  - braço 12,3–12,8 (1,5 cab = 15,6, em escorço);
  - perna deitada 17,5/16,4: aponta para a câmera, então encurta (escorço) ✔;
  - topo→pelve **40,3 px contra alvo de 41,6**: −1,3 px, um pouco fora de ±1 px. É a projeção vertical do tronco reclinado contra a árvore.
- **Escorço e assimetria:** cada perna e cada braço está numa pose diferente; a perna deitada fica na frente e cobre a de trás.

**Silhueta e linhas** (`painel_x4.png`: cor / silhueta preta / cinza; `cena_cinza_x2.png`)
- A silhueta do cavaleiro sentado lê toda em preto.
- Cantos em L na borda: **0,7%** (≤ 2%) ✔.
- Nenhuma cor cobre mais de 21% da silhueta (≤ 40%) ✔.
- Há 9 px de fundo cercados pela silhueta. É espaço negativo intencional entre o braço de apoio e o tronco, não buraco de 1 px.

**Valor**
- ΔL das bases de materiais adjacentes:
  - aço × tabardo 25,3 ✔;
  - pele × cabelo 31,9 ✔;
  - aço × grama 19,2 ✔;
  - cabrito × grama 14,8 ✔;
  - aço (A2) × casca (B2) 10,1 ✘, compensado pelo meio-tom A3 claro contra o tronco escuro;
  - tabardo × grama 6,1 ✘, separados pelo contorno A0 na borda de baixo.

**Pixels isolados**
- No céu e no fundo liso, só detalhes intencionais: 10 seteiras, bandeira e janela da igreja. Sem chuvisco.
- No cavaleiro, 58: brilhos especulares A4, olhos, sobrancelhas, boca, brasão e trocas de cor do contorno seletivo.

**Crítico pixely v0.2** (`pixely.txt`)
- Em cena opaca, só a classe `reamostrado` vale: 0,013, perto de 0, ou seja, parece pixel art ✔.
- Não há versão anterior para leitura relativa.

## O que não consegui ou ficou abaixo do alvo
- O contraste do fundo só passa com a caixa colina + castelo. Com o céu de tempestade na caixa, a razão vai a 0,57. É o preço do conceito "céu escuro × chão iluminado".
- A névoa no chão é contínua dentro de cada rampa (clareamento com a distância), mas a troca entre as 3 rampas (distante, meio, esmeralda) é por dithering numa faixa, não uma mistura pixel a pixel com a cor do céu. A faixa de transição perto de y≈90 ainda aparece como uma linha pontilhada.
- topo→pelve fica 1,3 px abaixo do cânone. O rosto em 3/4 tem só olhos, sobrancelha, nariz e boca de 1 px.
- A brecha de sol (S5) é uma mancha clara grande e um pouco chapada.
- Sem `.aseprite` nem camadas separadas: a entrega é PNG, mais a camada de ossos como overlay (`ossos_x4.png`).
- Sem log em `docs/arte/skill-feedback.jsonl`: está fora da pasta autorizada.

## Arquivos
`gerar_cena.py` (gerador: cena, miniaturas, ossos, painel) · `checks.py` · `roteiros.md` · `roteiro_saida.txt` · `miniaturas.png` · `cena.png` (320×180) · `cena_x4.png` · `ossos_x4.png` · `ossos.json` · `painel_x4.png` · `cena_cinza_x2.png` · `planos.txt` · `checks.json` · `pixely.txt` · `_fig_mask.npy` (máscara do cavaleiro, usada por `checks.py`)
