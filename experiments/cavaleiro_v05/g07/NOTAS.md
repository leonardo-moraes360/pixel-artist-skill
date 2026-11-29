# g07: cavaleiro escorado na árvore, campo esmeralda, vila e castelo (skill pixel-artist 0.5.0)

## Parâmetros resolvidos

`modo=realista (7,5 cabeças, cabeça 13 px; ~97 px em pé, 58 px sentado) · detalhe=alto · res=cena 320×180 · tipo=cena (4 planos: campo florido / árvore e cavaleiro / prado do meio / vila, colina e castelo) · paleta=própria (59 cores, ≤ 64) · criatividade=alta · variado: composição (diagonal), ponto de vista (nível do olhar), momento e luz (entardecer em contraluz), clima de paleta (laranja × azul), escala (personagem grande), detalhe narrativo (elmo-ninho)`

Suposições (não há guia de estilo nem referência): sem tile, sem animação, luz da cena = sol baixo atrás da colina, à esquerda. Nada do pedido foi variado: grama esmeralda, campo florido colorido, árvore no segundo plano, caminho até a vila no pé da colina e castelo fortificado no topo.

## Roteiro escolhido e por quê

Variante 4 de `roteiro.py --seed 207` (ver `roteiros.md` e `miniaturas.png`). O caminho corta a cena em diagonal, da borda esquerda até a vila, e sobe em zigue-zague até o portão do castelo. O sol se põe atrás da colina e o castelo fica em silhueta fria contra o céu laranja → violeta → azul. O cavaleiro, grande, está sentado à direita, de costas no tronco, virado para a esquerda e olhando a vila e o castelo. As bordas da armadura recebem um recorte de luz quente.

Foi escolhida pelos critérios da §2.7: silhueta legível (joelho erguido, contra o céu claro e o tronco escuro), ponto focal claro (a diagonal e o olhar levam ao cavaleiro e ao castelo), boa leitura em cinza (contraluz: céu claro × massas escuras) e distância da solução óbvia. É também a única das quatro que não briga com o pedido: a V1 dessatura o "campo colorido", e a V2 (fria) e a V3 (pastel) enfraquecem a grama esmeralda.

## Padrões quebrados (§6)

1. **Personagem virado para a esquerda** (o sorteado pelo roteiro): ele olha para a vila e o castelo, contra a leitura da esquerda para a direita.
2. **Árvore e massa principal à direita**, não emoldurando a lateral esquerda: a copa entra pelo canto superior direito.
3. **Luz que não vem do alto à esquerda**: contraluz baixo, de trás e da esquerda. As faces visíveis ficam na sombra, as bordas voltadas para o sol se acendem e as sombras projetadas vêm para a frente e para a direita.
4. **Caminho que não entra pela borda de baixo**: entra pela lateral esquerda e corta a cena em diagonal.

O horizonte de terra fica em y≈104 (58% da altura), na altura do olhar do cavaleiro sentado, abaixo do meio.

## Detalhe narrativo

**Marca do tempo:** o elmo que ele tirou está emborcado na grama, à esquerda dos pés dele e no eixo do olhar, e virou ninho: gravetos transbordando, dois ovos azul-claros, um passarinho de peito laranja pousado na borda e uma trepadeira com flor rosa subindo pelo metal. Ele está ali parado há tempo suficiente para um pássaro fazer ninho no elmo. O conjunto tem ~14×12 px, fica fora da silhueta do cavaleiro e lê no tamanho nativo sem competir com o rosto e o tabardo.

## Paleta (59 cores, todas usadas)

| Grupo | Cores |
| --- | --- |
| Céu e sol (8) | S0 #1d2b5c, S1 #2f4a86, S2 #5a5f9e, S3 #9a6c9c, S4 #e07f6a, S5 #f4a55a, S6 #ffd88a, SUN #fff2c4 |
| Cordilheira e colina (5) | R0 #7f7896, R1 #958398, H0 #4a4a6a, H1 #5a5a78, H2 #78728f |
| Castelo (3) | C0 #424264, C1 #505072, C2 #66628a |
| Vila (4) | W0 #6e6a84, W1 #857e98, F0r #5e4a62, F1r #74566a |
| Grama esmeralda, perto (6) | E0 #0b3a2e, E1 #105c3f, E2 #178a55, E3 #2fb36b, E4 #7fd77a, E5 #d9e98a |
| Grama do meio e de longe (névoa) (5) | M0 #2a5a55, M1 #3f7a68, M2 #5f9a7c, G0 #6f8f8a, G1 #8aa39a |
| Caminho (4) | P0 #5a3e3a, P1 #8a6248, P2 #c08a5a, P3 #a38a8a (longe) |
| Árvore (6) | B0 #24192a, B1 #3a2830, B2 #5a3a35, B3 #c8784a (recorte), L1 #1a4038, L3 #a8c860 (recorte da copa) |
| Aço (6) | K0 #141a33 (contorno), K1 #26304f, K2 #3d4a6e, K3 #5d6c91, K4 #8e9cbc, K5 #dfe6f2 (especular pontual) |
| Tabardo, pele (6) | T0 #7a1a2a, T1 #c63640, T2 #e8524a, Sk0 #6a3a3a, Sk1 #a05a48, Sk2 #d88a64 |
| Flores (6, mais S5 como laranja) | FR #e0303a, FY #ffd23a, FP #f27ab8, FW #f4efe0, FV #9a5ad8, FB #4aa0e8 |

Algumas cores servem a mais de um material: o cabelo usa B0/B2/B3, o couro usa B1/P1, os ovos usam K4 e o recorte de luz da armadura usa S5/S6. A imagem final é indexada nessa paleta: não há quantização a posteriori nem cor calculada em float.

## Construção

- **Céu:** gradiente radial a partir do sol, com xadrez 50% só nas faixas de transição entre tons e nuvens longas com a borda de baixo acesa.
- **Fundo:** cordilheira em 2 tons sem textura. A colina tem lado de luz rasante à esquerda e campos em retalhos radiais de 1–2 tons, com bosques em massa. O castelo (3 tons, sem contorno) tem muralha externa acompanhando o terreno, torres com ameias, torre de menagem, bandeira e janelas acesas. A vila tem 9 casas e uma igreja, telhados de 2 tons e sombra de contato na base.
- **Transição contínua:** a névoa do prado cresce de forma contínua com a distância (emerald → M → G), com xadrez só nas faixas de passagem. A célula dos tufos diminui com a distância (3 px perto, 2 no meio, 1 adiante, liso no horizonte), e o mesmo vale para as flores (cruz de 5 px → 2×1 → ponto → somem).
- **Elementos de continuidade:** o caminho, que estreita até a vila e segue como trilha em zigue-zague até o castelo; uma fileira de 10 arbustos ao longo dele, cada um menor que o anterior; e as flores repetidas em tamanho decrescente.
- **Cavaleiro:** primeiro os ossos (`ossos.json`, `ossos_x4.png`), depois as peças sobre os ossos (capsulas e polígonos por segmento) e um campo de sombra contínuo por peça (normal de um campo de altura circular sobre a máscara visível; luz de trás e da esquerda; luz do céu fraca de cima), quantizado na rampa da peça. A seguir: contorno interno de 1 degrau entre peças sobrepostas do mesmo material e lames recortados pela máscara de cada peça. Por último, o contorno seletivo (K0 no lado da sombra e embaixo; K1 no lado da luz, com o recorte quente S5/S6 por dentro) e os especulares K5 pontuais.
- **Sombras projetadas:** saem da árvore, do cavaleiro e do elmo para a frente e para a direita, no tom 1 degrau abaixo da rampa do chão. Há oclusão de contato sob a pelve, os pés, as raízes e o elmo, e na base das casas.

## Checks da skill

Saídas completas em `checks.json`, `planos.txt` e `pixely.json`; painel cor / silhueta preta / cinza em `painel.png`.

| Check | Resultado | Alvo |
| --- | --- | --- |
| Cores distintas / fora da paleta | 59 / 0 | ≤ 64 / 0 |
| Semitransparentes / transparentes | 0 / 0 (PNG RGB, opaco) | 0 / cena opaca |
| Maior cor na imagem / na silhueta do cavaleiro | 9,1% / 31,5% | ≤ ~40% |
| Cantos em L na borda do cavaleiro | 0,0% | ≤ 2% |
| Pixel solto em área plana (chuvisco) | 0 no cavaleiro; 8 no céu/colina (pontas das nuvens, janelas acesas); 165 no total, quase todos pontos de flor intencionais no meio-campo | 0 fora de textura intencional |
| ΔL* entre materiais adjacentes | aço×tabardo 13,9 · aço×pele 14,2 · aço×casca 13,3 · aço×grama 18,9 · pele×cabelo 18,0 · aço×grama do meio 15,1 · tabardo×casca 27,2 | ≥ 12 |
| `planos.py` fundo = colina+vila (85,74,170,104, sem céu) | contraste 0,40× · saturação 0,42× · detalhe 0,44× | 0,3–0,5 · ≤ 0,6 · 0,25–0,5 |
| Foco (cavaleiro) × fundo | contraste 15,2 ≥ 7,2 | foco ≥ fundo |
| `planos.py --perfil` (12 faixas) | salto máximo 0,55 (faixas 0→1: topo do céu × copa); do horizonte para a frente o perfil cresce de forma monotônica: 0,315 → 0,425 → 0,491 → 0,567 → 0,683 → 0,790 → 0,884 | ≤ 0,6, crescendo do horizonte para a frente |
| Sombra projetada | árvore 314 px, cavaleiro 315 px, elmo 23 px | presente |
| Continuidade entre planos | caminho + trilha até o castelo, fileira de arbustos decrescente, flores decrescentes | ≥ 1 elemento |
| pixely v0.2 (só a classe `reamostrado` vale em cena opaca) | reamostrado 0,008 | perto de 0 ("parece pixel art") |

Caixas alternativas, para registro: com a base do castelo e o céu das laterais (70,66,200,104), o contraste dá 0,54× (falha por pouco) e a saturação 0,51× (passa). Com as caixas padrão (faixa de 20–45% da altura, que pega o céu do pôr do sol e a copa), o contraste dá 1,19× e a saturação 0,79×. O próprio `planos.py` recomenda passar a caixa certa quando a faixa padrão pega céu ou copa: o céu de entardecer é o elemento mais saturado do quadro e não é um plano de cenário.

### Pose pelos ossos (§3, overlay em `ossos_x4.png`)

- **Linha de ação:** pelve → fossa → cabeça, inclinada 12° para trás contra o tronco, com a cabeça levemente para a frente, olhando a vila.
- **Pontos de apoio:**
  - costas encostadas no tronco: 21 px de contato;
  - pelve na grama: a base da silhueta fica em y=157 e o chão em y=155, então o corpo afunda 2 px na grama;
  - cotovelo sobre o joelho: 3,6 px entre as juntas, o raio da joelheira;
  - pés no chão: base em y=154 e 158;
  - mão do braço de trás apoiada no chão, ao lado do quadril.
- **Ângulos:**
  - joelho da perna erguida: 75° (faixa 60–120);
  - joelho da perna estendida: 155° (estendida de propósito, sem ficar paralela à outra);
  - cotovelos: 122° e 132°;
  - quadris (tronco × coxa): 56° e 96°.

  Braços e pernas estão em posições diferentes. A ordem de sobreposição é clara (o antebraço passa na frente da canela, e a canela da perna erguida na frente da perna estendida), e o espaço negativo sob o joelho erguido mantém a silhueta legível.
- **Segmentos (cabeça 13 px):**

  | Segmento | Medido (px) | Cânone (px) |
  | --- | --- | --- |
  | Fossa → pelve | 34,8 | 34,7 |
  | Coxas | 26,0 / 26,0 | 26 |
  | Joelho → tornozelo | 22,0 / 22,0 | ~22 |
  | Braços | 19,0 / 19,4 | 19,5 |
  | Antebraços | 15,0 / 14,2 | ~15 |

  Todos dentro de ±1 px. Não houve escorço a compensar: os membros ficam no plano lateral.

## O que não foi feito ou ficou limitado

- O usuário não estava presente: a escolha entre as miniaturas foi feita por mim, pelos critérios declarados acima.
- Não há referência, então não há ficha de referência, discriminador nem comparação de marcos. Do par de verificadores da §8 só roda o pixely, e só a classe `reamostrado` é válida em cena opaca. As demais classes do crítico (flat 0,38, bandas 0,35) saem da distribuição em cena e não foram usadas como juiz.
- Não gerei `.aseprite` nem camadas PNG separadas. As peças e os ossos existem no script (`gerar_cena.py`) e em `ossos.json` e `mascaras.npy`, mas não foram exportados como camadas.
- Rosto pequeno (cabeça de 13 px, 3/4 de perfil, em contraluz): olho, sobrancelha, nariz e barba se resumem a poucos pixels.
- Dois alvos ficaram perto do limite:
  - salto máximo do perfil: 0,55 (o limite é 0,6);
  - contraste do fundo: 0,40×, no meio da faixa, mas só com a caixa sem céu.
- Não registrei a rodada em `docs/arte/skill-feedback.jsonl` (§9): a instrução era não alterar arquivos fora desta pasta.

## Arquivos

`roteiros.md`, `miniaturas.py` → `miniaturas.png`, `gerar_cena.py` → `cena.png`, `cena_x4.png`, `ossos_x4.png`, `ossos.json`, `mascaras.npy`; `checar.py` → `checks.json` e `painel.png`; `planos.txt`; `pixely.json`.

Para reproduzir (nesta pasta): `../../../pixely/.venv/bin/python -I miniaturas.py && ../../../pixely/.venv/bin/python -I gerar_cena.py && ../../../pixely/.venv/bin/python -B checar.py`
