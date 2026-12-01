# g07: cavaleiro descansando sob a árvore

## Parâmetros resolvidos

`modo=realista · detalhe=médio · res=média (cavaleiro de 60 px em pé, cabeça 8 px; sentado ocupa ~37 px) · tipo=2D vista lateral (cena) · paleta=mestre própria (60 cores, 58 usadas) · luz=alto à esquerda · cena 256×144`

## Suposições

- O pedido não define modo, detalhe nem resolução, e o repositório não tem guia de estilo para cenas. Usei os padrões da skill: realista, médio, média. A cena fica em 256×144 (16:9) para o cavaleiro caber em resolução média com o cenário em volta.
- Cavaleiro de perfil, olhando para a direita (para o caminho e o castelo), sentado com as costas apoiadas no tronco. A perna próxima está dobrada com o joelho para cima e a mão em cima dele; a perna distante está estendida.
- Ele está sem elmo para o rosto ficar legível. O elmo (com plumagem vermelha) está na grama ao lado, e a espada está fincada no chão à direita. Por cima do peitoral usa um tabardo vermelho, que também serve de ponto de cor.
- Planos: o campo florido fica no primeiro plano (y ≥ 118). A árvore e o cavaleiro ficam no segundo plano. Ao fundo vêm o caminho, que sai da frente e afina até a vila, a vila no pé da colina e o castelo no topo, com torres, menagem, ameias e muralhas descendo a encosta. Os planos distantes são menos saturados e mais frios.
- Não fiz camadas `.aseprite`, `bones`, animação nem normal maps, porque o pedido é uma ilustração estática e os entregáveis foram definidos como PNG.

## Paleta (60 cores)

| Grupo | Cores |
| --- | --- |
| Céu | `#d8eef2 #b4dcea #8cc4e2 #f2f8f6 #c6dde6` |
| Colinas distantes | `#a9c7b4 #7aa492 #648f82 #4f776e` |
| Castelo | `#d0d4d6 #a8aeb6 #7c8592 #586070 #5c6c96 #46527a #c4443e` |
| Vila | `#e2d4b0 #b4a486 #b85a40 #8a3f33` |
| Caminho | `#e6d29c #c8aa72 #9e8054` |
| Grama esmeralda | `#6ee0a0 #34b878 #22965e #16744a #0e5238` |
| Árvore | `#927052 #6e4f37 #4c3528 #33231c` / `#7ccc5e #46a04a #2e7a42 #1c5434` |
| Armadura | `#f6fafc #cad4de #9eabbd #68758c #434c62` |
| Tabardo | `#d65e4c #a83c3c #76283a` |
| Pele e cabelo | `#f2cca4 #c48a68 #a8705a #5c3a2a #80543a` |
| Dourado e couro | `#e4b444 #a27a2a #7a5034` |
| Contorno | `#261c26` |
| Flores | `#e44a4a #f6d44c #f8f4ea #9c5cd4 #f28cb6 #f2943e #5c8ce4` |

## Checks (rodados por código em `gerar_cena.py`, saída em `checks.json`)

| Check | Resultado | Status |
| --- | --- | --- |
| Paleta | 58 cores usadas, 0 fora da paleta mestre | ok |
| Semitransparência | PNG em modo RGB, sem canal alfa | ok |
| Silhueta: buracos | 40 px cercados. É o vão entre a perna dobrada, a perna estendida e o assento, por onde aparece a grama, ou seja, espaço negativo da pose e não falha de preenchimento. A silhueta preta lê bem como alguém sentado (`painel.png`). | ok, com ressalva |
| Linhas: cantos em L na borda da silhueta | 0 doubles. Os 6 cantos em L que a contagem bruta acha (3,4%) são todos cantos convexos de 90° em pés, ombro e mão, e excluí esses da contagem. | ok |
| Valor entre materiais adjacentes (base, ≥ 12) | armadura/tabardo 76,9; armadura/pele 17,7; pele/cabelo 85,1; armadura/grama 31,9; casca/armadura 83,6; caminho/grama 35,3; pedra do castelo/colina 23,7; telhado/parede 96,9 | ok |
| Degrau mínimo dentro de cada rampa (tons usados) | armadura 38,9; grama 25,8; casca 19,4; folha 29,3; tabardo 26,9; pele 25,2; pedra 36,4 | ok (não havia referência para comparar) |
| Proporção (cânone de 7,5 cabeças, cabeça = 8 px) | topo da cabeça → base da pelve = 33 px = 4,12 cabeças (alvo ≈ 4+); coxas 15,1 e 15,6 px e canelas 15,0 e 16,1 px (alvo 2 cabeças = 16); braço 9,8 px, antebraço 9,8 px | ok, desvio ≤ 1 px |
| Painel cor / silhueta / cinza | `painel.png` (recorte do cavaleiro, 6×) e `cena_cinza_x3.png` | revisado visualmente |

Na primeira passada, dois checks de valor falharam e foram corrigidos na paleta. Armadura contra pele estava em 6,5: escureci a pele e clareei a base da armadura. Castelo contra colina estava em 6,2: escureci a colina. Também corrigi visualmente a copa, que tinha anéis de highlight e passou a ser pintada por cachos em ordem de profundidade, e as muralhas, que flutuavam fora da encosta e agora acompanham a superfície da colina.

## Arquivos

- `cena.png`: 256×144, resolução nativa
- `cena_x4.png`: 1024×576, nearest
- `gerar_cena.py`: script gerador (`pixely/.venv/bin/python -I gerar_cena.py`)
- `checks.json`, `painel.png`, `cena_cinza_x3.png`: checks e painel

## Pendências e limitações

- Não registrei a rodada em `docs/arte/skill-feedback.jsonl` (seção 9 da skill), porque a regra é não escrever fora desta pasta.
- Não pedi aprovação de guia de estilo nem de paleta antes de produzir, porque o usuário não estava disponível durante a geração.
- Com cabeça de 8 px, o rosto fica só em olho, nariz e queixo.
- Os checks não medem textura nem leitura do cenário.
