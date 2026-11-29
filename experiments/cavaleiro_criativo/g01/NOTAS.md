# Cavaleiro sob a árvore: g01

**Parâmetros:** `modo=realista · detalhe=alto · res=cena 320×180 (cavaleiro sentado ≈ 46 px; cabeça 9 px → 63 px em pé) · tipo=cena (4 planos: campo florido / cavaleiro + árvore / prado + caminho / colina, vila e castelo) · paleta=mestre própria (62 cores) · criatividade=alta · variado: enquadramento, ponto de vista, luz, clima de paleta, padrões quebrados, detalhe narrativo`

Sem guia de estilo no repositório (`docs/arte/` não existe), então suponho o seguinte: modo realista, paleta criada para esta
cena e tamanho 320×180 (16:9).

## Fluxo
1. `roteiro.py "<pedido>" --seed 101 --n 4`, sem eixo travado (saída em `roteiro_saida.txt`). Os 4 roteiros, cada um com
   seu detalhe narrativo concreto, estão em `roteiros.md`.
2. Miniaturas 48×27 com 4 valores em `miniaturas.png` (feitas por `miniaturas.py`).
3. A escolha foi feita pelos critérios da §2.7.4 (tabela em `roteiros.md`). **Escolhida: V1, "A borboleta na manopla"**,
   que tem a silhueta mais legível (sentado de lado, joelho erguido, braço estendido, separado do tronco), um ponto focal
   claro (o único laranja saturado no aço azul, no terço direito), boa leitura em cinza e a maior distância da composição
   padrão. Da V4 incorporei só o "virado para a esquerda": o cavaleiro olha para a borboleta e, atrás dela, para o castelo.
4. A cena é gerada por `gerar.py`. Tudo é pintado em índices da paleta mestre. O sombreamento de cada peça vem de uma
   normal em domo com luz direcional, é quantizado na rampa da própria peça e recebe contorno seletivo. No fim, uma passada
   de limpeza de pixels soltos protege os detalhes desenhados.

## Detalhe narrativo
Uma **borboleta laranja (5×3 px) pousada na ponta dos dedos da manopla**. O cavaleiro levanta a mão devagar e olha para
ela. Ficou parado tanto tempo descansando da viagem que a borboleta pousou nele. Ela é o contraste de escala entre algo
minúsculo e vivo e o aço pesado. É o único acento laranja saturado sobre o aço azul e fica junto do rosto, ou seja, dentro
do ponto focal sem disputar com ele.

## Padrões quebrados (§6)
1. **Luz vindo da direita**, do alto: a copa fica clara à direita e o tronco tem o lado de luz à direita. As sombras e o
   contato vão para a esquerda.
2. **Árvore e massa principal à direita**, e não emoldurando a esquerda.
3. **Caminho entrando pela lateral esquerda**, e não pela borda de baixo. Ele serpenteia até a vila.
4. **Personagem virado para a esquerda.**
5. **Horizonte fora do meio**: fica em y=112 (62% da altura), com câmera baixa e flores grandes cortadas pela borda de baixo.

## Paleta (62 cores, 0 fora da paleta)
| Rampa | Tons | Papel |
| --- | --- | --- |
| out | 1 | contorno azul-violeta escuro (28,24,48), nunca preto |
| céu | 4 | azul em faixas, mais claro e neutro perto do horizonte |
| nuvem | 3 | sombra azulada → luz pêssego → luz quente |
| colina / castelo / telhado | 2 / 2 / 2 | último plano: 2 tons cada, puxados para o céu, sem contorno e sem textura |
| prado / caminho | 3 / 3 | plano do meio, dessaturado |
| grama | 5 | esmeralda: sombra verde-azulada (18,58,62) → esmeralda (28,128,84) e (54,168,96) → mancha de sol amarelada |
| folha | 5 | copa: sombra fria → luz amarelo-quente |
| casca | 5 | tronco, cinto e punho da espada |
| aço | 5 | azul-acinzentado com especular quente quase branco (236,236,228) |
| tabardo | 4 | carmim |
| pele | 3 | rosto dentro do elmo |
| ouro | 1 | cruz do tabardo, fivela, pomo |
| flores | 7 × 2 | vermelho, laranja, amarelo, branco, violeta, rosa e azul (luz/sombra). O laranja serve também à borboleta |

O clima laranja × azul fica nas sombras azuladas e no aço, contra a luz e as manchas de sol amareladas e a borboleta.

## Checks (`checks.py` → `checks.json`)
- PNG RGB opaco (alfa só 255), 320×180, **62 cores**, **0 fora da paleta mestre**, nenhum pixel semitransparente.
- **planos.py**, com as caixas corretas `--frente 160,180 --fundo 20,16,180,112 --foco 200,110,256,162`: fundo/frente em
  contraste **0,49** (alvo ≤ 0,5), saturação **0,59** (≤ 0,6) e detalhe **0,18** (≤ 0,5). Contraste do foco 19,3 ≥ fundo
  8,9. **Passa tudo, mas contraste e saturação ficam no limite.**
  A faixa padrão (20–45% da altura) pega a copa da árvore e o céu, por isso dá contraste 1,03 e saturação 0,71 (falha). É
  a situação que o próprio `planos.py` manda corrigir passando a caixa.
- Silhueta do cavaleiro: 0 furos de 1–2 px. Há dois espaços negativos intencionais (22 e 50 px: o vão entre braço, coxa e
  tronco, onde se vê a grama). Cantos em L na borda: **1,42%** (≤ 2%). A maior cor cobre 17,8% da silhueta (≤ 40%). Painel
  cor / silhueta preta / cinza em `painel.png`; cena inteira em cinza em `cena_cinza_x2.png`.
- Luminância entre bases adjacentes: aço/tabardo 40,9 · aço/pele 18,7 · tabardo/casca 16,4 · aço/casca 57,3 ·
  aço/grama 34,3 (todas ≥ 12). Exceção: **tabardo/grama 6,6**. As duas peças só se tocam na barra da saia, e ali o
  contorno escuro faz a separação.
- Pixels isolados: 10, todos detalhes intencionais e protegidos (olho, viseira, cruz, fivela, borboleta, seteiras e mastro
  do castelo). A limpeza removeu 586 pixels soltos da textura e do sombreamento.
- Sombra projetada e de contato presentes: 102 px sob e à esquerda do cavaleiro, 251 px na base do tronco, mais a sombra
  da copa no chão, projetada para a esquerda com manchas de sol.
- pixely v0.2 (`pixely/runs/v02`; na cena opaca só vale a classe `reamostrado`): **0,008** na cena, contra **0,97** numa
  cópia borrada de controle (fica no scratchpad, fora do repositório). Ou seja, "parece pixel art". As outras classes estão
  fora da distribuição em cena opaca e não foram usadas como juiz.

## O que não ficou como o roteiro pedia / limitações
- A **luz filtrada em manchas** aparece no chão sob a copa e no tronco, mas no corpo do cavaleiro é sutil. Ele não chega a
  ler como "na sombra da árvore com manchas de sol".
- O cavaleiro ocupa só 2,2% do quadro. A leitura de pose a 1× é boa, mas o rosto é pequeno (3×6 px) e o olho é 1 px.
- As flores rente à câmera são menores do que a câmera baixa sugere (as maiores têm ~7 px de diâmetro).
- A colina tem platô e sombreamento em 2 massas bem marcadas, e a base do castelo é uma reta, sem rocha nem muralha
  acompanhando o relevo.
- As transições do céu usam uma linha de xadrez em blocos de 4 px, que forma um serrilhado leve visível em 4×.
- Contraste e saturação do fundo ficam no limite do alvo (0,49 e 0,59).
- Não entreguei `.aseprite` com camadas nem `bones`: é uma cena estática gerada por código.
- Não registrei a rodada em `docs/arte/skill-feedback.jsonl` (§9), porque isso alteraria arquivos fora desta pasta.

## Arquivos
`roteiros.md`, `roteiro_saida.txt`, `miniaturas.py` → `miniaturas.png`, `gerar.py` → `cena.png`, `cena_x4.png`,
`painel.png`, `cena_cinza_x2.png`, `silhueta_cavaleiro.npy`, `checks.py` → `checks.json`.
