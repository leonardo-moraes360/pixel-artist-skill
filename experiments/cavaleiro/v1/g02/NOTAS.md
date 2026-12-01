# Cavaleiro sob a árvore (g02)

`modo=realista · detalhe=médio · res=média (cavaleiro 60 px em pé / ~38 px sentado, cabeça 8 px) · tipo=2D side-view (cena estática) · paleta=própria (58 cores, 56 usadas) · luz=alto-esquerda · cena 240×160`

## Arquivos
- `cena.png`: 240×160, RGB, sem alfa
- `cena_x4.png`: ampliação 4× nearest
- `gerar_cena.py`: gerador (numpy + Pillow; `python -I gerar_cena.py`)
- `checks.py`: checks da seção 8.4; grava `checks.txt` e `painel.png` (cor | silhueta preta | cinza, 3×)
- `_indices.npy`, `_knight_mask.npy`: dados intermediários que `checks.py` lê

## Suposições (o usuário não respondeu perguntas)
- Não há guia de estilo para esta cena: usei os padrões da skill (realista, médio, resolução média, 2D).
- É uma ilustração de cena, não um sprite de jogo. Não fiz direções, animações nem `.aseprite` com `bones`.
- Os planos do pedido viraram profundidade: flores e grama esmeralda em primeiro plano (y ≥ 114). O cavaleiro e a árvore ficam no plano médio esquerdo. O caminho, a vila e a colina com o castelo estão ao fundo, menos saturados e mais frios.
- Cavaleiro em 3/4 virado à direita, com a viseira levantada (rosto visível), pluma vermelha e sobreveste azul com cinto dourado. Está com um joelho levantado e o antebraço apoiado nele, e a outra perna estendida. A espada e o escudo azul com cruz dourada estão encostados no tronco.
- Anatomia: cabeça de 8 px, cânone de 7,5 cabeças. Sentado, do topo da cabeça (y=96) até a pelve (y≈128) são 4 cabeças, e a coxa mede cerca de 2 cabeças.

## Paleta (nome: RGB)
- Céu: s0 (88,136,196) s1 (118,166,214) s2 (158,198,226) s3 (198,222,232). Nuvens: c0 (238,242,242) c1 (206,216,228)
- Colina: h0 (126,162,140) h1 (100,138,126) h2 (78,112,112)
- Castelo: k0 (196,198,206) k1 (156,160,176) k2 (116,120,142); telhado k3 (128,86,104); bandeira fl (204,72,64)
- Vila: v0 (222,206,180) v1 (172,152,134); telhados r0 (184,100,76) r1 (134,72,66)
- Campo médio: m0 (104,180,116) m1 (74,148,100) m2 (54,118,88)
- Caminho: p0 (220,192,142) p1 (184,152,110) p2 (142,112,86)
- Grama esmeralda: e0 (86,214,134) e1 (40,174,104) e2 (20,134,88) e3 (14,96,72) e4 (10,64,58), sem uso
- Casca: b0 (156,116,80) b1 (116,82,58) b2 (80,56,46) b3 (52,38,38)
- Folhagem: l0 (128,200,92) l1 (80,162,74) l2 (48,122,66) l3 (30,86,60)
- Aço: a0 (240,244,250) para brilho, a1 (192,202,216), a2 (140,152,174), a3 (94,102,130), a4 (58,62,88)
- Contorno: o (34,30,44)
- Sobreveste e escudo: t0 (82,124,204) t1 (54,86,162) t2 (36,56,114). Dourado: g0 (238,198,92) g1 (186,138,58)
- Pele: k_s0 (214,150,112) k_s1 (168,108,84). Couro: w0 (140,92,62), sem uso; w1 (96,62,46)
- Flores: fr (228,66,74) fy (250,216,82) fw (246,242,228) fv (170,102,204) fp (242,142,182) fo (246,152,62)

## Técnicas aplicadas
- Contorno seletivo no cavaleiro: o lado de baixo e o direito usam a cor de contorno `o`; o lado de cima e o esquerdo usam o tom mais escuro do próprio material. Há contorno interno a4 entre peças de aço sobrepostas (braço sobre coxa, joelheira, pernas).
- Cada peça tem uma massa de sombra no lado baixo-direito, com largura de 1 a 3 px conforme o tamanho da peça. A lâmina, com menos de 6 px, usa só 2 tons.
- Dithering xadrez só nas transições do céu, na base da colina e na faixa do campo; não usei dithering no metal.
- As texturas (casca, folhas) deslocam o pixel para o próximo tom distinto da rampa.
- Há sombra da árvore e sombra de contato do cavaleiro no chão.
- Perspectiva: as flores têm 1, 5 ou 13 px conforme a distância e se agrupam em manchas de cor. O caminho afunila e faz uma curva em S até a vila.
- A limpeza automática da silhueta tirou os doubles e o buraco acidental de 1 px.

## Checks da skill (saída de `checks.py`)
- **Paleta**: 56 das 58 cores usadas; nenhuma fora da paleta; nenhum pixel semitransparente (RGB, sem alfa). **OK**
- **Silhueta do cavaleiro**: 35 px de buraco. É o vão de grama entre a coxa levantada, a canela e a perna estendida, espaço negativo da pose sentada. Mantive de propósito, mas pelo critério literal da skill (0 buracos) é **FALHA declarada**. O buraco acidental de 1 px foi corrigido. A silhueta preta lê como figura sentada (ver `painel.png`).
- **Linhas**: 0 doubles em 279 px de borda (0,0%, limite 2%). Há também 16 blocos 2×2 com 3 px de borda em peças de 2 px de espessura (lâmina, pluma, ponta do pé), que não são doubles. A contagem ingênua, sem separar esses casos, daria 5,7%. **OK**
- **Valor** (diferença de luminância entre as bases, mínimo 12): aço×sobreveste 115,5; aço×pele 35,8 (era 7,6 na 1ª versão, corrigido escurecendo a pele); aço×casca 111,2; aço×grama 74,7; sobreveste×dourado 112,8; casca×grama 36,5; casca×folhagem 38,0; caminho×grama 68,7; caminho×campo 44,7; castelo×céu 17,7; castelo×colina 49,6; colina×céu 67,2; folhagem×céu 88,5. **OK**
- **Menor degrau dentro de cada rampa usada**: aço 39,0; sobreveste 28,5; grama 25,9; casca 19,9; folhagem 27,2. Não há referência para comparar.
- **Painel cor / silhueta / cinza**: `painel.png`.

## Não feito / pendências
- Não fiz `.aseprite` com camadas e `bones`, normal maps nem animação: é uma cena estática.
- Não verifiquei proporção com overlay; os marcos do cânone foram posicionados por coordenada no código.
- O braço apoiado no joelho fica pouco legível no tamanho nativo; um retoque manual ajudaria.
- Não registrei a rodada em `docs/arte/skill-feedback.jsonl`, porque a instrução foi escrever só nesta pasta.
