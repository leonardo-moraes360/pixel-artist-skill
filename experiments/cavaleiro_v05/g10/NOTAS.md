# g10: cavaleiro sob a árvore, campo florido, vila e castelo (skill pixel-artist 0.5.0)

## Parâmetros resolvidos

`modo=realista (7,5 cabeças, cabeça 14 px) · detalhe=alto · res=cena 320×180 · tipo=cena (4 planos: campo florido / árvore e cavaleiro / prado e caminho / vila, colina e castelo) · paleta=mestre própria (62 cores, 61 usadas) · luz=contraluz do fundo, sol baixo à esquerda do cavaleiro · criatividade=alta`

Suposições declaradas (o projeto não tem guia de estilo): paleta, luz e resolução definidas aqui. Variados pela criatividade:
composição (diagonal), ponto de vista (de frente), momento e luz (entardecer em contraluz), clima de paleta (análoga fria),
escala (personagem grande) e detalhe narrativo. Seguem o pedido: cavaleiro de armadura sentado e escorado na árvore no
segundo plano, campo florido colorido com grama esmeralda na frente, caminho até a vila no pé da colina e castelo
fortificado no topo.

## Roteiro escolhido e por quê

**Variante 2** de `roteiro.py --seed 210` (detalhes e as outras três variantes em `roteiros.md`, miniaturas em
`miniaturas.png`). Diagonal forte da frente para o fundo, cavaleiro de frente com o rosto virado para fora da cena (para
a direita), entardecer quente em contraluz, paleta análoga fria e personagem grande (sentado, ocupa y 95–168, ~40% da
altura).

Escolha pelos critérios da §2.7.4, sem o usuário presente:
- melhor silhueta: o cavaleiro grande se recorta contra o tronco escuro;
- ponto focal claro: a diagonal do caminho e a contraluz levam ao cavaleiro;
- leitura em cinza em três massas;
- é a variante mais distante da solução padrão (três padrões quebrados).

## Padrões quebrados (§6)

1. **Caminho entrando pela lateral** (o padrão sorteado): o caminho entra pela borda direita em y≈125–145 e estreita
   em diagonal até a vila (de 23 px para 1,4 px de largura).
2. **Luz fora do alto à esquerda**: contraluz baixa vinda do fundo (sol em 176,86, atrás do vale). As frentes ficam na luz
   fria de preenchimento do céu, com recorte quente nas bordas esquerda e de cima, e as sombras projetadas saem longas
   para a frente e para a direita.
3. **Massa principal à direita**: a árvore e o cavaleiro ficam no terço direito, e a colina com o castelo equilibra pela
   esquerda.

Também saem do padrão: cavaleiro de frente (não de perfil para a direita) e fora do centro.

Não quebrado: o horizonte fica perto do meio (y≈91 de 180), porque o pedido pede chão florido na frente e colina com
castelo atrás, e as duas faixas precisam de altura.

## Detalhe narrativo

A espada está fincada no chão à esquerda do cavaleiro, longe da mão dele, e uma **trepadeira florida sobe em espiral
pela lâmina** até a guarda: folhas, quatro botões (rosa, amarelo, vermelho e azul) e uma flor branca aberta sobre a guarda.
Isso conta que ele parou ali há muito tempo e que a luta acabou. O elmo, com penacho vermelho, está largado na grama do
outro lado, e os dois juntos reforçam o descanso. A área de fundo atrás da espada ficou sem flores do prado para a
trepadeira ler, e a espada é menor e menos contrastada que o cavaleiro, então não disputa o foco.

## Paleta (62 cores na paleta mestre; 61 no PNG; 0 fora dela)

| Rampa | Cores (escuro → claro) |
| --- | --- |
| céu S | #342a52 #4c3c6a #6a5080 #94668e #cc848c #f0b492 #ffe0aa |
| distante F | #544e6e #66607e #7c728c #968498 |
| telhados V | #84566e |
| grama esmeralda G | #0c3032 #104a40 #16684c #208858 #34a662 #5cc672 #96e288 |
| prado na névoa M | #6c7e7e #5a8a77 #549e73 |
| caminho P | #544a62 (não usada) #7a6674 #a08886 #ccb49c |
| tronco/couro T | #1e1628 #342638 #4e3846 #6c5058 |
| copa L | #0c2432 #123840 #1c504c #2c6c56 (#34a662 = G) #d2c070 (recorte dourado) |
| aço A | #1a1e34 #2c3454 #465276 #6a7a9e #9eaece #ececf0 (só especular pontual) |
| sobreveste C | #2c1a48 #46286c #663c94 #8c5cba |
| pele K | #5c383e #8e5a54 #bc806a #e2aa88 |
| cabelo HR | #542828 #844632 #b46e40 |
| ouro AU | #966c34 #d6ac54 |
| contorno O | #121022 |
| flores FL | #d62e46 #f080aa #f6ce40 #eceaf4 #a462d6 #5280e8 #f48c34 |

A paleta tem até 64 cores, conforme a regra para cenas. Céu, sombras e planos distantes ficam em violeta e azul (análoga
fria). O quente aparece só no sol, no recorte de luz e nas flores. Sem branco puro: o mais claro é o especular #ececf0
em 2 pixels. A névoa é calculada em float e quantizada nas rampas G → M → F, de modo que a mistura com a cor do céu cresce
continuamente com a distância.

## Checks da skill

Medidos por `gerar.py` (`metricas.json`) e `tools/planos.py`.

| Check | Resultado | Status |
| --- | --- | --- |
| Cores fora da paleta / semitransparência | 0 / 0 (PNG RGB opaco) | ok |
| Nº de cores no PNG | 61 (≤ 64 para cena) | ok |
| `planos.py --fundo 64,24,140,92` (colina + castelo) `--foco 196,95,286,168` | razões fundo/frente: contraste 0,43, saturação 0,46, detalhe 0,28; contraste do foco 18,3 contra 7,1 do fundo | ok (todas dentro das faixas, com piso e teto) |
| `planos.py --perfil` (12 faixas) | detalhe 0,307 0,285 0,362 0,298 0,259 0,248 · 0,374 0,426 0,598 0,741 0,880 0,851; salto_max 0,59 (faixas 5→6, linha do horizonte) | ok (≤ 0,6; do horizonte para a frente cresce de forma monotônica até a faixa 10, com uma queda leve de 0,03 na última) |
| `planos.py` com caixa mais larga (30,10,150,92) e com a padrão | contraste 0,58 e 0,84 (o gradiente do céu entra na caixa; na padrão também entram a copa e o sol) | falha nessas caixas; a SKILL manda passar a caixa do plano distante (colina e castelo) |
| Continuidade entre planos | caminho estreitando; cerca de 11 postes encolhendo (de 10 px para 1 px); flores com 3 px na frente, 2 px no meio e 1 px na névoa; tufos de 4–5 px, 2–3 px e 1 px | ok |
| Transição entre planos | prado intermediário com arbustos, sebes e grupos de árvores; névoa contínua; os retalhos de campo passam para o prado por retalho, não por linha fixa | ok |
| Sombra projetada / contato | cavaleiro, árvore, espada, elmo e arbustos projetam sombra para a frente e a direita, no tom da rampa do chão; anel de contato G[0] sob o corpo, as raízes e o elmo | ok |
| Silhueta (painel em `painel_x2.png`) | lê toda preta: cabeça, ombreiras, joelho erguido, perna deitada, espada e elmo. Não há buraco transparente (a cena é opaca). `fill_holes` acha 126 px, que são os espaços negativos entre braço, tronco e pernas, por onde aparecem a grama e o tronco, e são intencionais | ok |
| Maior cor dentro da silhueta do cavaleiro | 27% (≤ 40%) | ok |
| Cantos em L na borda da silhueta | 0,0% pelo detector do script (é simples, conta só L de 3 px) | ok, com ressalva |
| Valor entre materiais adjacentes (modas usadas) | aço × sobreveste 38,7; aço × tronco 57,1; pele × cabelo 90,3; pele × tronco 79,3; aço × grama vizinha das pernas 21,9; sobreveste × tronco 18,4 | ok (≥ 12). A grama clara da borda de baixo (G[4]) fica a 2,8 do aço, mas não encosta nele: perto das pernas a grama está na sombra |
| Volume por peça | 3–6 tons por peça; massa de sombra de 40–55% e recorte de luz de 2–20% | desvio declarado: na contraluz, a frente fica na sombra e a massa passa dos 25% padrão |
| Pixels isolados | 4.105 no total, todos em textura intencional (lâminas de 1 px, flores, xadrez); 68 no céu alto, todos no xadrez do gradiente | sem chuvisco em área lisa |
| pixely v0.2 (`predict.py --run runs/v02`) | `reamostrado` = 0,011 (parece pixel art). As outras classes ficam fora da distribuição em cena opaca e não foram usadas como juiz | ok |

### Pose pelos ossos (§3)

Esqueleto em 3D (x, y, z para a câmera), projetado com a câmera um pouco acima (`sy = y + 0,4·z`). O overlay está em
`ossos_x4.png`: ossos em magenta, juntas em ciano e linha de ação em amarelo.

- **Segmentos 3D contra o cânone (±1 px)**, todos ok:
  - coxa: 27,9 e 28,3 (alvo 28);
  - canela: 23,0 e 22,8 (alvo 23,3);
  - braço: 20,3 e 20,6 (alvo 21);
  - antebraço: 14,5 e 14,6 (alvo 14);
  - mão: 10,2 e 9,4 (alvo 10);
  - ombros: 28 (alvo 28);
  - cabeça: 14 (alvo 14);
  - topo → base da pelve: 55 (alvo 56).
- **Escorço**: a coxa direita, que aponta para a câmera, aparece com 16,7 px na tela (28 em 3D). A coxa esquerda,
  deitada de lado, aparece com 25,0.
- **Ângulos**: joelho direito 61,8° e joelho esquerdo 69,9°, os dois na faixa de 60–120°. Cotovelo direito 92,7°,
  apoiado sobre o joelho; cotovelo esquerdo 117,3°.
- **Linha de ação**: a curva pelve → peito → fossa → cabeça gira 1,9° e depois 6,2° no mesmo sentido. A coluna escorrega
  contra o tronco e a cabeça tomba para o lado do olhar.
- **Pontos de apoio**:
  - pelve no chão (base em y=150);
  - costas no tronco (19 px da couraça encostados nele);
  - antebraço direito atravessado sobre o joelho erguido (cotovelo a 8,4 px do eixo da coxa, contra 9,2 de raios
    somados);
  - mão esquerda pousada no joelho esquerdo (1,4 px);
  - pés e joelho esquerdo no chão.
- **Assimetria**: uma perna erguida e a outra deitada para fora; um braço cruzado sobre o joelho e o outro descendo
  até o joelho oposto. A ordem de sobreposição segue a profundidade e há espaço negativo entre os membros.

## Arquivos

- `cena.png`: 320×180, nativa, RGB opaco; `cena_x4.png`: 1280×720, nearest.
- `miniaturas.png`, `roteiros.md`, `painel_x2.png` (cor | silhueta | cinza), `ossos_x4.png` (camada `bones`) e `metricas.json`.
- `gerar.py`: gera tudo de forma determinística (seeds 210, 2101, 2102, 2103). Rodar com
  `pixely/.venv/bin/python -I gerar.py`.

## Limitações / o que não foi feito

- Não há `.aseprite` com camadas: os ossos saem só como overlay PNG.
- O detalhe narrativo é sutil no tamanho nativo. A trepadeira tem 1 px e os botões 2–3 px; a espada lê, a planta pede
  um olhar atento.
- O rosto tem 14 px de altura e foi simplificado: olhos de 1 px, nariz em 3/4 e barba ruiva. A sobreveste violeta ficou
  longa (do peito ao chão) e quase reta.
- A massa de sombra das peças passa dos ~25% padrão por causa da contraluz.
- Os checks de fundo só passam com a caixa colina + castelo. Com caixas que pegam muito céu ou o sol, o contraste do
  gradiente reprova.
- Não há referência, então não houve ficha, discriminador nem comparação de dHash. O crítico pixely foi lido só pela
  classe `reamostrado`.
- Não houve feedback do usuário: o registro em `docs/arte/skill-feedback.jsonl` (§9) não foi feito, porque a tarefa
  proíbe alterar outras pastas.
