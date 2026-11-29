# g08: cavaleiro sentado sob a árvore

**Parâmetros resolvidos:**
`modo=realista · detalhe=médio · res=média (cabeça 7 px, cavaleiro em pé ≈ 52 px / 7,5 cabeças; sentado 37 px) · tipo=2D side-view (cena estática) · paleta=própria (60 cores) · cena 256×144 · luz alto à esquerda`

## Suposições (o usuário não foi consultado)
- Não há guia de estilo nem referência: modo, detalhe e resolução seguem os padrões da skill (realista, médio, média).
- O pedido é uma ilustração de cena, não um sprite de jogo. Por isso não entrego direções, animações, `.aseprite` com camada `bones` nem spritesheet. A anatomia segue o cânone pelas coordenadas do script: elmo y=88–95, gorjal 95–97, pelve y≈116 (4 cabeças).
- Tela 256×144 (16:9), ampliada 4× para 1024×576.
- Composição (de trás para frente): céu, serras frias à esquerda, colina com castelo fortificado no topo (muralha, 2 torres com telhado cônico, torreão com ameias e bandeira, muralha descendo a encosta), vila no pé da colina (12 casas e torre de igreja), caminho de terra que sai da borda inferior e afina até a vila. Árvore e cavaleiro ficam no segundo plano, à esquerda, e o campo florido esmeralda ocupa o primeiro plano.
- Detalhes inventados para a narrativa: capa vermelha, pluma, espada cravada no chão ao alcance da mão e escudo vermelho com cruz dourada encostado na árvore. Pose: costas no tronco, joelho da frente levantado com o braço apoiado nele e a outra perna estendida.
- Elmo fechado com viseira. O rosto não aparece, porque com cabeça de 7 px não se leria.

## Paleta (60 cores, todas usadas)
- Céu: sky0–sky3, nuvem, sombra da nuvem. Serras: mtn_hi, mtn. Colina: hill_hi, hill, hill_sh.
- Castelo: cs_hi, cs, cs_sh, cs_dk, croof, croof_sh, flag. Vila: vw, vw_sh, vr, vr_sh.
- Campo médio: mg_hi, mg, mg_sh. Caminho: p_hi, p, p_sh, p_dk.
- Grama esmeralda: em_hi (96,214,140), em (38,170,104), em_sh (20,122,86), em_dk (12,78,68).
- Árvore: b_hi, b, b_sh, b_dk (casca) e l_hi, l, l_sh, l_dk (folhas).
- Armadura: st_w (especular), st_hi, st, st_sh, st_dk, ol (contorno). Vermelho: r_hi, r, r_sh. Ouro: g_hi, g, g_sh.
- Flores: fl_y, fl_m, fl_v, fl_w, fl_o, fl_m_sh, fl_v_sh.

Os valores RGB exatos estão no dicionário `PAL` de `gerar_cena.py`.

## Checks (por código, `checks.json`)
| Check | Resultado |
| --- | --- |
| Cores fora da paleta | 0 (60 usadas / 60 definidas) |
| Pixels semitransparentes | 0 (PNG RGB, sem alfa) |
| Buracos na silhueta do cavaleiro | 0 (vãos de 1 px fechados pelo script) |
| Cantos em L na borda do cavaleiro | 2/151 = 1,3% (limite 2%) |
| Luminância entre materiais adjacentes (≥ 12) | aço/vermelho 57, aço/casca 78, capa/casca 20,7 (era 1,2 na 1ª passada; corrigido mudando a paleta), aço/grama 32, grama/caminho 51, castelo/céu 15, castelo/colina 22, flores/grama 21–118 (violeta era 8,7; corrigido para 28,7) |
| Menor degrau dentro das rampas | aço 36,8 · vermelho 31 · casca 17,3 · folha 30 · esmeralda 30 · caminho 30 · pedra 35,7 |
| Saturação por plano (média HSV S) | fundo (y<86) 93 · castelo 52 · primeiro plano 182 (o fundo é menos saturado, como pede a skill) |

Exceção registrada: folha/esmeralda tem diferença de luminância de 2,6. As duas não se encostam (a copa termina em y≈66 e o campo começa em y≈86), então não é material adjacente. O matiz das folhas é mais amarelado.

Painel de conferência: `painel.png` (cor | silhueta preta do cavaleiro | cinza) e `cavaleiro_x6.png`.

## Técnicas aplicadas
- Sombra volumétrica por peça: ~28% do lado oposto à luz (direita/baixo). Peças com menos de 6 px de largura ficam com 2 tons.
- Contorno seletivo no cavaleiro: tom mais escuro do material na borda iluminada e `ol` na borda direita/de baixo.
- Oclusão entre peças do mesmo material (perna da frente sobre a de trás). A perna de trás usa a rampa deslocada um tom para baixo.
- Dither esparso só onde há textura: folhagem, mato da colina e transições do céu (xadrez de 1 linha). Nada de dither no metal.
- Branco quase puro (`st_w`) só em 5 brilhos especulares da armadura e do escudo.
- As flores mudam de tamanho com a profundidade: cruz de 5 px perto, 2 px no meio, 1 px longe.

## Limitações / não feito
- Sem `.aseprite` com camadas e `bones`: a cena saiu direto em PNG por script.
- A silhueta do cavaleiro sentado se lê (elmo, joelho levantado, perna estendida), mas o braço sobre o joelho e a coxa se fundem um pouco em massa cinza no tamanho nativo.
- O galho da copa ficou curto e os aglomerados de folhas são um tanto regulares.
- O registro em `docs/arte/skill-feedback.jsonl` (seção 9) não foi feito, porque as instruções proíbem escrever fora desta pasta.
- Nenhum feedback do usuário até agora.
