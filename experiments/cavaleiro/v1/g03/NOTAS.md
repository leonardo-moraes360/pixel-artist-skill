# g03: cavaleiro sentado sob a árvore

## Parâmetros resolvidos

`modo=realista · detalhe=médio · res=média (cabeça 8 px, 56 px em pé / 36 px sentado) · tipo=2D side-view (cena estática, 256×160) · paleta=mestre própria (54 cores) · luz=alto-esquerda`

## Suposições (o usuário não respondeu perguntas)

- Não há guia de estilo de projeto, então usei os padrões da skill: realista, detalhamento médio e resolução média.
- O pedido é uma cena estática (ilustração), não um sprite animado. Por isso não há direções, animações, `.aseprite` nem camada `bones`. A anatomia foi conferida por código (ver abaixo).
- Canvas de 256×160 (16:10), side-view. O cavaleiro olha para a direita, de costas apoiadas no tronco, com o joelho da frente dobrado e o antebraço sobre ele. A outra perna fica esticada e a espada está fincada no chão ao lado.
- Elmo aberto com a viseira levantada, para o rosto ficar legível. Tabardo vermelho como ponto de foco: é a maior saturação da cena junto com as flores.
- Interpretei os planos assim: no primeiro plano, grama esmeralda e flores grandes; no plano médio, a árvore e o cavaleiro; ao fundo, o caminho até a vila no pé da colina e o castelo no topo, com estrada em zigue-zague e bandeira. Os planos distantes são mais frios e menos saturados.

## Paleta (54 cores)

| Material | Cores |
| --- | --- |
| Céu / nuvens | `#3f73b8 #5f93d2 #93bde6 #eaf1f8 #bfd1e6` |
| Colinas | `#8db4b0` (distante) `#7fa892 #62907d #4a7468` |
| Castelo | `#c3c6d0 #9a9fb0 #71768c #4a4d63`, telhado `#6c5470` |
| Vila | parede `#e0d2b2 #b3a68e`, telhado `#a8523e #7f3f37` |
| Caminho | `#dcc391 #bb9b6c #8c6e4e` |
| Grama esmeralda | `#52a37e` (campo distante) `#7ee3a2 #38c172 #1f9a5a #127048 #0b4a36` |
| Casca | `#9c6c45 #644330 #452d22` |
| Folhas | `#b3d662 #76b043 #4a8230 #2d5628` |
| Aço | `#f4f6fa` (só especular) `#c6cdd9 #919bad #5e667a #373c4e` |
| Tabardo | `#e25b4c #b2363b #76223a` |
| Pele / couro | `#f0c29b #c98b69` / `#8b5b3b #5c392a` |
| Flores | `#ec4a5c #f7d84b #f5f2e4 #9b5bd2 #f28cc2 #f39b3b #5a8cea` |
| Contorno | `#241c2c` |

## Checks da skill (rodados por `gerar_cena.py`, saída em `checks.json`)

| Check | Resultado |
| --- | --- |
| Paleta: pixels fora da paleta mestre | 0 ✔ |
| Semitransparência | 0 (PNG RGB, sem alfa) ✔ |
| Silhueta do cavaleiro: buracos | 0 ✔ (eram 3 na 1ª passada; preenchidos com contorno) |
| Linhas: cantos em L no contorno externo | 0 / 203 px = 0% ✔ (eram 4,85%; corrigido preenchendo cantos côncavos) |
| Valor: pares de materiais adjacentes com ΔY ≥ 12 | 22/22 ✔ (menor: tabardo/grama `#127048` 12,3). Na 1ª passada 4 pares falhavam: cinto/tabardo, tabardo/casca e telhado/colina foram corrigidos escurecendo cinto, casca e telhado; o 4º par (grama perto/longe) estava medido errado: no desenho o campo distante encosta em `g2`, não em `g1` |
| Menor degrau por rampa (ΔY) | aço 41,3 · tabardo 29,8 · casca 23,8 · folhas 35,4 · grama 26,5 · castelo 38,8 · caminho 37,6 · pele 49,6 (sem referência para comparar) |
| Anatomia (cânone 7 cabeças) | cabeça 8 px; topo→base da pelve = 4,0 cabeças; linha dos olhos y=100 (esperado 100); fossa do pescoço y=105 (esperado 106,7, desvio de 1,7 px, acima da tolerância de 1 px; aceitei porque o gorjal tampa o pescoço); coxa 16,4 px (esperado 16) |
| Painel cor / silhueta preta / cinza | `painel_x4.png`; cena inteira em cinza: `cena_cinza_x2.png` |

## Arquivos

- `cena.png`: 256×160, resolução nativa
- `cena_x4.png`: 1024×640, ampliado por nearest neighbor
- `gerar_cena.py`: script gerador (seed fixa, reproduzível com `pixely/.venv/bin/python -I gerar_cena.py`)
- `checks.json`, `painel_x4.png`, `cena_cinza_x2.png`: verificação

## Limitações / não feito

- Sem `.aseprite` com camadas, camada `bones`, normal maps nem animação: é uma cena estática.
- A copa e a grama usam textura procedural com seed fixa. Na copa aparece uma faixa escura onde os aglomerados se encontram, que eu não retoquei à mão.
- O cavaleiro sentado tem 36 px de altura, pequeno em relação à árvore. Ainda se lê a 100%, mas detalhes como olho e viseira ocupam 1 px.
- Os dois braços não aparecem: o de trás fica escondido pelo tronco do corpo, o que é aceitável em side-view.
- Nada foi registrado em `docs/arte/skill-feedback.jsonl` (seção 9), porque a instrução foi escrever só nesta pasta e ainda não há feedback do usuário.
