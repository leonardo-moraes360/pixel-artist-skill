# Cavaleiro sentado sob a árvore (g05)

`modo=realista · detalhe=médio · res=média (cavaleiro ≈ 60 px em pé, cabeça 8 px; sentado 35 px de altura) · tipo=2D side-view (cena com 3 planos) · paleta=mestre própria (60 cores, 59 usadas) · luz=alto à esquerda · cena 240×160`

## Suposições (o usuário não respondeu a perguntas)
- Não há guia de estilo de projeto para esta cena, então usei os padrões da skill: realista, médio, resolução média, 2D.
- É uma ilustração/cena, não um sprite animado. Por isso não fiz direções, animações nem `.aseprite` com `bones`. A pose foi construída por segmentos (capsules) nas posições do cânone, gerada direto em Python.
- O cavaleiro está sem elmo para que o rosto apareça. O elmo com pluma fica na grama ao lado dele e a espada está encostada no tronco. Esses dois objetos foram acréscimos meus.
- Tabardo carmesim com cinto e ouro: é o ponto de saturação alta da cena, o foco. O castelo, a colina e a vila ficam dessaturados e frios.
- Ordem dos planos: o campo florido fica em primeiro plano (faixa inferior); a árvore e o cavaleiro ficam no plano médio, à esquerda; o caminho sai do campo e vai até a vila no pé da colina, e o castelo fortificado (muralha com ameias, 4 torres e torre de menagem com bandeira) fica no topo.

## Paleta mestre (60)
outline #1c1a2b
céu: #5b8fd1 #77a8e0 #98c2ec #bcdaf2 · nuvem #f4f7fb #c9d6e8
distante: farhill #8fb2b4 · colina #93b88f #76a07a #5c8468
castelo: #c3c6cf #9a9eab #6f7385 slate #55607a · bandeira #b8434a
vila: parede #e6d8b8 #b9a98f · telhado #b0614a #874838 · janela #3b3a4e
caminho: #e3cc96 #c7a96f #9b7f50
grama esmeralda: far #4fb07e · #5fd18f #2fa866 #1f7f52 #145c40
casca: #9a7452 #74533a #523927 #38261d · folha: #8cc152 #5e9a3c #3f7432 #2a5229
aço: #f2f5fa #c4ccd8 #8f9aae #5f6880 #3d4359
pele: #f0c39c (sem uso) #d39a72 #a86c50 · cabelo #5a3a26 #3a2519
tabardo: #d8454c #b02c3c #741d30 · ouro #f3d36b #c79a3a · couro #7a4a2e
flores: #e8414f #f6d743 #f7f3ea #9a6ad8 #f08cc0 #f39a3a #5aa7f0

## Checks (gerados por `gerar_cena.py` e salvos em `checks.json`)
| Check | Resultado |
| --- | --- |
| Paleta: cores fora da paleta mestre | 0 (PNG indexado `P`, 59 de 60 cores usadas) |
| Pixels semitransparentes | 0 |
| Buracos na silhueta do cavaleiro | 0. Eram 20 px no vão entre braço, coxa e tronco, preenchidos com tabardo em sombra. |
| Cantos em L na borda da silhueta | 0 % (meta ≤ 2 %). Eram 3,1 % antes da limpeza de doubles. |
| Menor degrau por rampa (luminância) | aço 36,3 · esmeralda 25,9 · casca 20,1 · folha 27,3 · tabardo 28,1 · pele 37,5 |
| Δ luminância entre bases adjacentes ≥ 12 | aço/grama 28,7 · aço/casca 63 · aço/tabardo 67,7 · pele/aço 13,5 · pele/cabelo 101 · pedra/colina 15,2 · caminho/grama 47 · **casca/grama-sombra 3,1 FALHA** · **tabardo/grama-sombra 7,9 FALHA** |
| Anatomia (cânone) | cabeça 8 px (topo 84, queixo 92), olhos na metade (y 88), fossa do pescoço y 95 (1,4 cab.), base da pelve y 116 (4,0 cab. do topo), coxa 14 px (perna dobrada em escorço), canela 11 px |

Painéis: `painel_cavaleiro_x6.png` (cor / silhueta preta / cinza) e `cena_cinza_x3.png`.

## Pendências e limites
- Há dois pares de cores com valor próximo. A base do tronco e a grama em sombra se separam pela matiz e pelo contorno `bark_dk`. Tabardo e grama em sombra nunca se tocam, porque há contorno entre eles. Mesmo assim, as duas comparações de bases ficam abaixo de 12. Para corrigir de verdade, é preciso clarear `em_sh` ou escurecer o tabardo, e as duas mudanças afetam outras áreas. Isso precisa de aprovação.
- Com 8 px de cabeça, o rosto de perfil se resume a olho, nariz e boca, e o cabelo lê um pouco como touca.
- O cavaleiro ocupa uma parte pequena da cena (45×35 px). Se ele for o foco principal, vale uma versão com a cena em 160×120 ou com o cavaleiro em resolução alta.
- Não registrei a rodada em `docs/arte/skill-feedback.jsonl` (seção 9), porque a instrução era não alterar o repositório fora desta pasta.
