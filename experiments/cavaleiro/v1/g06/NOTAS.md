# g06: cavaleiro escorado na árvore (cena)

## Parâmetros resolvidos

`modo=realista · detalhe=médio · res=média (personagem 60 px em pé, cabeça 8 px; sentado ocupa 48×38 px) · tipo=2D side-view (cena com 3 planos) · paleta=mestre própria (62 cores definidas, 61 usadas) · cena 256×144 px · luz única alto-esquerda`

## Suposições (o pedido não definia)

- Modo, detalhamento, resolução e tipo: padrões da skill (realista, médio, média, 2D). Não há guia de estilo do projeto para cenas, então a paleta e o enquadramento foram propostos aqui e **não foram aprovados**.
- Formato 256×144 (16:9), que cabe o cavaleiro em resolução média e ainda dá profundidade para vila e castelo.
- Cavaleiro de perfil olhando para a direita (para o caminho/castelo), elmo fechado com viseira (rosto não aparece), penacho vermelho, tabardo azul com cruz dourada, perna da frente dobrada com a mão no joelho, perna de trás estendida.
- Acessórios não pedidos, para contar a história: espada fincada no chão à direita e escudo azul encostado no tronco à esquerda.
- "Segundo plano" = cavaleiro e árvore na faixa do meio; "primeiro plano" = faixa inferior florida (flores maiores perto da borda); "último plano" = caminho que serpenteia até a vila na base da colina, castelo no topo, montanhas e céu atrás.
- Planos distantes menos saturados e mais frios (colina, montanhas, campos ao longe); saturação alta no campo esmeralda e nas flores, e o maior contraste de valor na armadura (ponto de foco).

## Paleta mestre (62 cores)

| Grupo | Cores |
| --- | --- |
| Céu | `#4f86c9` `#6c9fda` `#8fbbe6` `#b9d8ef`, nuvem `#eef4f8` `#c5d6e6` |
| Montanhas | `#9fb5c9` `#869db6` |
| Colina | `#8cb39a` `#739d86` `#5e8676` |
| Pedra do castelo | `#cfcbd0` `#aaa6b4` `#86849c` `#5c5c78`, telhado `#7a4a68` `#5a3652`, bandeira `#d04040` |
| Vila | parede `#e0cfa8` `#b49e86`, telhado `#b8604a` `#8a4444`, janela `#463c58` |
| Caminho | `#e0c890` `#c4a472` `#9c7e5c` |
| Grama esmeralda | `#5fe08c` `#2fb86c` `#1f9a5c` `#167a4e` `#0e5a40`; ao longe `#78b48c` `#5f9c7c` |
| Tronco | `#9c7048` `#704a34` `#5a3a2a` `#3e2820` |
| Folhagem | `#74c45e` `#449c48` `#2c7a44` `#1c583a` |
| Armadura | `#f6f9ff` (só brilho) `#c6d0de` `#94a0b6` `#66748e` `#444c66` |
| Tabardo/escudo | `#6a8ce0` `#4468c4` `#2a3c7c`, ouro `#e8b844` `#a87a2c`, couro `#6a4630` |
| Penacho | `#d83c48` (não usada no final) `#982c40` |
| Contorno | `#261e34` |
| Flores | `#e84848` `#f8d848` `#f4f2e6` `#f282b4` `#9a62d6` `#5a8cec` `#f29438` |

## Checks da skill (rodados por `gerar_cena.py`, resultado em `checks.json`)

| Check | Resultado |
| --- | --- |
| Paleta: cores fora da paleta mestre | 0 (61 cores usadas) |
| Pixels semitransparentes | 0 (PNG RGB, sem alpha) |
| Silhueta do cavaleiro: buracos | 0 px (vãos entre braço e tronco preenchidos com sombra profunda) |
| Silhueta preta legível | sim, ver `painel_x3.png` (painel cor / silhueta preta / cinza) |
| Valor entre materiais adjacentes (Δ luminância da base ≥ 12) | todos ok; menor: tecido/tronco 20,9, armadura/grama 24,5 |
| Menor degrau dentro das rampas | armadura 38,2, tecido 35,7, pedra 33,5, folhas 25,9, grama 22,8, tronco 17,1 (sem referência para comparar) |
| Cantos em L na borda da silhueta | 3 de 152 px = 1,97% (≤ 2%) |
| Proporção | cabeça 8 px, 7,5 cabeças → 60 px em pé; topo do elmo → base da pelve = 32 px = 4 cabeças (ok); marcos y: topo 89, olhos 93, queixo 96, fossa do pescoço 100, pelve 120 |
| Direção da luz | luminância média da armadura no alto-esquerda 138 vs baixo-direita 122 (sombra no lado oposto à luz, sem pillow shading) |

Primeira versão falhou em três checks e foi corrigida: buracos na silhueta (21 px), tecido/tronco com Δ 2,8 (tronco escurecido, tecido clareado) e cantos em L 6,2% (penacho redesenhado pixel a pixel e limpeza de cantos salientes de 1 px). Também foi trocada a textura da grama, que formava listras diagonais regulares, por traços aleatórios.

## Arquivos

- `cena.png`: 256×144, resolução nativa.
- `cena_x4.png`: 1024×576, nearest.
- `painel_x3.png`: cor / silhueta preta / escala de cinza, 3×.
- `gerar_cena.py`: gerador (`pixely/.venv/bin/python -I gerar_cena.py`), semente fixa.
- `checks.json`: saída dos checks.

## O que não foi feito

- Sem `.aseprite` com camada `bones` nem camadas por peça: a cena foi gerada direto em PNG por código (os marcos do cânone estão no script e no `checks.json`).
- Sem animação, normal maps ou spritesheet (o pedido é uma ilustração estática).
- Sem verificação pelo pixely e sem registro em `docs/arte/skill-feedback.jsonl` (fora da pasta permitida).
- O braço da frente se lê pouco no tamanho nativo (aço sobre aço, separado só por um contorno interno); o rosto não aparece porque o elmo está fechado.
