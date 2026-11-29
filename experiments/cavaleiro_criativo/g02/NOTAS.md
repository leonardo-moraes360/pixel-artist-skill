# NOTAS — cavaleiro_criativo / g02

## Parâmetros
`modo=realista (7,5 cabeças; cabeça 14 px) · detalhe=alto · res=cena 320×180 · tipo=cena (4 planos: campo florido / cavaleiro + árvore / prado e caminho / vila, colina e castelo) · paleta=mestre própria (64 cores) · luz=sol do alto à DIREITA, filtrado em manchas · criatividade=alta`

Explorado pela criatividade: composição, ponto de vista, momento e luz, clima de paleta, escala e detalhe narrativo. Não há guia de estilo no projeto, então a paleta foi definida nesta rodada (`paleta.png`).

## Roteiro escolhido
**Variante 1, "A carta do castelo"** (detalhes em `roteiros.md`). O primeiro plano emoldura a cena, o cavaleiro aparece de frente olhando para fora dela (para o castelo), a luz passa entre as folhas em manchas, a paleta é laranja × azul, o cavaleiro é grande e fica fora do centro, com espaço negativo amplo.

Por que ela: foi a única variante boa nos quatro critérios (silhueta legível, ponto focal claro, leitura em cinza e distância da solução óbvia). V3 e V4 eram tão originais quanto ela, mas o cavaleiro ficava pequeno ou de costas, fundido ao tronco. V2 era a mais próxima do padrão.

## Padrões quebrados (§6)
1. **Luz do alto à esquerda** passou a vir do alto à direita (copa iluminada à direita, sombras projetadas para baixo e à esquerda).
2. **Árvore emoldurando a lateral esquerda** passou para a direita, com a copa fechando o canto superior direito.
3. **Objeto centralizado**: o ponto focal fica no terço direito e o castelo ocupa o espaço negativo à esquerda.
4. **Caminho entrando pela borda de baixo**: o caminho nasce ao lado do cavaleiro, no meio da cena, e serpenteia até a vila.
5. **Horizonte no meio**: a base da colina fica em cerca de 58% da altura.

## Detalhe narrativo
Uma **carta aberta no colo, com o lacre vermelho do castelo** (2–3 px de vermelho num papel claro de cerca de 14×10 px), segura pela manopla. Ele não a lê: olha para o castelo. Uma mancha de sol cai sobre a carta, que é o ponto mais claro do ponto focal.

O elmo largado na grama à beira do caminho reforça a ideia de pausa. No tabardo há um brasão discreto em tom escuro, uma torre que repete o castelo.

## Paleta (64 cores, todas usadas)
- Céu (4) e nuvens (2).
- Distância, sem contorno e com 1–2 tons por material: serra (1), colina (2), castelo e vila (paredes 2, telhados 2, aberturas 1), campos (2).
- Caminho próximo (4).
- **Grama esmeralda** (6, com hue-shift: a sombra puxa para o azul-petróleo e a luz para o amarelo-verde).
- Flores: vermelho, laranja, amarelo, branco, violeta e azul, 2 tons cada.
- Copa (5), casca/couro/cabelo (5), aço (6, com especular pontual), tabardo laranja (4), pele (3), papel (2) e contorno (1).

O sombreamento é calculado em float por peça e quantizado na rampa de cada uma. O PNG final tem só cores da paleta.

## Checks (`checar.py` → `checks.json`; painel cor/silhueta/cinza em `painel.png`)
| Check | Resultado |
| --- | --- |
| Paleta | 64 cores distintas, 0 fora da paleta mestre |
| Alfa | PNG RGB opaco, 0 pixels semitransparentes |
| Maior área de uma só cor | 15,3% do quadro (limite ~40%) |
| Linhas (cantos em L redundantes na borda do cavaleiro) | 0,3% (limite 2%) |
| Valor: aço × tronco / aço × tabardo | Δluminância 55,8 / 22,2 (mínimo 12) |
| Sombra projetada | presente: cavaleiro (420 px, lum. 51 contra 83 do chão vizinho) e elmo + espada (239 px, 46 contra 78); oclusão de contato nas costas contra o tronco e na base do tronco |
| **planos.py** (`--frente 160,180 --fundo 22,22,170,104 --foco 206,93,286,167`; fundo = colina + castelo + vila) | razões fundo/frente: contraste **0,49** (≤0,5 ✔), saturação **0,52** (≤0,6 ✔), detalhe **0,20** (≤0,5 ✔). Contraste do foco 23,4 contra 7,2 do fundo ✔ |
| planos.py com caixas padrão (só referência) | contraste 1,13 e saturação 0,63 reprovam, porque a faixa de 20–45% da altura pega copa e tronco. Por isso a caixa certa foi passada, como manda o README |
| Pixels isolados | 17 no cavaleiro (olhos e nariz são intencionais; o resto são junções de contorno de 1 px), 43 em y<100 (quase todos estrias da casca e borda da copa; 1 numa borda de bosque na colina), 470 no primeiro plano (flores e pontas de lâminas: textura intencional, densidade de primeiro plano) |
| "Buracos" na silhueta do cavaleiro | 36 px. É o tronco aparecendo entre braço e torso, espaço negativo legítimo numa cena opaca. O check de buracos transparentes vale para sprites |
| Crítico pixely v0.2 (local, `pixely/runs/v02`; `pixely.json`) | `reamostrado` = 0,008, ou seja, lê como pixel art. Em cena opaca só essa classe vale (§8). Não houve versão anterior para a leitura relativa das outras classes |

Ajustes feitos pelos checks nesta rodada:
- O primeiro `planos.py` deu contraste fundo/frente de 0,71. Para corrigir, aproximei os tons do céu, da colina, do castelo e das aberturas; acrescentei vãos escuros em aglomerados e mais pontas iluminadas no campo florido. O resultado foi 0,49.
- Uma passada de limpeza trocou pixels órfãos do aço pela cor dominante dos vizinhos.

## Arquivos
- `gerar.py`: gera a cena, a paleta e as máscaras.
- `miniaturas.py`: gera as miniaturas.
- `checar.py`: roda os checks.
- Saídas: `cena.png` (320×180 nativa), `cena_x4.png`, `miniaturas.png`, `miniaturas_nativo.png`, `paleta.png`, `painel.png`, `checks.json`, `pixely.json`, `roteiro_saida.txt`, `mascaras.npy` (usado pelo `checar.py`).
- Para rodar: `pixely/.venv/bin/python -I gerar.py && ... -I checar.py`.

## Limitações e o que não foi feito
- O usuário não estava presente, então a escolha do roteiro foi minha, pelos critérios declarados, e não dele.
- O rosto tem 8×9 px e se resume a olhos, nariz e cabelo: lê como "olhando para a esquerda", mas sem expressão.
- O brasão do tabardo tem 3×4 px e pode ler como uma letra em vez de uma torre.
- A pluma do elmo e o elmo ficaram pequenos e um pouco ambíguos no tamanho nativo.
- Não há `.aseprite` com camadas nem camada `bones`: o pedido é uma ilustração. Também não fiz animação nem normal map.
- Não registrei a rodada em `docs/arte/skill-feedback.jsonl` (§9), porque a regra é escrever só nesta pasta e ainda não há feedback do usuário.
- Os alvos de `planos.py` são iniciais, segundo a própria skill. O contraste passou no limite (0,49).
