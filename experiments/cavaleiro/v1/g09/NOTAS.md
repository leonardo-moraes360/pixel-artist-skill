# g09: cavaleiro escorado na árvore

## Parâmetros resolvidos

`modo=realista (7,5 cab.) · detalhe=médio · res=média (cavaleiro 60 px em pé equivalente, cabeça 8 px; cena 256×144) · tipo=2D side-view (cena estática, sem animação) · paleta=mestre própria (63 cores) · luz=alta à esquerda`

## Suposições (o pedido não define estes pontos e não houve como perguntar)

- O projeto não tem guia de estilo (não existe `docs/arte/GUIA_DE_ESTILO.md`), então usei os padrões da skill: realista, médio, média, 2D.
- Formato: ilustração de cena 16:9 em 256×144, não sprite nem spritesheet. Não há animação, direções nem spritesheet.
- Pose: o cavaleiro está sentado no chão, de perfil 3/4 virado para a direita (olhando para o castelo), com as costas no tronco, o joelho de perto levantado e o antebraço apoiado nele. A perna de trás fica esticada. A espada está encostada na árvore.
- Armadura completa de placas, com elmo de viseira fechada (o rosto não aparece), pluma vermelha, tabardo azul com barra dourada e cinto de couro.
- Planos: a árvore e o cavaleiro ficam no plano médio; o campo florido de grama esmeralda (`E1 #50c878`) fica no primeiro plano; o caminho atravessa o prado até a vila, no pé da colina; o castelo com muralha ameada, duas torres de canto, torre de menagem, portão e bandeira fica no topo da colina. Uma trilha em zigue-zague sobe da vila até o portão.
- O fundo é menos saturado e mais frio (serra azulada, prado distante mais claro). A saturação alta fica no cavaleiro, no tabardo e nas flores.

## Paleta mestre (63 cores, rampas do claro para o escuro)

| material | cores |
| --- | --- |
| ceu | S0 #6fa0dc, S1 #8fb9e6, S2 #b0d0ee, S3 #d2e4f2 |
| nuvem | C0 #f2f6f8, C1 #d3e2ee |
| serra | F0 #b8d0c8, F1 #a3bfb8, F2 #8eaaa6 |
| colina | H0 #84b072, H1 #66925e, H2 #50784e, H3 #3d5e42 |
| pedra | K0 #b4b2ac, K1 #96959a, K2 #76788a, K3 #4e5066 |
| telhado | RL #b9705c, R0 #9a5a52, R1 #7a4648 |
| muro_vila | V0 #e0d2b0, V1 #bfae8f |
| caminho | P0 #f0d8a4, P1 #dcbc84, P2 #b8945e, P3 #8a6a44 |
| prado | M0 #9ad9a8, M1 #5fb07c, M2 #4ea372 |
| grama | E0 #8ef0b0, E1 #50c878, E2 #2ea65e, E3 #1b7f4c, E4 #10593a |
| casca | B0 #a07c5a, B1 #7a5a40, B2 #5a4030, B3 #3c2a24 |
| folha | G0 #b4d860, G1 #6aa845, G2 #44803a, G3 #2c5a30 |
| aco | A0 #f4f7fa, A1 #c8d2dc, A2 #9aa8b8, A3 #6c7a8e, A4 #46506a |
| tabardo | T0 #4470cc, T1 #2c4ca0, T2 #1e3270 |
| ouro | Y0 #f2cf5a, Y1 #c0963a |
| couro | L0 #a8744a, L1 #74492f |
| flores | FR0 #e8434f, FR1 #a8283c, FY0 #ffd84a, FY1 #d8a024, FV0 #8a5ad0, FV1 #5c3a94, FP #f58bbd, FO #ff9a3c (a flor branca usa C0) |
| contorno | O0 #2a1e2e |

Não há branco puro: o brilho especular do aço é `A0 #f4f7fa`. A sombra não usa preto puro.

## Como foi feito

`gerar_cena.py` (Python + numpy/scipy/Pillow, semente fixa 9) desenha a cena em índices da paleta, das camadas de trás para a frente:

1. céu em faixas com transição em xadrez 2×2;
2. nuvens;
3. serra distante;
4. colina com volume em domo;
5. castelo em colunas com luz à esquerda;
6. prado distante em campos com perspectiva;
7. vila;
8. prado próximo e primeiro plano;
9. caminho;
10. sombra da árvore;
11. árvore: tronco cilíndrico com estrias de casca e copa em tufos com luz local e global;
12. cavaleiro;
13. lâminas de grama e flores na frente.

O cavaleiro é montado sobre uma base de ossos (camada `camadas/ossos.png` e `cavaleiro_ossos_x8.png`), com juntas nas posições do cânone. As peças são cápsulas e polígonos sobre os ossos, e cada uma é sombreada pelo próprio campo de luz. Peças com menos de 6 px de largura saem com 2 tons. Em seguida o script aplica:

- oclusão: a peça de trás escurece 1 tom onde fica embaixo ou à direita de outra peça do mesmo material;
- limpeza de órfãos;
- limpeza de cantos em L;
- contorno seletivo: tom mais escuro do próprio material no lado da luz e `O0` no lado da sombra e embaixo.

## Checks rodados (`checks.json`, `painel_checks.png`, `painel_cavaleiro_x6.png`)

| check | resultado |
| --- | --- |
| tamanho / formato | 256×144, PNG RGB opaco; `cena_x4.png` 1024×576 nearest |
| paleta | 63 cores usadas, **0 fora da paleta mestre** |
| semitransparência | 0 px (imagem RGB). A camada `camadas/cavaleiro.png` só tem alpha 0 e 255 |
| silhueta (buracos) | **0 px** transparentes cercados pela silhueta do cavaleiro |
| linhas (cantos em L na silhueta) | **1,61 %** (3 de 186 px de borda, ≤ 2 %). Os 3 restantes ficam no degrau da lâmina da espada. A limpeza removeu 6 |
| órfãos internos do cavaleiro | 0 |
| valor entre materiais adjacentes | 61 pares de materiais que se tocam de fato na cena, medidos pelo tom dominante de cada lado da fronteira: **todos ≥ 12** (o menor é casca/couro, 13,7) |
| menor degrau dentro de cada rampa (tons usados) | o menor é prado, 13,9; os demais vão de 18 a 52. Não havia referência para comparar |
| proporção (cabeça 8 px) | topo→pelve 31,9 (alvo 32); topo→fossa do pescoço 10,3 (alvo 10,7); coxa 15,4 e 14,9 (alvo 16); joelho→sola 16,6 (alvo 16); cotovelo y 24 (alvo 25); ombros 15 px em 3/4 (alvo de frente 16). Todos os desvios são ≤ 1,1 px |
| sombra volumétrica | peitoral 21 %, elmo 27 %, braço 26 %, ombreira 34 %, coxa de perto 32 % (alvo ~25 %). Tabardo 12–14 %, por ser tecido com transição suave |
| painel cor / silhueta preta / cinza | gerado. A silhueta do cavaleiro sentado se lê em preto, e cavaleiro, tronco e grama se separam em cinza |

## Desvios e limitações conhecidos

- A joelheira fica toda num tom mais escuro (100 % de "sombra") porque está sob o antebraço apoiado e a oclusão a escurece. Não há brilho especular no joelho.
- Algumas peças finas (antebraço, canela) terminam com 3–4 tons, e não 2. Os tons extras vêm do contorno seletivo e da oclusão aplicados sobre os 2 tons de base.
- As peças de trás (perna esticada, braço de trás) ficam com 57–80 % em tons de sombra, porque usam a rampa deslocada para baixo e ficam atrás.
- Não gerei o `.aseprite` com camadas e tags, nem normal maps. Exportei só as camadas PNG `cavaleiro.png` e `ossos.png`. A soma "fundo + cavaleiro + frente" não foi verificada camada a camada, porque o fundo sem o cavaleiro não foi exportado separado.
- Não há registro em `docs/arte/skill-feedback.jsonl`, porque a instrução era não escrever fora desta pasta. Não há feedback do usuário nesta rodada.
- O brasão no peito foi removido porque ficava encoberto pelo braço e pela ombreira.
