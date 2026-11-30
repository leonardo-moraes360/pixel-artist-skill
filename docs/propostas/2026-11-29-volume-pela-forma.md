# Proposta (aprovada e aplicada): volume pela forma — seis regras de desenho 2D tiradas do protótipo 3D

**Status:** aprovada e aplicada em 2026-11-29 (plugin 0.10.0): 60 e 61–63 na §6, 64 e 66 na §6 (materiais), 65 na §3,
checks no §8, 67 em `tools/volume.py` e §10.
**Origem:** o dono reclamou várias vezes de "flat" no cavaleiro hiper-realista: anatomia e proporção não respeitadas, rosto que parece real mas não humano, ombreiras e joelheiras que parecem círculos e elipses, sem sombra e volume nos limites. Um protótipo com o personagem modelado em 3D (funções de distância, render 8×, redução para a grade nativa: `geracoes/prototipo_3d/` e `geracoes/cavaleiro_3d/`) eliminou o flat. O dono disse que esse protótipo, apesar de não ser 100% pixel art, "eliminou 100% do flatness", e pediu que a skill **não dependa de modelos 3D**: o 3D serve para mostrar as features certas, e a skill deve ensinar o desenho 2D a reproduzi-las.

## Causa do flat no gerador 2D
Cada peça era um contorno 2D (elipse, cápsula, polígono) com o volume inflado a partir da borda (normal calculada pela distância à borda). O sombreamento seguia o contorno, e não a forma; nenhuma peça projetava sombra em outra; o rosto era montado pixel a pixel por coordenada. As métricas que tentei antes (tons, maior cor, planos, cor quebrada por janela, correlação com a distância à borda) não pegaram esse defeito.

## Ablação: o que cada feature faz
Mesma cena e mesmo personagem 3D, desligando uma feature por vez (`geracoes/cavaleiro_3d/ablacao.png`). Impacto = diferença média de L* em relação à versão completa.

| variante | impacto | onde | o que se perde |
| --- | --- | --- | --- |
| normal inferida do contorno 2D | 6,4 (aço 9,6) | todas as peças | cada peça vira "biscoito": anel escuro em volta e miolo claro. É o flat descrito pelo dono e a única variante em que o pillow do pixely v0.3 sobe (0,070 → 0,104) |
| sem oclusão ambiente | 6,3 (pés 10,1, mãos 7,5) | encaixes e contatos | as peças parecem coladas, sem encaixe |
| sem reflexo do ambiente no metal | 4,4 (pernas 7,9) | aço | o volume fica, mas o aço vira plástico cinza fosco |
| sem sombra projetada entre peças | 3,3 (4,5 nas sobreposições) | sobreposições | as peças flutuam e a ordem de profundidade some |
| sem espessura e borda dobrada | 8,4 nas lâminas | ombreira, gorjal, escarcela | a ombreira vira cúpula lisa |
| cabeça antiga, 2D por coordenada | 13,0 no rosto | rosto | o rosto volta a ser um recorte de perfil |

Medida que separa a primeira variante: coerência da orientação do gradiente de valor dentro de cada peça (tensor de estrutura em L* suavizado). Com volume pela forma, o gradiente fica alinhado ao eixo de cada sólido (0,51–0,61); com volume inflado do contorno, fica radial (0,38).

## 60. Construção por sólidos (§3 e §6, antes da ordem de construção)
A partir de `realista`, cada peça do personagem é um **sólido com eixo** antes de ser uma mancha de cor: cilindro afunilado (braço, antebraço, coxa, canela, dedo), esfera ou cúpula (ombro, joelho, crânio), caixa chanfrada (tórax, pelve, mão), cone (bico do sabatão, elmo). Os sólidos seguem as massas anatômicas, não tubos de raio constante: coxa mais larga em cima e com a massa do quadríceps na frente, panturrilha atrás, antebraço mais largo perto do cotovelo. Os eixos saem dos ossos (§5) e a profundidade de cada junta é declarada (o que aponta para a câmera encurta, §3 Escorço).
- Com isso, a forma não sai do contorno: o contorno é consequência do sólido visto de um ângulo.
- Comprimentos dos sólidos conferidos contra o cânone em 3D, não só na projeção (no protótipo, coxas e ombros saíram mais curtos que o cânone e os membros leram como tubos de robô).

## 61. Valor pela forma, desenhado por seções transversais (§6, regra de sombreamento)
O valor varia **através** do eixo de cada sólido e quase não varia ao longo dele. A faixa de luz corre paralela ao eixo, deslocada para o lado da luz, a ~25–35% da borda iluminada; o terminador segue a curvatura da seção; a borda do lado da luz fica clara (não há anel escuro em toda a volta). Desenhe mentalmente, ou em camada guia, 2–3 seções transversais por peça e tire os valores delas.
- Proibido inferir o volume pela distância à borda da máscara (é pillow shading disfarçado).
- **Check:** coerência da orientação do gradiente de L* dentro de cada peça de ≥ 60 px **≥ ~0,5** (abaixo de ~0,4 indica volume inflado do contorno); e o `pillow` do pixely não sobe em relação à versão anterior.

## 62. Oclusão em cavidades e contatos (§6)
A 2–4 px de toda junção interna (axila, entre dedos, sob o queixo, gorjal sobre o peito, cotovelo, joelho, pé no chão, costas no tronco), as **duas** superfícies escurecem gradualmente, ~6–8 L* abaixo da mediana de cada peça.
- **Check:** na faixa de 2–4 px de cada junção, L* médio ≥ 6 abaixo da mediana de cada peça; no contato com o chão, a faixa escura existe nas duas superfícies.

## 63. Sombra projetada entre peças sobrepostas (§6, junto da sombra projetada no chão)
Toda peça que fica na frente de outra projeta sombra nela, do lado oposto à luz (luz do alto à esquerda: embaixo e à direita da borda da peça da frente), com largura ≈ altura do degrau entre as peças (1–4 px nesta escala) e contornando a forma da borda. Nas bordas voltadas para a luz não há sombra.
- **Check:** na faixa de 1–4 px abaixo/à direita de cada borda de sobreposição, L* ≥ ~4 abaixo do resto da peça de baixo; a faixa simétrica acima/à esquerda não escurece.

## 64. Lâminas com espessura e borda dobrada (§6, materiais: metal)
Peça articulada (ombreira, gorjal, escarcela, sabatão, cotoveleira) tem, em cada lâmina: 1 px de filete claro no rolo (topo da borda, voltado para o céu ou para a luz), 1 px de sulco escuro logo abaixo e um degrau para fora em relação à lâmina de baixo (perfil em dente de serra). No máximo 3 lâminas de ≥ 6 px por peça na escala de cabeça ~34 px; mais que isso vira listras regulares (no protótipo, 5 lâminas leram como mola).
- **Check:** numa linha que atravessa as lâminas, a sequência claro→escuro se repete na mesma ordem em cada borda, uma vez por lâmina, com faixas de ≥ 6 px entre elas.

## 65. Cabeça por marcos anatômicos e planos do rosto (§3)
O rosto é montado por marcos e planos, não pixel a pixel por coordenada: crânio, arco da sobrancelha, órbitas recuadas com pálpebras, maçãs, ponte e ponta do nariz com asas, lábios com volume, queixo, mandíbula, orelha, pescoço com o esternocleidomastoideo. Proporções clássicas: olhos na metade da cabeça (0,48–0,50), vão entre os olhos = 1 olho, base do nariz na metade entre olhos e queixo, boca a 1/3 entre nariz e queixo, orelha entre sobrancelha e base do nariz. Planos de luz e sombra próprios: testa, sombra da órbita, nariz com lado claro, lado escuro e sombra projetada, maçã acesa, sombra sob o lábio, linha da mandíbula. Cabelo e barba como volume com mechas irregulares.
- **Check:** proporções a ±1 px no tamanho nativo; `regioes.py` no rosto com ≥ 2 manchas de ≥ 3 px em luz e sombra e maior mancha ≤ ~50%.

## 66. Reflexo do ambiente no metal polido (§6, materiais: metal; complementa a assinatura de superfície do aço)
Em cada peça de aço, de cima para baixo: faces de cima claras e azuladas (céu), faixa escura do horizonte na virada da curvatura, faces de baixo com tom do chão (verde no campo), um especular pontual. Reduza o contraste do reflexo em peça pequena para não virar listras (no protótipo, 0,62 funcionou). O reflexo separa metal de plástico, mas não cria volume sozinho: ele vem depois das regras 60–63.
- **Check:** cada peça de aço com > 60 px tem pixels com L* > ~80 e < ~25; a faixa escura fica no meio da curvatura, não na borda; as faces de baixo puxam para o tom do chão.
- Ajuste no check de cor quebrada (item 58): no metal polido, o desvio de L* por janela 4×4 pode chegar a ~15, porque o quase-preto ao lado do quase-branco é a própria assinatura do material.

## 67. Ferramenta e 3D opcional (§10)
- `tools/volume.py`: recebe a cena e a máscara de peças (com os pares de sobreposição e de junção) e mede, por peça, a coerência de orientação (61), a oclusão nas junções (62), a faixa de sombra das sobreposições (63) e os extremos de valor do metal (66).
- 3D é opcional e serve só para conferir a forma: um modelo simples por funções de distância, renderizado e reduzido, mostra onde caem a faixa de luz, as sombras entre peças e a oclusão. A arte final segue as regras 2D acima e não depende do modelo.
- Limites calibrados em uma cena; revisar com as próximas rodadas e com os votos.

## Próximo teste
Redesenhar o cavaleiro vertical **em 2D**, sem o modelo 3D, seguindo 60–66 (sólidos com eixo e massas anatômicas, valor por seções, oclusão, sombra entre peças, lâminas, rosto por marcos), medir com `tools/volume.py` e `regioes.py`, e comparar com o cavaleiro 3D e com a versão 2D anterior.

## Nota da aplicação (2026-11-29)
O limite numérico da regra 61 (coerência ≥ ~0,5) não entrou. Reimplementei a medida em `tools/volume.py` e testei nas
variantes da ablação: a coerência do tensor de estrutura deu 0,75 com volume inflado do contorno contra 0,77 na versão
completa; o alinhamento do gradiente com o eixo e o perfil da seção transversal também não separaram. O número 0,38 do
relatório da ablação não foi reproduzido (o código dele não ficou salvo). A regra 61 entrou como regra de construção, com
conferência no zoom ×4 e o `pillow` do pixely sem subir. Nos checks de junção, sobreposição e metal, a ferramenta separa o
2D antigo do 3D na sombra entre peças (2D: lado da sombra +3 a +12 L*, sem sombra; 3D: −6 a −30), mas os limites
(junções ≥ 6 L*, metal > 80 e < 25) reprovam também o 3D em boa parte das peças e precisam de calibração.
