---
name: "pixel-artist"
description: "Use ao criar ou revisar pixel art de jogos (personagens, NPCs, tiles, props, animações, spritesheets) em modo chibi, realista ou hiper-realista, para Aseprite e engines 2D/2.5D."
---

# Pixel artist

## 1. Parâmetros do pedido

Todo pedido é resolvido nos parâmetros abaixo. Use o que o usuário disse; o que faltar vem do guia de estilo do projeto; se nem ele definir, use o padrão marcado (*) e declare a suposição — exceto o que a `criatividade` manda explorar.

| Parâmetro | Valores |
| --- | --- |
| Modo | `chibi`, `realista`*, `hiper-realista` |
| Detalhamento | `baixo`, `médio`*, `alto`, `complexo` |
| Resolução | `baixa`, `média`*, `alta` |
| Tipo | `2D`*, `2.5D`, `cena` (ilustração com vários planos) |
| Criatividade | `baixa`* (assets de jogo), `média`, `alta` (padrão para `tipo=cena`) |
| Ferramenta | Aseprite (base de ossos) |

Antes de produzir, publique a linha de parâmetros resolvidos, por exemplo:
`modo=realista · detalhe=alto · res=alta (96 px) · tipo=2D top-down · paleta=projeto (24 cores) · criatividade=baixa`.

### Modo (proporção em cabeças)

| Modo | Altura | Características |
| --- | --- | --- |
| chibi | 2–3 cabeças | Cabeça ≈ tronco+pernas; olhos grandes na metade inferior do rosto; mãos e pés simplificados; ombros ≈ 1 cabeça. |
| realista | 7–7,5 cabeças | Cânone da seção 3; anatomia simplificada em massas (tórax, pelve, coxas). |
| hiper-realista | 7,5–8 cabeças | Cânone da seção 3 com musculatura, dobras de tecido, materiais distintos (pele, metal, couro) e luz com reflexo e oclusão. |

### Detalhamento

| Nível | Rampa por material | Técnicas |
| --- | --- | --- |
| baixo | 2–3 tons | Contorno completo, sombreamento cel (2 tons, transição dura), sem dithering, sem AA. |
| médio | 3–4 tons | Contorno seletivo, luz única, hue-shift leve, sombreamento cel com 1 tom intermediário. |
| alto | 4–6 tons | Hue-shift, AA manual pontual em curvas e diagonais, textura de material, sombreamento suave. |
| complexo | 6+ tons | Dithering controlado (só em superfícies texturizadas), AA manual, sub-pixel na animação, detalhes secundários (costuras, reflexos), normal maps. |

### Resolução (altura do personagem em pé)

| Nível | Altura | Uso |
| --- | --- | --- |
| baixa | 16–32 px | Tiles 16 px, mapas, multidões |
| média | 48–64 px | Personagem jogável comum |
| alta | 96–128+ px | Retratos, chefes, cutscenes |

### Compatibilidade

Nem toda combinação cabe em pixels. Se o pedido for incompatível, avise e proponha a alternativa mais próxima antes de desenhar:
- `realista` exige ≥ 48 px (abaixo disso a cabeça fica com < 7 px e o rosto não se lê).
- `hiper-realista` exige resolução `alta` e detalhamento `alto` ou `complexo`.
- `complexo` em resolução `baixa` vira ruído: reduza para `médio`.
- `chibi` funciona em qualquer resolução.

### Tipo

- **2D**: side-view ou top-down; 4 direções (`down`, `up`, `left`, `right`) por padrão; `left` pode ser espelho de `right` se o design for simétrico.
- **2.5D**: identifique qual é. Isométrico usa linhas 2:1 (2 px horizontais por 1 vertical) e 8 direções. Billboard em engine 3D alinha pixels por unidade e a altura do billboard ao tile. Em ambos, mantenha o ponto de pivô nos pés.
- **cena**: pedido de ilustração composta (vários planos, cenário, personagem como parte da composição). Padrão `detalhe=alto`; a resolução é a da cena (ex.: 320×180 ou 256×144), não a altura do personagem; declare na linha de parâmetros `tipo=cena (N planos)` e siga a seção Cena da §6.

### Criatividade

Os padrões da skill dão consistência e, sozinhos, levam sempre à mesma solução (10 gerações independentes de uma cena saíram com a mesma composição). A `criatividade` diz o que o pedido deixou em aberto deve ser **explorado** em vez de preenchido pelo padrão:
- `baixa` (padrão para sprites, tiles, props, UI e qualquer asset de jogo): padrões e guia de estilo decidem o que faltou.
- `média`: explora composição e detalhe narrativo; luz e paleta seguem o padrão.
- `alta` (padrão para `tipo=cena` e ilustração): explora composição, ponto de vista, momento e luz, clima de paleta, escala e detalhe narrativo, e quebra padrões conscientemente (§6).
- Nunca varia: o que o usuário pediu explicitamente, o guia de estilo (paleta mestre, tile, resolução, luz do jogo) e a consistência com os assets existentes. Declare na linha de parâmetros o que foi variado.

## 2. Antes de desenhar

1. Leia o guia de estilo do projeto (ex.: `docs/arte/GUIA_DE_ESTILO.md`, `DESIGN.md`) e as referências anexadas. A referência do usuário prevalece sobre padrões anteriores.
2. Inspecione assets e scripts geradores existentes para manter nomes, tamanhos, grade, pivô e layout de spritesheet.
3. Se houver referência, produza a **ficha de referência** (seção 4) antes de qualquer pixel.
4. Se não houver guia, proponha um (tile, paleta, modo, resolução, luz) e peça aprovação antes de produzir em escala.
5. Paleta mestre: todas as cores do projeto saem de uma única paleta, definida e testada num esboço antes da arte final; nunca escolha cor a olho, nem tons ligeiramente diferentes para o mesmo material em sprites diferentes. Faixas de referência: 4–8 cores (retrô restrito), 16 (retrô equilibrado), 32–64 (moderno coeso); acima de ~128 a arte deixa de se comportar como pixel art. Quantize tudo à paleta antes de salvar: gradientes, luz e textura podem ser calculados em float, mas a imagem final contém só cores da paleta mestre; confira por código o número de cores distintas do PNG. Cores a meio caminho entre tons da rampa viram ruído de paleta. Em cena, a paleta mestre fica em ≤ 64 cores, salvo justificativa declarada: tons a mais viram gradiente e a arte perde a leitura de pixel art.

- Piso de volume por tipo de asset (declare a contagem alvo na linha de parâmetros; confira por código, ex.: `len(np.unique(img, axis=0))`, antes de aprovar — não confie na declaração): sprite/prop/personagem ≥ 16 cores (rampa ≥ 4 por material, ≥ 8 tons totais); tile ≥ 12 cores (rampa ≥ 4–5 por terreno); cena ≤ 64 cores, com ≥ 24 cores e ≥ 2 tons por material nos planos próximos. Abaixo do piso, o volume está chapado: adicione rampas e variações por peça/material antes de aprovar, sem ajuste global da imagem.
6. Compare a escala com um sprite de referência do projeto (normalmente o protagonista) para manter proporções coerentes entre personagens, props e tiles.
7. Com `criatividade` `média` ou `alta`, **divirja antes de convergir**:
   1. Escreva de 3 a 5 **roteiros de cena** curtos que montam e descrevem a cena a partir do pedido, cada um fixando enquadramento, ponto de vista, momento e luz, clima de paleta, escala do personagem, um padrão a quebrar (§6) e **um detalhe que conte uma história**. Varie o roteiro, não só a imagem: cada roteiro vira o prompt da arte daquela variante (pedido original + roteiro). `tools/roteiro.py` sorteia roteiros afastados entre si e monta os prompts; trave com `--fixar` o que o pedido ou o guia já definiram.
   2. **Detalhe narrativo:** um elemento concreto, específico do pedido, que conte o que aconteceu antes ou depois do instante desenhado; lê no tamanho nativo e não compete com o ponto focal. Categorias para variar: marca do tempo (o elmo virando ninho de pássaro), natureza tomando conta (flores enroscadas na espada), companheiro inesperado (um corvo no ombro), rastro de ação recente (escudo amassado, flecha cravada no tronco), objeto pessoal (uma carta no colo), contraste de escala (uma joaninha na manopla), elemento em movimento (pétalas levadas pelo vento).
   3. Desenhe uma **miniatura** de cada roteiro: só silhueta e 3–4 valores, pequena (ex.: 48×27 para uma cena 16:9).
   4. Escolha por critérios declarados — silhueta legível, ponto focal claro, leitura em cinza e distância da solução óbvia — ou, com o usuário presente, mostre as miniaturas lado a lado e deixe-o escolher ou combinar. Só então siga a §6.

## 3. Anatomia: cânone de 7,5 cabeças

Respeitar proporção e anatomia é obrigatório em todos os modos. Para `realista` e `hiper-realista`, use este cânone (unidade = altura da cabeça, medida do topo ao queixo):

**Cabeça (por bissecções sucessivas)**
- Linha dos olhos: metade da cabeça.
- Base do nariz: metade entre olhos e queixo.
- Encontro lábio/queixo: metade entre nariz e queixo.

**Tronco (o trecho mais estável entre pessoas; acerte-o primeiro)**
- Largura dos ombros: 2 cabeças (homem); ~1,75 (mulher).
- Fossa do pescoço: ≈ 1⅓ cabeça do topo.
- 2 cabeças: linha dos mamilos.
- 3 cabeças: umbigo.
- 4 cabeças (+ um pouco): base da pelve / virilha. Do topo até a base da pelve cabem ~6 círculos de metade da cabeça.
- Fossa do pescoço → base da pelve, dividido ao meio: 10ª costela e linha do bíceps; metade inferior subdividida: crista ilíaca, depois trocânter maior.
- Pulso na altura da base da pelve (braço relaxado).

**Pernas**
- Da base da pelve, ~4 cabeças até a sola.
- Metade desse trecho: base da patela (joelho).
- Da patela ao chão, divida em terços e o terço inferior ao meio: tornozelo.

**Conversão para pixels**
- `cabeça_px = altura_px / n_cabeças`, arredondado para inteiro; ajuste a altura total em vez de usar meia cabeça fracionada.
- Em resoluções baixas, preserve na ordem: largura de ombros, cintura/pelve, joelho, olhos. Marcos menores podem colapsar no mesmo pixel.
- Ao mudar de modo ou de proporção, refaça a anatomia inteira (cabeça, rosto, ombros, pelve, joelhos, mãos, roupas). Não apenas estique membros.
- Pernas e braços variam entre personagens; o tronco (cabeça→pelve ≈ 4 cabeças) varia pouco. Variações de biotipo vão nos membros, largura e massa, não no tronco.

**Pose** (o cânone cuida da proporção; a pose precisa de regras próprias)
- Linha de ação: uma curva clara do tronco à cabeça define a pose; desenhe-a na camada `bones` antes de qualquer peça.
- Peso e apoio: marque os pontos de contato (pelve no chão, costas num tronco, pés, mão no joelho) e faça o corpo responder a eles: a coluna curva contra o apoio, os ombros caem, o peso afunda grama ou roupa no contato.
- Ângulos plausíveis: articulações com ângulo de verdade (joelho dobrado de 60° a 120°, quadril aberto, cotovelo apoiado); nenhum membro reto e paralelo a outro sem motivo.
- Escorço: o que aponta para a câmera encurta (coxa vista de frente, antebraço estendido para o observador); o que se afasta afina. Confira com o ponto de vista do roteiro.
- Assimetria e sobreposição: braços e pernas em posições diferentes; ordem de sobreposição clara (o da frente cobre o de trás) e espaço negativo entre membros para a silhueta ler.
- Check: overlay dos ossos na resolução nativa — linha de ação visível, pontos de apoio encostando em algo, ângulos nas faixas acima, segmentos dentro do cânone (±1 px) já considerando o escorço.

## 4. Referências: ficha de referência

Quando o usuário passar uma referência, extraia as features generalizáveis e registre-as antes de desenhar.

**Meça, não estime.** Com a imagem disponível, extraia a ficha por código e rode **o mesmo extrator** na referência e em cada versão gerada (`tools/extract.py`, seção 10): segmentação por material a partir das rampas da ficha; por material, histograma de níveis, direção da luz, fração de transições suaves e largura das bandas; contorno (luminância e cores da borda); marcos do rosto e dos pés. Estimar a olho erra até o básico: na raposa do experimento, a luz parecia vir do alto à esquerda, e a medida mostrou que vinha de cima.

- **Paleta**: cores únicas (extraia por código quando a imagem estiver disponível), número de cores, rampas por material, direção do hue-shift, cor de sombra e de contorno. Atribua a cada cor da rampa o seu **papel** (highlight, base, sombra, sombra profunda, contorno) amostrando a região onde ela aparece; a contagem de pixels sozinha não diz qual tom é a sombra principal.
- **Proporção**: número de cabeças, largura de ombros, marcos anatômicos visíveis.
- **Pixel**: tamanho do personagem, espessura e cor do contorno (uniforme ou seletivo), uso de AA, dithering. Descreva cada padrão de textura pela forma da célula, tamanho em px e deslocamento entre linhas (ex.: "tricô em tijolinho 4×3, deslocamento de 2 px"), não só como "textura".
- **Luz**: direção, número de fontes, intensidade do contraste e largura da massa de sombra por peça (em % da largura da peça; rosto e peças finas costumam ter sombra mais curta que cauda e roupa).
- **Silhueta e forma**: formas dominantes, exageros de estilo.
- **Animação** (se houver): número de frames, timing, squash/stretch.

Separe na ficha o que é **generalizável** (paleta, regras de luz, proporção, técnicas) do que é **específico** da obra (personagem, logotipo, design reconhecível). Reaproveite o generalizável; não reproduza personagens, mascotes ou artes protegidos de terceiros. Originalidade é recombinar princípios (paleta, luz, técnica), não composição e personagem: confira que o resultado não é quase-cópia da referência (distância de dHash e da silhueta em baixa resolução contra as referências usadas).

Referência não é dado: imagem apenas visível (Pinterest, repostagens, buscas de imagem) pode orientar o estilo, mas não vira dataset, ajuste de modelo nem asset distribuído. Para dataset, só fontes com licença por item (CC0, CC BY, CC BY-SA, OGA-BY, GPL), com autoria e licença registradas por item; licenças NC e ND ficam de fora.

## 5. Aseprite com base de ossos

O Aseprite não tem rig esquelético nativo; a "base de ossos" é uma estrutura de camadas:

- `bones` (camada guia, não exportada): esqueleto em linhas de 1 px com juntas marcadas (cabeça, fossa do pescoço, ombros, cotovelos, pulsos, pelve, joelhos, tornozelos) nas posições do cânone. Anime primeiro os ossos em cada frame-chave.
- `body_*`: partes separadas por segmento (cabeça, tronco, braço_sup, antebraço, mão, coxa, canela, pé), desenhadas sobre os ossos para permitir reuso entre frames.
- `cloth_*`, `fx`: roupas e efeitos acima do corpo.
- Tags de animação por estado (`idle`, `walk`, …); slices para pivô quando a engine usar.
- Para animação esquelética real (Spine, DragonBones, Skeleton2D da engine), exporte as partes separadas com os pivôs nas juntas.
- Quando houver Aseprite CLI ou scripts Lua no projeto, use-os para export reproduzível (`aseprite -b`), sem alterar caminhos existentes.
- Se o Aseprite estiver só na máquina do usuário e não houver shell nela, entregue as camadas como PNG (uma por peça, mais `bones` e detalhes/contorno) e um `build.lua` que monta o `.aseprite` com `aseprite -b --script build.lua`. Verifique por código que a soma das camadas recompõe o sprite final.
- Detalhes desenhados à mão (dobras, costuras, marcas) pertencem a uma peça: recorte-os pela máscara dessa peça e desenhe-os na ordem de profundidade dela, nunca numa passada global por cima de tudo. Verifique por código que nenhum pixel de detalhe fica fora da união das peças: detalhe em coordenada fixa vira buraco ou franja quando a forma muda.
- Área de cor própria dentro de uma peça (interior da orelha, ponta da cauda, focinho) é **peça** do material certo, não detalhe pintado com cor fixa: só assim ela entra no ajuste de forma e no sombreamento.

## 6. Regras de estilo

**Ordem de construção** (em passadas, conferindo a 100% a cada passada):
1. Silhueta e pose: precisa ser reconhecível toda preta.
2. Direção da luz, uma só para todos os sprites: a medida na referência; sem referência, alto à esquerda.
3. Cores base chapadas.
4. Sombras, depois highlights, depois tons intermediários.
5. AA manual, textura, brilhos especulares e limpeza (doubles, órfãos).

**Padrões a questionar** (com `criatividade=alta`, quebre pelo menos dois de forma consciente e declare quais, desde que o guia de estilo não os fixe): luz do alto à esquerda; perfil virado para a direita; objeto centralizado; horizonte no meio; árvore ou massa principal emoldurando a lateral esquerda; caminho entrando pela borda de baixo. A quebra serve à composição; não é aleatória. Espelhar a composição padrão não conta como quebra: o padrão a quebrar é o que o roteiro sorteou (`tools/roteiro.py`), e a posição da massa principal varia entre os roteiros.

**Linhas e curvas**

- Contorno por máscara: gere `outline = dilate(silhueta, 1) & ~silhueta` (silhueta preenchida na cor de contorno + inset de 1 px para o interno) em vez de traços desenhados; strokes em segmentos/retângulos de 1 px geram cantos em L e doubles na borda. A diagonal 1 px só usa passos cardinal/45°; degrau em L fora de AA de curvas é double. Não duplicar o check de cantos em L (≤ 2% sem referência; razão gerado/referência ≤ 1,0× com referência), que já está em §8.
- Linhas de 1 px sem "doubles" (pixels redundantes em L que engrossam o traço); espessura constante em toda a peça.
- Diagonais com degraus de tamanho constante (1:1, 2:1, 3:1); curvas com sequências de degraus que crescem e diminuem de forma monotônica e simétrica (ex.: 1-1-2-3-2-1-1), nunca erráticas (ex.: 3-2-1-4).

**Cor e valor**
- Saturação consistente; saturação alta só no ponto de foco; fundos e planos distantes menos saturados e mais frios (cores quentes avançam, frias recuam).
- Contraste de valor antes de matiz: a sombra pode usar qualquer cor da paleta desde que o valor funcione. Confira em escala de cinza.
- Branco puro só em brilhos pontuais.
- Material: metal com contraste alto e brilho especular pontual; tecido e pele com transições suaves e pouco brilho.

**Sombreamento e técnicas**

- Receita procedural (Pillow/numpy): monte cada peça como silhueta cheia na cor de contorno → preenchimento interno com inset de 1 px (base) → banda de luz no lado da fonte (~30–40% da peça) → banda intermediária → massa de sombra no lado oposto (~25% da peça; ~10–15% no rosto) → pontas de textura. Nunca sobreponha linhas de 1 px em ângulo reto ou em segmentos sobrepostos (vira L duplo). Antes de salvar: cada peça tem ≥ 3 tons distintos (se ≤ 2, acrescente banda de meio-tom) e nenhuma textura/dithering por pixel isolado fora de célula coerente (2–5 px, blocos, aglomerados) — pixels aleatórios soltos em área plana viram chuvisco e caem no crítico pixely. Sem ruído por pixel no campo de sombra: degraus monotônicos quantilizados na rampa da peça, não gradiente contínuo + ruído.
- Proibido pillow shading (sombra contornando a borda e luz no centro, sem fonte de luz).
- Projete a sombra em vez de pintá-la: calcule por peça um campo contínuo (normal da forma, profundidade até a borda, posição na peça e oclusão por **outros** objetos acima; partes do mesmo corpo não se sombreiam por proximidade), na área **visível** da peça, e quantize nos tons da rampa com a distribuição de tons que a referência usa naquela região. O volume vem das bandas estreitas de meio-tom entre luz e sombra.
- Sombra sempre dentro da rampa: nunca sombreie multiplicando ou ajustando RGB em float na imagem toda (gera cores fora da paleta e apaga a rampa). Calcule o campo de sombra por peça, quantize cada pixel para o tom mais próximo da rampa daquela peça e confira por histograma local que a sombra não migrou.
- Ao copiar a distribuição de tons da referência para uma peça, exclua da contagem as áreas que viram detalhe desenhado (olhos, boca, marcas): senão a cota escura do detalhe é gasta no material e aparece como mancha (na raposa, a mancha no topo da cabeça vinha das pálpebras).
- Dithering com moderação: xadrez 2×2 ou pontos espalhados, para gradiente ou textura em tecido, pedra, pelo áspero; nunca em superfícies lisas (pele, metal polido).
- Textura gerada por código desloca o pixel para o próximo tom *distinto* da rampa, nunca para um índice fixo: rampas com tons repetidos (highlight = base) fazem a textura sumir sem erro aparente. Depois de mudar uma rampa, confira se as texturas continuam visíveis.
- AA manual só em curvas e diagonais, com tons intermediários da rampa; evite em resoluções `baixa` e em estilos retrô de borda nítida.
- Decida cor, detalhe e AA no tamanho real: detalhe que vira borrão a 100% sai.

- Grade: respeite o tile do projeto (ex.: 16, 32 px).
- Paleta: só a paleta definida; cores novas exigem aprovação.
- Silhueta legível em tamanho nativo; fonte de luz consistente; sombras com tons da paleta (evite preto puro); contorno conforme o nível de detalhamento; sem AA acidental.
- Alfa binário (0 ou 255) em tudo, inclusive em efeitos: sombra projetada, brilho, glow e blush usam uma cor opaca da paleta ou saem; AA de curvas usa tons da rampa, nunca alfa.
- Pixels isolados: sem referência, nenhum fora de AA e textura intencionais; com referência, entre 50% e 120% da quantidade dela (estilos ricos usam pixel solto como AA e textura). Pixel solto em área plana (chuvisco) nunca é aceito.
- Sombra em volume, não só de borda: em todo detalhamento a partir de `médio`, inclusive em `chibi`, cada peça tem no mínimo 2–3 tons, com uma massa de sombra no lado oposto à luz e o tom intermediário, com largura definida pela ficha (padrão: ~25% da peça; ~10–15% no rosto). Preenchimento chapado não é estilo, é defeito. Peças com menos de 6 px de largura (lâminas, alças, dedos) usam no máximo 2 tons e não recebem sombra volumétrica.
- Contorno seletivo (detalhamento `médio`+): a borda da silhueta voltada para a luz usa o tom mais escuro da rampa do próprio material; a borda do lado da sombra e a de baixo usam a cor de contorno. Com referência, use a cor de borda medida por material (ela pode ser colorida na volta inteira) e confira a luminância média da borda (±3 L*).
- Contraste entre peças sobrepostas: peças adjacentes do mesmo material (luva sobre bolsa, manga sobre túnica) diferem em pelo menos 1 degrau de rampa ou recebem contorno interno.
- Luz dinâmica na engine: gere normal maps (`_n`) e, quando aplicável, máscaras de brilho (`_glow`).

**Tiles**
- Um tamanho de tile para o projeto todo.
- Conjunto mínimo por terreno: preenchimento, bordas, cantos internos e externos, e transição para cada terreno vizinho (ex.: grama→terra); mais 2–3 variações do preenchimento para quebrar a repetição.
- Planos: foreground, middleground (onde o personagem anda) e background com parallax, este menos saturado (ver Cena).

**Cena** (tipo `cena`)
- Perspectiva atmosférica é o "desfoque" do pixel art: pixel art não usa blur. Cada plano mais distante tem menos contraste, menos saturação, valores puxados para a cor do céu/névoa, menos tons por material (1–2 no plano mais distante), silhuetas simplificadas e nenhuma textura pixel a pixel.
- Alvos medidos (`tools/planos.py`): no plano mais distante, densidade de detalhe (mudanças de cor por pixel) entre 0,25× e 0,5× e contraste (desvio de L*) entre 0,3× e 0,5× os do primeiro plano; saturação ≤ 0,6×. Fundo abaixo do piso é tão errado quanto acima do teto. Se o fundo passar de 1,0× em contraste ou detalhe, refaça-o com massas maiores e menos tons. Alvos iniciais, a recalibrar com mais cenas de referência.
- Fundo com estrutura própria em escala menor: campos com divisas e sulcos, sebes, árvores isoladas e grupos de copas, telhados com variação, muralhas com ameias e sombra — simplificados (1–2 tons, sem textura pixel a pixel), mas presentes.
- Continuidade: pelo menos um elemento atravessa os planos e costura a profundidade — o caminho que estreita progressivamente, uma fileira de árvores ou cercas que diminui com a distância, um rio, o mesmo motivo (flores, arbustos, pedras) repetido em tamanho cada vez menor.
- Transição contínua entre planos, não degraus: um plano intermediário de verdade (meio-campo com detalhe médio: arbustos, sebes, prado em densidade média) entre a frente e o fundo; a mesma textura com célula cada vez menor e densidade decrescente com a distância (ex.: tufos de 3 px perto, 2 px no meio, 1 px adiante, massa lisa só no horizonte); névoa em gradiente, com a mistura com a cor do céu crescendo de forma contínua com a distância (não um tom fixo por plano); silhuetas de planos vizinhos sobrepostas e, na linha de encontro, dithering leve ou uma faixa de tom intermediário — só na transição. Check: `tools/planos.py --perfil` — nenhum salto de detalhe maior que 0,6 (log2) entre faixas vizinhas, salvo bordas de silhueta intencionais, e perfil crescendo de forma aproximadamente monotônica do horizonte para a frente.
- Contorno só no primeiro e no segundo plano; planos distantes sem contorno ou com contorno na cor de sombra do próprio plano.
- Orçamento de detalhe: o detalhe mais fino e o maior contraste ficam no ponto focal (personagem) e no primeiro plano; o fundo recebe massas. Nada no fundo tem contraste local maior que o ponto focal.
- Vegetação (o que funcionou): textura em aglomerados de 3–5 tons, variação de tamanho, flores multicoloridas espalhadas sem padrão regular. Use o mesmo cuidado nos outros materiais da cena.
- Volume de cenário: copa, tronco, colina, torres e casas têm lado de luz e lado de sombra coerentes com a luz da cena, com a mesma regra de massa de sombra das peças.
- Sombra projetada no chão por personagem, árvore e objetos, na direção oposta à luz, em tom da rampa do chão; oclusão de contato onde objetos se tocam (costas no tronco, corpo na grama, base de casas e torres).
- Luz de recorte (rim light) opcional no ponto focal para separá-lo do fundo.

## 7. Entregáveis por personagem

- Direções exigidas pelo jogo e animações (`idle`, `walk`, depois ataque, dano, morte), com frames de referência:

| Animação | Frames | Poses-chave |
| --- | --- | --- |
| idle | 4–6 em loop | respiração sutil |
| walk | mín. 4; 6–8 para suavidade | contato, baixo, passagem, alto |
| ataque | 3–6 | preparo (antecipação), golpe, recuperação |
| pulo | 5 | agachar, impulso, pico, queda, pouso (squash no impulso e no pouso) |

  Aplique antecipação, squash and stretch, follow-through e arcos. Quadros mais longos dão peso, mais curtos dão leveza; ajuste o timing testando no jogo. Use onion skin; tweening só em movimentos simples.
- Arquivos no padrão `<dir>_<anim>.png` mais mapas auxiliares; mantenha caminhos de export existentes.
- `.aseprite` com camadas (incluindo `bones`) e tags; PNG base para refinamento.
- Spritesheet: todos os frames com o mesmo tamanho e o mesmo pivô; PNG ou GIF, nunca JPG; padding entre frames conforme a documentação da engine.
- Importação na engine (registre como pedido a quem cuida do código): filtro Point/Nearest, sem compressão com perdas, sem mipmaps, câmera pixel-perfect.

## 8. Fluxo de cada rodada

1. Publique os parâmetros resolvidos e, se houver referência, a ficha de referência.
2. Valide uma vista (frente, idle) com a camada `bones` visível antes do set inteiro; confira a pose pelo overlay dos ossos (§3 Pose). Em cena com `criatividade` `média` ou `alta`, mostre antes os roteiros e as miniaturas (§2, item 7).
3. Verifique a proporção por código ou overlay: marque os marcos do cânone sobre o sprite e confira desvios de mais de 1 px. Ao replicar uma referência, compare também por região (cabeça, tronco, pernas, acessórios) com erro de cor após redução 4× e ataque a pior região a cada rodada; meça também as regiões vizinhas e a peça inteira antes e depois, porque num sombreamento que conserva a proporção de tons o defeito costuma migrar em vez de sumir. IoU de silhueta sozinho não mede a melhora interna. Textura fora de fase engana a métrica por pixel: confirme a textura visualmente ou por histograma local.
4. Rode os checks automáticos e mostre o painel cor / silhueta preta / escala de cinza:
   - silhueta: 0 px transparentes cercados pela silhueta (buracos);
   - valor: materiais adjacentes com diferença de luminância da base ≥ 12 e distinguíveis em cinza. Dentro de uma rampa, compare só os tons realmente usados e com a referência: o menor degrau não pode ser menor que o da referência para o mesmo material (não use limite fixo; a própria referência pode ter degraus de 9–10);
   - linhas: cantos em L na borda da silhueta ≤ 2% sem referência; com referência, mostre a razão gerado/referência e exija ≤ 1,0×;
   - paleta: nenhuma cor fora da paleta mestre; nenhum pixel semitransparente;

- tons e dominância: contagem de cores distintas ≥ piso do tipo de asset (sprite ≥ 16, tile ≥ 12, cena ≥ 24) e nenhum material com um único degrau; imagem com 1–2 tons em uma região ou rampa de um único degrau reprova.
   - entrega: sprite, prop e personagem com fundo transparente (alfa 0) e silhueta ocupando 10–90% do quadro; cena e tile opacos; nenhuma cor cobrindo mais de ~40% da silhueta (área chapada); nenhum pixel isolado fora de AA ou textura intencional;
   - cena: razões fundo/frente de contraste, saturação e detalhe dentro das faixas da seção Cena, perfil de profundidade sem saltos (`tools/planos.py --perfil`), pelo menos um elemento de continuidade entre planos, contraste local do ponto focal ≥ o do fundo, e sombra projetada presente sob personagem e objetos;
   - com referência medida: marcos (olhos, nariz, boca, pés) a ±2 px e inclinações a ±3°; fração de transições suaves e largura das bandas a ±15% por material;
   - **dois verificadores independentes** quando houver otimização automática ou ferramentas disponíveis: (a) um discriminador da referência (distância até ela; P(real) em blocos de validação ≥ versão anterior) e (b) um crítico treinado em dataset amplo, como o pixely (`tools/README.md`). Leia o crítico de forma **relativa**: nenhum defeito sobe mais de 10% em relação à versão anterior e chuvisco fica ≤ 1,1× o da referência. Não reprove por limite fixo (o crítico pode acusar defeito na própria referência) e não use a classificação de modo dele como juiz. Em cena e tile opacos, o pixely v0.2 só vale pela classe `reamostrado` ("parece pixel art": perto de 0 em pixel art, alta em imagem borrada ou reamostrada); a classe `limpo` sai da distribuição nesses casos. Mudança que só um verificador aprova (ex.: ruído que engana o discriminador) é rejeitada.
5. Mostre prévias ampliadas (3x/6x, nearest neighbor) e GIF das animações.
6. Liste o que mudou em relação à versão anterior e o que precisa de aprovação.
7. Mudanças que afetem o código (escala, luz, nomes de arquivo, pivô) viram pedidos explícitos a quem cuida do código, não alterações por conta própria.
8. Registre a rodada no log de aprimoramento (seção 9).

## 9. Aprimoramento contínuo (SkillOpt)

O [SkillOpt](https://github.com/microsoft/SkillOpt) é um otimizador offline em lote: precisa de um conjunto de casos com nota, um conjunto de validação separado e credenciais de um provedor de LLM, e só mantém uma edição da skill se ela melhorar a nota de validação. Ele não roda a cada rodada. Por isso, em cada rodada:

1. Acrescente um registro em `docs/arte/skill-feedback.jsonl` (ou no caminho que o projeto definir) com: pedido, parâmetros resolvidos, arquivos gerados, feedback do usuário, status (`aprovado`, `ajustado`, `rejeitado`) e a regra da skill que falhou, se houver.
2. Converta cada feedback em um critério verificável (ex.: "ombros = 2 cabeças ±1 px", "nenhuma cor fora da paleta") para servir de rubrica.

Periodicamente (ex.: a cada 20+ casos registrados), e apenas com autorização do usuário:

3. Rode o SkillOpt com esses casos como benchmark, separando uma parte para validação.
4. Apresente o diff entre a skill atual e o `best_skill.md` gerado, com a nota antes e depois.
5. A skill só muda após aprovação explícita do usuário. Nunca edite esta skill automaticamente.

## 10. Ferramentas de medição e loop gerador × discriminador

Quando houver Python (numpy, scipy, Pillow), meça com as ferramentas em `tools/` (uso em `tools/README.md`); sem Python, faça as mesmas verificações a olho e declare isso.

> **Ambiente isolado (vale para todo script):** assuma só numpy e Pillow como garantidos — não dependa de scipy, pandas nem de imports condicionais silenciosos. Teste o script antes de declarar pronto: saída ausente reprova mesmo se a arte parecer correta. Formas explícitas em toda broadcast ((H,W,1) para vinheta/brilho).

- `extract.py`: ficha da referência por código (materiais, níveis, luz, bandas, contorno; marcos com `--marcos`). Rode igual na referência e na versão gerada.
- `zoom.py` e `overlay.py`: ampliação lado a lado de uma região; borda de um material da referência sobre a gerada, com IoU e chamfer.
- `disc.py`: discriminador de estilo da referência (patches 8×8, regressão logística).
- `planos.py`: checks de cena (contraste, saturação e detalhe por plano; ponto focal × fundo).
- `roteiro.py`: roteiros de cena afastados entre si, com detalhe narrativo, e o prompt de arte de cada variante.
- pixely: crítico de defeitos (flat, pillow, bandas, chuvisco, contorno preto, reamostrado) treinado em ~15,8 mil sprites, distribuído na Release `pixely-v0.2` do repositório da skill. Confira o SHA256 antes de usar.
- As caixas das ferramentas são relativas ao recorte (padrão: caixa da silhueta da referência); confira a origem que cada script imprime.

Ao otimizar parâmetros automaticamente (loop tipo GAN, sem gradiente):
- o discriminador é independente do gerador (só lê PNGs) e é validado em blocos que não usou no treino; a aprovação de uma versão vale antes e depois do retreino;
- a pontuação do gerador inclui um termo estrutural (erro por região contra a referência), para não "enganar" o discriminador destruindo a forma;
- o vencedor é escolhido pela validação, nunca pelo treino;
- vigie exploits: ruído, padrão de dithering ou textura que só um verificador aprova; inspeção visual e o crítico (seção 8) são o segundo verificador;
- as features de maior peso do discriminador são dicas do que corrigir, não alvos a forçar.

## 11. Verificação pré-entrega (obrigatória)

Antes de declarar a arte pronta (e sempre que o script falhar e for corrigido), rode e confira explicitamente o que está em execução, sem confiar na declaração:

- O script executa sem exceção e `saida.png` é gerado e lido de volta (`Image.open`); se a célula falhar, corrija o erro real e re-execute antes de responder — nunca entregue um script sabidamente quebrado.
- Dimensões nativas dentro do envelope do jogo: quadro entregue é o tamanho nativo do sprite/prop do jogo — `res` declarada mapeia para caixa ~12–48 px de largura × 16–64 px de altura (sem quadro maior com arte no meio); cena e tile seguem a resolução declarada. Desenhe a arte dentro dessa caixa e confira as dimensões do PNG — quadro fora da faixa é reprovado mesmo com arte boa.
- Cores distintas em `len(np.unique(np.array(img), axis=0))` respeitam o piso/teto do tipo (sprite/prop ≥ 16 cores e ≤ 24; cena ≥ 24 e ≤ 64; tile ≥ 12). Interpolação contínua de gradientes (base + (hi-base)*fator) é proibida: calcule o campo, mas quantize cada pixel ao tom mais próximo da rampa da peça antes de salvar — sem isso a imagem ganha 100+ cores esparsas.
- Nenhum pixel isolado fora de AA/textura intencional: texturas só em células coerentes (2–5 px, blocos), sem speckle aleatório por pixel; speckles aleatórios no campo viram chuvisco. Check por região (frente/fundo na cena, ponto focal, centro), não só globalmente; vinheta, grão e brilho nunca por pixel na imagem toda — só em massas ou restritos à área, e quantizados depois de aplicados.
- Silhueta sem buracos transparentes cercados; alfa só 0/255; contorno de volta = 1 px, sem doubles em L; tons por material ≥ 3 (se ≤2, acrescente banda de meio-tom; se a textura sumir após trocar a rampa, re-quantize para o tom distinto seguinte); nenhum detalhe desenhado fora da união das peças; sem async/dependências externas (só numpy + Pillow, sem rede, timeout < 90 s).
- Em cena: imagem final contém só cores da paleta mestre e planos passam no `tools/planos.py` (contraste/detalhe ≤ 0,5× da frente, saturação ≤ 0,6×, salto ≤ 0,6 log2 entre faixas vizinhas, plano intermediário de verdade e zero pixel solto nos planos distantes). Em geração procedural, rode esses checks **antes** de gravar e imprima o painel junto ao caminho salvo.
- Se o crítico pixely reprovar sombreamento (limpo baixa), trate como feedback de rampa/bandas e itere **antes** de finalizar a arte: o defeito dominante é o sombreamento chapado, não a cor ou o contorno. Só então declare a arte pronta.

Pitfalls de código que quebram em silêncio ou com exceção: (a) índice booleano de forma errada — máscara (H,1) indexada sobre array (H,W) ou vice-versa; use `np.repeat`/broadcast explícito, nunca `rel[mask]` com eixos diferentes; (b) broadcast de `(H,1)` em `(H,W)` em valor/trecho que não casa — confira shapes por `.shape` antes de escrever; (c) esquecer `[..., 3]` antes de usar alpha; (d) não verificar que `saida.png` existe e carrega antes de finalizar.

<!-- SLOW_UPDATE_START -->
<!-- SLOW_UPDATE_END -->
