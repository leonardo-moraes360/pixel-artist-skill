---
name: "pixel-artist"
description: "Use ao criar ou revisar pixel art de jogos (personagens, NPCs, tiles, props, animações, spritesheets) em realismo chibi, estilizado, realista ou hiper-realista, para Aseprite e engines 2D/2.5D."
---

# Pixel artist

## 1. Parâmetros do pedido

Todo pedido é resolvido nos parâmetros abaixo. São eixos independentes: realismo (como a superfície é tratada), resolução (quantos pixels há), enquadramento (quanto do quadro o assunto ocupa) e complexidade (quantos elementos).

**Informações obrigatórias.** Nada é desenhado sem estas, vindas do pedido, das referências anexadas ou do guia de estilo do projeto:
1. **assunto e tipo de asset** (personagem, NPC, criatura, tile, prop, efeito, UI, cena);
2. **realismo**;
3. **resolução**: pixels da cabeça ou altura em pé (sprite), tamanho do tile ou tamanho do quadro (cena);
4. **tipo e vista**: `2D` side-view ou top-down, `2.5D` isométrico ou billboard, ou `cena`;
5. **paleta**: a do projeto, um número de cores ou uma paleta nomeada;
6. conforme o asset: **direções e animações** (personagem ou criatura animado) e **enquadramento** (cena).

Se faltar alguma, **pergunte antes de desenhar**, de uma vez só e só pelo que falta:
- com ferramenta de pergunta estruturada (formulário, como `AskUserQuestion`), uma questão por informação, com 2–4 opções e o padrão desta seção (*) como primeira opção, marcada "recomendado";
- sem ela, uma mensagem com a lista numerada do que falta, cada item com o padrão sugerido, para o usuário responder só os números que quer mudar;
- depois de responder, publique a linha de parâmetros resolvidos (abaixo). Não pergunte de novo o que já foi respondido, nem o que o guia de estilo ou as referências já definem.

Se o usuário disser para seguir com os padrões ("tanto faz", "use o padrão"), use o padrão marcado (*) e declare cada suposição na linha de parâmetros. Quando não houver a quem perguntar (subagente, lote ou execução sem interação), faça o mesmo e marque os itens como `suposto`. Complexidade e criatividade não exigem pergunta: sem indicação, use o padrão e declare — exceto o que a `criatividade` manda explorar.

| Parâmetro | Valores |
| --- | --- |
| Realismo | `chibi`, `estilizado`, `realista`*, `hiper-realista` |
| Resolução | pixels da cabeça do assunto e tamanho do quadro (atalho para sprites: `baixa`, `média`*, `alta`) |
| Enquadramento | `retrato`, `plano médio`, `plano geral` (padrão por realismo e tipo, abaixo) |
| Complexidade | `simples`, `média`*, `alta`, declarada para personagem e cenário |
| Tipo | `2D`*, `2.5D`, `cena` (ilustração com vários planos) |
| Criatividade | `baixa`* (assets de jogo), `média`, `alta` (padrão para `tipo=cena`) |
| Ferramenta | Aseprite (base de ossos) |

Antes de produzir, publique a linha de parâmetros resolvidos, por exemplo:
`realismo=realista · res=cabeça 12 px (96 px em pé) · enquadramento=sprite · complexidade=personagem média · tipo=2D top-down · paleta=projeto (24 cores) · criatividade=baixa` ou
`realismo=hiper-realista · res=cabeça 17 px, quadro 160×300 · enquadramento=plano médio · complexidade=personagem alta, cenário média · tipo=cena · criatividade=baixa`.
Pedidos no formato antigo: `modo` vira `realismo`; `detalhamento` `baixo`/`médio`/`alto`/`complexo` vira complexidade `simples`/`média`/`alta`/`alta`, e os tons por material passam a vir do realismo.

### Realismo (escala de cima para baixo)

O topo é calibrado por uma referência do dono (esqueleto de armadura sentado, plano médio, cabeça ~17 px, superfícies com desgaste, fundo detalhado). Os níveis de baixo são ponto de partida, a calibrar com votos.

| Nível | Proporção | Superfícies | Contorno | Tons por material | Fundo ÷ frente (detalhe) |
| --- | --- | --- | --- | --- | --- |
| hiper-realista | 7,5–8 cabeças, anatomia sob a roupa | aglomerados irregulares de 2–5 px, microtextura e marcas de uso por material (ferrugem, musgo, amassado, gume, fibra, desgaste); luz com reflexo e oclusão | nenhum: bordas por contraste de valor | 10–16 (rampa valor × matiz/croma) | 0,6–0,9× |
| realista | 7–7,5 cabeças, anatomia em massas (tórax, pelve, coxas) | textura regular por material, sombra em volume, hue-shift, AA manual pontual | seletivo | 4–6 | 0,4–0,6× |
| estilizado | 5–6 cabeças | sombreamento limpo, textura só em material áspero | seletivo ou completo | 3–4 | 0,25–0,5× |
| chibi | 2–3 cabeças; cabeça ≈ tronco+pernas, olhos grandes na metade de baixo do rosto, mãos e pés simplificados, ombros ≈ 1 cabeça | chapado com sombra e brilho, sombreamento cel | completo | 2–3 | não se aplica |

- Hiper-realista: antes de desenhar, declare a **assinatura de superfície** de cada material (ex.: aço = faixa escura de reflexo do horizonte, brilho especular, borda dobrada, rebites; osso = poros e lascas; vegetação = folhas em grupos de tamanhos diferentes, com luz filtrada). Dithering controlado só em superfícies texturizadas; paleta da cena até ~256 cores, em rampas bidimensionais por material, com justificativa (exceção ao limite de 64 da §2; a cena do cavaleiro hiper precisou de 220 para a cor quebrada, e o dono aprovou: com 128 ela ficava em 5,7–6,1 tons por janela 4×4). A grade continua fixa, a paleta quantizada e o alfa binário: referência com grade irregular ou JPEG é alvo de estilo, não de técnica (normalize-a antes de medir, §4).
- A perspectiva atmosférica muda com o nível (coluna "fundo ÷ frente" e seção Cena): no hiper, a distância aparece por valor, saturação e mistura com a cor do céu, e o fundo mantém a forma detalhada.
- Técnicas por nível: sub-pixel na animação, detalhes secundários (costuras, reflexos) e normal maps a partir de `realista`; sem dithering e sem AA em `chibi` e `estilizado` de borda nítida.

### Resolução (orçamento de pixels)

A resolução declara os pixels da cabeça do assunto e o tamanho do quadro. Em cena, o quadro sai do enquadramento: cabeça × número de cabeças ÷ fração do quadro ocupada pelo assunto. Atalho para sprites (altura do personagem em pé):

| Nível | Altura | Uso |
| --- | --- | --- |
| baixa | 16–32 px | Tiles 16 px, mapas, multidões |
| média | 48–64 px | Personagem jogável comum |
| alta | 96–128+ px | Retratos, chefes, cutscenes |

### Enquadramento

- `retrato`: cabeça e ombros, ou busto (assunto ≥ 90% da altura do quadro).
- `plano médio`: corpo inteiro ou até os joelhos, assunto com 60–85% da altura do quadro; cenário presente, mas recortado. Padrão para `hiper-realista`.
- `plano geral`: paisagem com o personagem como parte da composição (assunto com 15–40% da altura). Padrão para pedidos que descrevem vários planos de paisagem.
- Sprites e tiles não têm enquadramento: o quadro é o próprio sprite.

### Complexidade

- Personagem: `simples` (silhueta e 1–2 acessórios), `média` (roupa em camadas, 3–5 acessórios), `alta` (camadas, desgaste, detalhe narrativo na própria figura).
- Cenário: `simples` (1–2 planos, poucos elementos), `média` (3–4 planos), `alta` (4+ planos, elementos de continuidade e detalhe narrativo no cenário).
- Complexidade não muda o tratamento de superfície (isso é do realismo) nem os pixels disponíveis (isso é da resolução).

### Compatibilidade

Nem toda combinação cabe em pixels. Se o pedido for incompatível, avise e proponha a alternativa mais próxima antes de desenhar:
- `hiper-realista` exige cabeça ≥ 14 px; em `plano geral` isso costuma pedir quadro grande: se o pedido levar a menos, proponha `plano médio` ou `realista`.
- `realista` exige cabeça ≥ 7 px (≈ 48 px em pé); abaixo disso o rosto não se lê.
- `realista` pede 4–6 tons por material e `hiper-realista`, ≥ ~10: se a paleta pedida não comporta isso (ex.: 8 cores para 3 ou mais materiais), avise e proponha `estilizado` ou rampas compartilhadas declaradas. Volume por sólidos com 3 tons vira faixas paralelas ao eixo: nesse caso use 2 planos e um brilho por peça.
- Complexidade `alta` em resolução `baixa` vira ruído: reduza para `média`.
- `estilizado` e `chibi` funcionam em qualquer resolução.

### Tipo

- **2D**: side-view ou top-down; 4 direções (`down`, `up`, `left`, `right`) por padrão; `left` pode ser espelho de `right` se o design for simétrico.
- **2.5D**: identifique qual é. Isométrico usa linhas 2:1 (2 px horizontais por 1 vertical) e 8 direções. Billboard em engine 3D alinha pixels por unidade e a altura do billboard ao tile. Em ambos, mantenha o ponto de pivô nos pés.
- **cena**: pedido de ilustração composta (vários planos, cenário, personagem como parte da composição). Padrão complexidade de cenário `média` ou `alta`; declare na linha de parâmetros `tipo=cena (N planos)`, o enquadramento e o tamanho do quadro (ex.: 320×180 ou 256×144 em plano geral), e siga a seção Cena da §6.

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
4. Se não houver guia, proponha um (tile, paleta, realismo, resolução, luz) e peça aprovação antes de produzir em escala.
5. Paleta mestre: todas as cores do projeto saem de uma única paleta, definida e testada num esboço antes da arte final; cores novas exigem aprovação; nunca escolha cor a olho, nem tons ligeiramente diferentes para o mesmo material em sprites diferentes. Faixas de referência: 4–8 cores (retrô restrito), 16 (retrô equilibrado), 32–64 (moderno coeso); por tipo de asset (benchmark empírico de 20 jogos): **peça modular isolada** (luva, bota, elmo, arma) **4–12 cores** (`checar_sprite` com `tipo="peca"`), **personagem completo estilizado** **20–40 cores**, e **realista/hiper-realista** até a paleta mestre HD do guia de estilo; acima de ~128 a arte deixa de se comportar como pixel art (exceção: `hiper-realista`, até ~256, com grade fixa e cor em rampas por material). Quando o guia de estilo do projeto definir uma paleta mestre própria acima de 64 cores (ex.: *pseudo pixel art detalhada* com rampas HD de 100–256 cores em `realista`), **a paleta mestre do projeto prevalece** sobre o teto genérico de 64 cores — mantendo obrigatórias a quantização estrita nessa paleta, a grade fixa e o alfa binário. Quantize tudo à paleta antes de salvar: gradientes, luz e textura podem ser calculados em float, mas a imagem final contém só cores da paleta mestre; confira por código o número de cores distintas do PNG (`checar_sprite` / `pixely checar --paleta`). Cores a meio caminho entre tons da rampa viram ruído de paleta. Em cena, a paleta mestre fica em ≤ 64 cores (até ~256 no `hiper-realista` ou quando o guia do projeto definir paleta HD), salvo justificativa declarada: tons a mais viram gradiente e a arte perde a leitura de pixel art.
6. Compare a escala com um sprite de referência do projeto (normalmente o protagonista) para manter proporções coerentes entre personagens, props e tiles.
7. Com `criatividade` `média` ou `alta`, **divirja antes de convergir**:
   1. Em sprite, prop, ícone ou efeito, os roteiros variam eixos próprios — pose ou estado (repouso, ação, reação), ângulo de vista, proporção dentro do realismo, silhueta dominante (vertical, horizontal, diagonal), material ou acabamento e detalhe narrativo — com `tools/roteiro.py --tipo sprite|prop|efeito`, e as 3 miniaturas de silhueta continuam obrigatórias antes de escolher. Em cena:
   Escreva de 3 a 5 **roteiros de cena** curtos que montam e descrevem a cena a partir do pedido, cada um fixando enquadramento, ponto de vista, momento e luz, clima de paleta, escala do personagem, lado da massa principal, direção do olhar, um padrão a quebrar (§6) e **um detalhe que conte uma história**. Varie o roteiro, não só a imagem: cada roteiro vira o prompt da arte daquela variante (pedido original + roteiro). `tools/roteiro.py` sorteia roteiros afastados entre si e monta os prompts; trave com `--fixar` o que o pedido ou o guia já definiram.
   2. **Detalhe narrativo:** um elemento concreto, específico do pedido, que conte o que aconteceu antes ou depois do instante desenhado; lê no tamanho nativo e não compete com o ponto focal. Categorias para variar: marca do tempo (o elmo virando ninho de pássaro), natureza tomando conta (flores enroscadas na espada), companheiro inesperado (um corvo no ombro), rastro de ação recente (escudo amassado, flecha cravada no tronco), objeto pessoal (uma carta no colo), contraste de escala (uma joaninha na manopla), elemento em movimento (pétalas levadas pelo vento).
   3. Desenhe uma **miniatura** de cada roteiro: só silhueta e 3–4 valores, pequena (ex.: 48×27 para uma cena 16:9).
   4. Escolha por critérios declarados — silhueta legível, ponto focal claro, leitura em cinza e distância da solução óbvia — ou, com o usuário presente, mostre as miniaturas lado a lado e deixe-o escolher ou combinar. Só então siga a §6.

## 3. Anatomia: cânone de 7,5 cabeças

Respeitar proporção e anatomia é obrigatório em todos os níveis de realismo. Para `realista` e `hiper-realista`, use este cânone (o `estilizado` usa as mesmas bissecções com 5–6 cabeças) (unidade = altura da cabeça, medida do topo ao queixo):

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
- Ao mudar de realismo ou de proporção, refaça a anatomia inteira (cabeça, rosto, ombros, pelve, joelhos, mãos, roupas). Não apenas estique membros.
- Pernas e braços variam entre personagens; o tronco (cabeça→pelve ≈ 4 cabeças) varia pouco. Variações de biotipo vão nos membros, largura e massa, não no tronco.

**Pose** (o cânone cuida da proporção; a pose precisa de regras próprias)
- Linha de ação: uma curva clara do tronco à cabeça define a pose; desenhe-a na camada `bones` antes de qualquer peça.
- Peso e apoio: marque os pontos de contato (pelve no chão, costas num tronco, pés, mão no joelho) e faça o corpo responder a eles: a coluna curva contra o apoio, os ombros caem, o peso afunda grama ou roupa no contato.
- Ângulos plausíveis: articulações com ângulo de verdade (joelho dobrado de 60° a 120°, quadril aberto, cotovelo apoiado); nenhum membro reto e paralelo a outro sem motivo.
- Escorço: o que aponta para a câmera encurta (coxa vista de frente, antebraço estendido para o observador); o que se afasta afina. Confira com o ponto de vista do roteiro.
- Assimetria e sobreposição: braços e pernas em posições diferentes; ordem de sobreposição clara (o da frente cobre o de trás) e espaço negativo entre membros para a silhueta ler.
- Check: overlay dos ossos na resolução nativa — linha de ação visível, pontos de apoio encostando em algo, ângulos nas faixas acima, segmentos dentro do cânone (±1 px) já considerando o escorço.

**Cabeça por construção Loomis, marcos anatômicos e planos do rosto** (a partir de `realista`)
- Declare **uma rotação de cabeça** (giro, inclinação, torção) antes de qualquer pixel. A cabeça parte da esfera do crânio cortada pelo plano lateral, com a linha de centro e as linhas da sobrancelha, da base do nariz e do queixo, todas curvadas por essa mesma rotação; os marcos ficam **sobre** essas linhas. Os planos do rosto são deslocamentos de uma superfície única da cabeça, com fusão suave entre planos vizinhos — nunca peças coladas nem normais de marcos misturadas depois (cada marco posto em 2D separado deixa nariz, olho e boca fora da mesma superfície curva). Cabelo e barba são cascas sobre a mesma superfície. Mostre a camada de construção (esfera, plano lateral, linhas) no painel da rodada.
- O rosto é montado por marcos e planos, nunca pixel a pixel por coordenada: crânio, arco da sobrancelha, órbitas recuadas com pálpebras, maçãs, ponte e ponta do nariz com asas, lábios com volume, queixo, mandíbula, orelha, pescoço com o esternocleidomastoideo.
- Proporções: olhos na metade da cabeça (0,48–0,50), vão entre os olhos = 1 olho, base do nariz na metade entre olhos e queixo, boca a 1/3 entre nariz e queixo, orelha entre a sobrancelha e a base do nariz.
- Planos de luz e sombra próprios: testa, sombra da órbita, nariz com lado claro, lado escuro e sombra projetada, maçã acesa, sombra sob o lábio, linha da mandíbula. Cabelo e barba como volume com mechas irregulares.
- Check: marcos sobre as linhas de construção projetadas (±1 px); proporções a ±1 px no tamanho nativo; no rosto, ≥ 2 manchas de ≥ 3 px em luz e sombra e maior mancha ≤ ~50% (`tools/regioes.py`).

**Quadrúpedes e animais** (a partir de `realista`; em `estilizado` e `chibi`, use as mesmas massas e dobras simplificadas)
- Três massas antes de tudo (§6 sólidos): caixa torácica (ovoide fundo, a maior massa), pelve/garupa e o lombo ligando as duas; o pescoço sai do alto e da frente do peito, e o peito fica **à frente** das patas dianteiras. Proibido corpo de raio constante ("tubo sobre colunas").
- Proporções pela família, em comprimentos de cabeça (focinho à nuca); declare a família na ficha:

| família | corpo (peito à garupa) | altura na cernelha | traços que identificam |
|---|---|---|---|
| equino | ~2,5 cabeças | ≈ comprimento do corpo; perna ≈ profundidade do peito | pescoço grosso e arqueado, garupa redonda, jarrete alto |
| canídeo (lobo, raposa) | ~3 | ≈ comprimento (menor na raposa) | peito fundo até o cotovelo, cintura recolhida, cauda espessa |
| felino | ~3,5 | menor que o comprimento | cabeça pequena, corpo longo, peito raso |
| ursídeo | ~2,5 | baixa | **corcova** sobre os ombros, cabeça larga, membros curtos e grossos, plantígrado |
| cervídeo | ~2,5 | maior que o comprimento | pernas finas e longas, pescoço longo, garupa mais alta que a cernelha |

- Membros em zigue-zague, nunca "pernas de mesa": dianteiro ombro → **cotovelo** junto ao peito (aponta para trás) → **pulso** (para a frente) → mão; traseiro quadril → **joelho** junto à barriga (para a frente) → **jarrete** alto (para trás) → pata. Pelo menos duas dobras por membro, afinando para a pata; apoio digitígrado, ungulado ou plantígrado conforme a família. A dobra aparece no contorno e no plano de luz da coxa ou do antebraço, não só na borda.
- Dorso em curva (cernelha → lombo → garupa), nunca reto. Vão entre barriga, pernas e chão aberto (≥ 2 px, salvo animal deitado), com a sombra no chão separada da barriga. A silhueta toda preta identifica a espécie.
- Animal em pé ou bípede (urso em pé, antropomórfico realista): quadril estreito e baixo, pernas curtas com joelho para a frente, pés largos, braços pendendo **à frente** do peito com as garras para baixo. Proibido quadril humano e "mãos na cintura"; os traços da família (corcova, cabeça larga) vêm antes da pose.
- Pelo: primeiro as massas de luz e sombra de cada sólido (peito, garupa, coxa, pescoço); depois as mechas, na direção de crescimento e da forma (ver Textura por arranjo, §6). A textura não muda o valor médio da massa: desvio de L* da textura ≤ metade do contraste entre as massas de luz e de sombra.
- Check: com a máscara de peças, razão comprimento do corpo / altura na cernelha e profundidade do peito / altura total a ±20% da linha da família; ≥ 2 mudanças de direção do eixo (≥ 25°) por membro; vão sob a barriga aberto.

## 4. Referências: ficha de referência

Quando o usuário passar uma referência, extraia as features generalizáveis e registre-as antes de desenhar.

**Meça, não estime.** Com a imagem disponível, extraia a ficha por código e rode **o mesmo extrator** na referência e em cada versão gerada (`tools/extract.py`, seção 10): segmentação por material a partir das rampas da ficha; por material, histograma de níveis, direção da luz, fração de transições suaves e largura das bandas; contorno (luminância e cores da borda); marcos do rosto e dos pés. Estimar a olho erra até o básico: na raposa do experimento, a luz parecia vir do alto à esquerda, e a medida mostrou que vinha de cima.

**Pixels falsos: normalize antes de medir.** Referência ou rascunho gerado por IA de difusão, ampliado com filtro suave, print de tela ampliado ou salvo em JPEG não tem grade real: os "pixels" variam de tamanho, ficam desalinhados e têm borda borrada, e o extrator mede o borrão. Antes da ficha, rode `normalizar_sprite` / `pixely normalizar` (§10, sem Python; lê PNG e JPEG, aceita `.gpl`/`.hex`/`.json`/`.png`, `--tamanho WxH` e `--chroma-key`) ou, sem o binário, `tools/normalizar.py`: ele estima o período da grade em cada eixo (mesmo não inteiro, ex.: 7,9 px) e a fase, reduz cada célula à mediana do miolo, deixa o alfa binário e quantiza a cor (para a paleta mestre com `--paleta`, quando ela existir). Meça a versão normalizada. Confiança da grade abaixo de ~0,18 quer dizer que não há grade: a imagem é ilustração com filtro, serve só de alvo de estilo (§1) e nada dela é medido como pixel art. A saída normalizada é ponto de partida, nunca entrega: confira no zoom, limpe à mão e passe pelo revisor.

- **Paleta**: cores únicas (extraia por código quando a imagem estiver disponível), número de cores, rampas por material, direção do hue-shift, cor de sombra e de contorno. Atribua a cada cor da rampa o seu **papel** (highlight, base, sombra, sombra profunda, contorno) amostrando a região onde ela aparece; a contagem de pixels sozinha não diz qual tom é a sombra principal.
- **Proporção**: número de cabeças, largura de ombros, marcos anatômicos visíveis.
- **Pixel**: tamanho do personagem, espessura e cor do contorno (uniforme ou seletivo), uso de AA, dithering. Descreva cada padrão de textura pela forma da célula, tamanho em px e deslocamento entre linhas (ex.: "tricô em tijolinho 4×3, deslocamento de 2 px"), não só como "textura".
- **Luz**: direção, número de fontes, intensidade do contraste e largura da massa de sombra por peça (em % da largura da peça; rosto e peças finas costumam ter sombra mais curta que cauda e roupa).
- **Silhueta e forma**: formas dominantes, exageros de estilo.
- **Animação** (se houver): número de frames, timing, squash/stretch.

Separe na ficha o que é **generalizável** (vocabulário do gênero: proporção, direção de luz, paleta ou temperatura de cor, tipo de equipamento ou arquitetura, técnicas de sombreamento e traços genéricos da criatura) do que é **específico** da obra (assinatura da obra: elemento narrativo único, composição e pose idênticas, rosto/silhueta reconhecíveis, marcas e logotipos). Reaproveite o generalizável; não reproduza personagens, mascotes ou artes protegidos de terceiros. Originalidade é recombinar princípios (paleta, luz, técnica), não composição e personagem: confira que a silhueta do resultado não coincide com a da referência e que não é quase-cópia (distância de dHash e da silhueta em baixa resolução contra as referências usadas).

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

**Construção por sólidos** (a partir de `realista`; é a causa nº 1 do "flat" quando falta)
- Cada peça do personagem é um **sólido com eixo** antes de ser mancha de cor: cilindro afunilado (braço, antebraço, coxa, canela, dedo), esfera ou cúpula (ombro, joelho, crânio), caixa chanfrada (tórax, pelve, mão), cone (bico do sabatão, elmo). Os sólidos seguem as massas anatômicas, não tubos de raio constante: coxa mais larga em cima e com a massa do quadríceps na frente, panturrilha atrás, antebraço mais largo perto do cotovelo.
- Os eixos saem dos ossos (§5); declare a profundidade de cada junta (o que aponta para a câmera encurta, §3 Escorço) e confira os comprimentos contra o cânone na profundidade, não só na projeção. O contorno é consequência do sólido visto de um ângulo, nunca o ponto de partida.
- Manequim com interpenetração: cada sólido tem profundidade que varia ao longo dele, e a visibilidade é decidida **pixel a pixel** (o mais perto aparece); onde dois sólidos se cruzam, a borda visível é a curva de interseção. Proibido empilhar peças inteiras "na frente" ou "atrás" de outra: isso faz o corpo ler como peças coladas. Junções orgânicas (pescoço com mandíbula, deltoide com braço, mão com punho) se fundem com raio de transição de 2–4 px numa cabeça de ~34 px, preenchendo a quina côncava. Armadura é vestida sobre o manequim (profundidade e normal seguem o corpo de baixo, mais a espessura) e continua separada, com sobreposição e sombra.
- Peças de perna são cascas sobre coxa, joelho e canela arredondados: seguem a massa do quadríceps, a esfera do joelho e a barriga da perna, e não viram placas chapadas. A joelheira tem a cúpula do joelho como base, mais a aba em leque e a aresta, por cima do encaixe entre coxote e greva.
- Um modelo 3D simples (funções de distância, renderizado e reduzido) pode servir para conferir a forma, a faixa de luz, as sombras entre peças e a oclusão. É opcional: a arte final segue as regras 2D desta seção e não depende dele.

**Ordem de construção** (em passadas, conferindo a 100% a cada passada):
1. Silhueta e pose: precisa ser reconhecível toda preta. Logo em seguida, as **linhas de fluxo**: a linha de ação e as curvas do contorno externo em C e em S alternados (peito→cintura dos dois lados, ombro→braço, quadril→coxa→joelho→canela). O contorno das peças é desenhado a partir dessas curvas, com pontos de inflexão claros e alternância convexo/côncavo (nada de arco contínuo de círculo), e o terminador continua de uma peça para a vizinha ao longo do fluxo. Mostre a camada de fluxo no painel da rodada.
2. Direção da luz, uma só para todos os sprites: a medida na referência; sem referência, alto à esquerda.
3. Cores base chapadas.
4. Sombras, depois highlights, depois tons intermediários.
5. AA manual, textura, brilhos especulares e limpeza (doubles, órfãos).

**Padrões a questionar** (com `criatividade=alta`, quebre pelo menos dois de forma consciente e declare quais, desde que o guia de estilo não os fixe): luz do alto à esquerda; perfil virado para a direita; objeto centralizado; horizonte no meio; árvore ou massa principal emoldurando a lateral esquerda; caminho entrando pela borda de baixo. A quebra serve à composição; não é aleatória. O padrão a quebrar, o lado da massa principal e a direção do olhar vêm do roteiro (§2, item 7). Espelhar a composição padrão ou repetir por conta própria o lado do lote anterior (ex.: árvore sempre à direita) não é quebrar padrão.

**Linhas e curvas**
- Linhas de 1 px sem "doubles" (pixels redundantes em L que engrossam o traço); espessura constante em toda a peça.
- Diagonais com degraus de tamanho constante (1:1, 2:1, 3:1); curvas com sequências de degraus que crescem e diminuem de forma monotônica e simétrica (ex.: 1-1-2-3-2-1-1), nunca erráticas (ex.: 3-2-1-4).

**Cor e valor**
- Saturação consistente; saturação alta só no ponto de foco; planos distantes menos saturados e mais frios (cores quentes avançam, frias recuam; ver Cena).
- Contraste de valor antes de matiz: a sombra pode usar qualquer cor da paleta desde que o valor funcione. Confira em escala de cinza.
- Branco puro só em brilhos pontuais; sombras com tons da paleta, nunca preto puro.
- Material: metal com contraste alto e brilho especular pontual; tecido e pele com transições suaves e pouco brilho.
- Metal polido reflete o ambiente: em cada peça de aço, de cima para baixo, faces de cima claras e azuladas (céu), faixa escura do horizonte na virada da curvatura (no meio, não na borda), faces de baixo com o tom do chão, um especular pontual. Reduza o contraste do reflexo em peça pequena para não virar listras (~0,6 do contraste total funcionou numa cabeça de 34 px). O reflexo separa metal de plástico, mas não cria volume sozinho: vem depois do sólido, do valor pela forma, da oclusão e da sombra entre peças.
- Armadura como forma projetada: perfil dado por pontos de controle com inflexões no referencial do eixo do osso; seção facetada com arestas duras onde há crista ou quilha (dois planos) e terminador definido nas faces. Ombreira: cúpula achatada com crista na direção do braço e até 3 lâminas em leque, com largura até ~1,3× a do deltoide e cobrindo no máximo ~1/3 do braçal (maior que isso pesa o tronco e esconde o braço). Couraça: plano frontal e laterais com terminador onde a lateral vira para a frente, quilha dura, gola dobrada, degrau para a escarcela. Sabatão com o mesmo contraste das pernas: o quase-preto ao lado do quase-branco só no bico e na crista.
- Peça articulada (ombreira, gorjal, escarcela, sabatão, cotoveleira): cada lâmina tem 1 px de filete claro no rolo (topo da borda, voltado para o céu ou para a luz), 1 px de sulco escuro logo abaixo e um degrau para fora em relação à lâmina de baixo (perfil em dente de serra). A faixa de espessura da borda (1–2 px com o próprio plano de luz) só nas bordas voltadas para a luz ou para o observador: em toda borda, ela faz o `pillow` subir. No máximo 3 lâminas de ≥ 6 px por peça numa cabeça de ~34 px: mais que isso vira listras regulares (5 lâminas leram como mola).

**Sombreamento e técnicas**
- Proibido pillow shading (sombra contornando a borda e luz no centro, sem fonte de luz).
- Projete a sombra em vez de pintá-la: calcule por peça um campo contínuo (normal da forma, profundidade até a borda, posição na peça e oclusão por **outros** objetos acima; partes do mesmo corpo não se sombreiam por proximidade), na área **visível** da peça, e quantize cada pixel no tom mais próximo da rampa daquela peça, com a distribuição de tons que a referência usa naquela região (cota abaixo). Nunca multiplique ou ajuste RGB em float na imagem toda: gera cores fora da paleta e apaga a rampa. O volume vem das bandas estreitas de meio-tom entre luz e sombra; confira por histograma local que a sombra não migrou.
- Valor pela forma, por seções transversais: o valor varia **através** do eixo de cada sólido e quase não varia ao longo dele; a faixa de luz corre paralela ao eixo, deslocada para o lado da luz, a ~25–35% da borda iluminada; o terminador segue a curvatura da seção; a borda do lado da luz fica clara. Desenhe, em mente ou numa camada guia, 2–3 seções transversais por peça e tire os valores delas. Proibido inferir o volume pela distância à borda da máscara: é pillow shading disfarçado (cada peça vira "biscoito", anel escuro e miolo claro). Na ablação do cavaleiro, essa foi a feature de maior impacto.
- Oclusão em cavidades e contatos: a 2–4 px de toda junção interna (axila, entre dedos, sob o queixo, gorjal sobre o peito, cotovelo, joelho, pé no chão, costas no tronco), as **duas** superfícies escurecem gradualmente, ~6–8 L* abaixo da mediana de cada peça, em gradiente ao longo dos 2–4 px (mais escuro no contato, sumindo no 4º px), não como uma linha de 1 px. Sem isso as peças parecem coladas, não encaixadas.
- Sombra projetada entre peças sobrepostas: a peça da frente projeta sombra na de baixo, do lado oposto à luz (luz do alto à esquerda: embaixo e à direita da borda), com largura ≈ altura do degrau entre as peças (1–4 px numa cabeça de ~34 px), contornando a borda. Nas bordas voltadas para a luz não há sombra. Sem isso as peças flutuam e a ordem de profundidade some.
- Sombra em volume, não só de borda: em todo nível de realismo, inclusive em `chibi`, cada peça tem no mínimo 2–3 tons, com uma massa de sombra no lado oposto à luz e o tom intermediário, com largura definida pela ficha (padrão: ~25% da peça; ~10–15% no rosto). Preenchimento chapado não é estilo, é defeito. Peças com menos de 6 px de largura (lâminas, alças, dedos) usam no máximo 2 tons e não recebem sombra volumétrica.
- Planos de valor por região: em personagem a partir de `realista`, cada região do corpo (rosto, mãos, pés, pernas, tronco, braços) é modelada em planos — luz, meio-tom e sombra formam massas contíguas que descrevem a forma, mais reflexo e oclusão onde couber. Subformas mínimas, cada uma com lado de luz e lado de sombra: rosto (testa, órbita, maçã, ponte e ponta do nariz, boca, queixo, mandíbula); mão (dorso, nós, dedos separados, polegar); pé (peito do pé, bico, calcanhar, sola com contato); perna (coxa, joelho, canela, cada placa com faixa de reflexo própria). Peça com menos de ~10 px no menor lado: no máximo 3 planos e um brilho, sem pontos de valor soltos.
- Cor quebrada no `hiper-realista`: nenhum plano é um tom chapado. Dentro de cada plano a cor é modulada em passos pequenos de valor (≤ ~5 L* entre vizinhos) e, principalmente, de matiz e croma (temperatura da luz, reflexo do céu nas faces de cima e do chão nas de baixo, sujeira, oxidação, musgo, desgaste). A rampa de cada material é bidimensional (valor × matiz/croma), com 10–16 tons, não uma fila de 6–10. Degrau duro de valor só em borda de forma (silhueta, sobreposição, sulco entre placas). A modulação vem em **aglomerados de 2–5 px** que seguem a forma ou a textura do material (pinceladas, manchas de oxidação, veios), nunca em ruído pixel a pixel: ruído vira salpicado e o pixely passa a ler a imagem como reamostrada. Check: pixels da cor quebrada sem vizinho da mesma cor somam ≤ ~5% da região. Planos com poucos tons e degraus duros leem como recorte de cor (posterizado), mesmo com contraste alto: na referência do dono, 8,5–9 tons por janela 4×4 com desvio de L* ~9; no cavaleiro que o dono achou chapado, 4 tons com desvio 13–15. Em `realista` e abaixo, planos de 1–2 tons continuam válidos.
- Cota de tons da referência: ao copiar a distribuição de tons da referência para uma peça, (a) exclua da contagem as áreas que viram detalhe desenhado (olhos, boca, marcas), senão a cota escura do detalhe é gasta no material e aparece como mancha (na raposa, a mancha no topo da cabeça vinha das pálpebras); (b) a cota vale para a área que a peça ocupa na referência: se a forma mudar, recalcule-a na área nova, no mesmo recorte da referência, e os pixels acrescentados recebem o campo de sombra da peça, não o tom da borda antiga. Antes de rejeitar uma mudança de forma que piorou a métrica, confira se a piora vem só do tom na borda nova: aí o problema é a cota, não a forma.
- Peça plana com variação mínima: toda peça recebe pelo menos um gradiente fraco na direção da luz (ou a seção do sólido) antes de aplicar a cota de tons; com campo constante, a cota cai em ordem de varredura e vira listras horizontais.
- Deslocamento de tom por código (textura, escurecer ou clarear uma peça, deslocar a distribuição de tons) anda na rampa do material **ordenada por luminância** e para o próximo tom *distinto*, nunca por índice fixo ou numa lista extraída por frequência: rampas com tons repetidos (highlight = base) fazem a textura sumir, e listas fora de ordem trazem tom de outro matiz, sem erro aparente. Estar na paleta da referência não é estar na rampa do material (na raposa, a luva recebeu o verde-azulado da lista do couro da v11 à v13). Check: todo tom da peça fica a menos de ~25° de matiz da base do material, salvo hue-shift declarado na ficha; depois de mudar uma rampa, confira se as texturas continuam visíveis.
- Dithering com moderação: xadrez 2×2 ou pontos espalhados, para gradiente ou textura em tecido, pedra, pelo áspero; nunca em superfícies lisas (pele, metal polido).
- Textura por arranjo: material repetitivo (casca, escama, pena, telha, pelo, folhagem, pedra) é feito com um **elemento** pequeno (2–5 px) que representa o traço do material, repetido e orientado pelas linhas de fluxo, nunca pixel a pixel aleatório. Com Python, `tools/textura.py` sobre a peça já sombreada: `--fluxo traços.json` (as linhas de fluxo da passada 1), `--fluxo-auto contorno` (escama, pena, telha) ou `eixo` (casca, pelo comprido); `--posicao aleatoria` para material natural, `empacotada` (tijolo) para padrão regular; `--cor escuro` (o tom vizinho mais escuro da rampa; nenhuma cor nova); densidade 0,6–0,9, ou 0,3–0,5 (ou nada) em peça com menos de 10 px no menor lado e em `chibi`. Vem **depois** do valor pela forma e não muda o valor médio da massa. Sem Python, faça o mesmo à mão.
- AA manual só em curvas e diagonais, com tons intermediários da rampa (nunca alfa); evite em resoluções `baixa` e em estilos retrô de borda nítida; sem AA acidental.
- Decida cor, detalhe e AA no tamanho real: detalhe que vira borrão a 100% sai.
- Alfa binário (0 ou 255) em tudo, inclusive em efeitos: sombra projetada, brilho, glow e blush usam uma cor opaca da paleta ou saem.
- Pixels isolados: pixel solto em área plana (chuvisco) nunca é aceito. Fora isso, a regra depende do nível e do tipo: `realista` com referência, entre 50% e 120% da quantidade dela (estilos ricos usam pixel solto como AA e textura); `chibi` e `estilizado`, sem piso e com teto de 120% da referência fora de textura intencional; `hiper-realista`, conte só os pixels isolados fora dos aglomerados da cor quebrada, com teto de 120% da referência ou 2% da silhueta, o que for maior; efeito (partículas, faíscas), não se aplica; em cena, detalhe intencional (janela, ave, farol, corda) não conta; sem referência, nenhum fora de AA, textura e detalhe intencionais. Num lote de 36 itens, o piso de 50% reprovou exatamente os estilos e tipos que o dono aprovou.
- Contorno conforme o realismo (§1): completo em `chibi`, seletivo em `estilizado` e `realista`, nenhum em `hiper-realista` (bordas por contraste de valor). Contorno seletivo: a borda da silhueta voltada para a luz usa o tom mais escuro da rampa do próprio material; a borda do lado da sombra e a de baixo usam a cor de contorno. Com referência, use a cor de borda medida por material (ela pode ser colorida na volta inteira) e confira a luminância média da borda (±3 L*).
- Contraste entre peças sobrepostas: peças adjacentes do mesmo material (luva sobre bolsa, manga sobre túnica) diferem em pelo menos 1 degrau de rampa ou recebem contorno interno.
- Luz dinâmica na engine: gere normal maps (`_n`) e, quando aplicável, máscaras de brilho (`_glow`).

**Tiles**
- Um tamanho de tile para o projeto todo (ex.: 16, 32 px); respeite a grade.
- Conjunto mínimo por terreno: preenchimento, bordas, cantos internos e externos, e transição para cada terreno vizinho (ex.: grama→terra); mais 2–3 variações do preenchimento para quebrar a repetição.
- Planos: foreground, middleground (onde o personagem anda) e background com parallax, este menos saturado (ver Cena).

**Cena** (tipo `cena`)
- Perspectiva atmosférica é o "desfoque" do pixel art: pixel art não usa blur. Cada plano mais distante tem menos contraste, menos saturação, valores puxados para a cor do céu/névoa, menos tons por material (1–2 no plano mais distante), silhuetas simplificadas e nenhuma textura pixel a pixel. Exceção do `hiper-realista`: o fundo mantém forma e textura em escala menor, e a distância vem só de valor, saturação e mistura com a cor do céu.
- Alvos medidos (`tools/planos.py --realismo <nível>`): no plano mais distante, densidade de detalhe (mudanças de cor por pixel) na faixa do nível (§1: hiper 0,6–0,9×, realista 0,4–0,6×, estilizado 0,25–0,5× os do primeiro plano) e contraste (desvio de L*) entre 0,3× e 0,5× em todos os níveis; saturação ≤ 0,6×. Fundo abaixo do piso é tão errado quanto acima do teto. Se o fundo passar de 1,0× em contraste ou detalhe, refaça-o com massas maiores e menos tons. Alvos iniciais, a recalibrar com mais cenas de referência.
- Fundo com estrutura própria em escala menor: campos com divisas e sulcos, sebes, árvores isoladas e grupos de copas, telhados com variação, muralhas com ameias e sombra — simplificados (1–2 tons, sem textura pixel a pixel) até `realista`, mas presentes.
- Continuidade: pelo menos um elemento atravessa os planos e costura a profundidade — o caminho que estreita progressivamente, uma fileira de árvores ou cercas que diminui com a distância, um rio, o mesmo motivo (flores, arbustos, pedras) repetido em tamanho cada vez menor.
- Transição contínua entre planos, não degraus: um plano intermediário de verdade (meio-campo com detalhe médio: arbustos, sebes, prado em densidade média) entre a frente e o fundo; a mesma textura com célula cada vez menor e densidade decrescente com a distância (ex.: tufos de 3 px perto, 2 px no meio, 1 px adiante, massa lisa só no horizonte); névoa em gradiente, com a mistura com a cor do céu crescendo de forma contínua com a distância (não um tom fixo por plano); silhuetas de planos vizinhos sobrepostas e, na linha de encontro, dithering leve ou uma faixa de tom intermediário — só na transição. Check: `tools/planos.py --perfil` — nenhum salto de detalhe maior que 0,6 (log2) entre faixas vizinhas, salvo bordas de silhueta intencionais, e perfil crescendo de forma aproximadamente monotônica do horizonte para a frente.
- Construção assentada no terreno: castelo, torre, casa, ponte ou muro é desenhado junto com o terreno onde está, não colado por cima. A base acompanha a curva do chão (no morro: rocha aflorando sob as muralhas, aterro ou talude, muralha externa descendo a encosta em degraus); linha reta pousada sobre uma curva só em chão plano. A construção projeta sombra e tem contato escuro de 1 px no chão (regras de sombra abaixo), também nos planos distantes, em tom da névoa. O caminho chega à entrada (portão, porta, ponte). Pelo menos um elemento do terreno cobre parte da base (árvores ou arbustos à frente da muralha, casas subindo a encosta, a borda do morro passando à frente do pé da torre). Construção e terreno têm o mesmo lado de luz e a mesma mistura de névoa; a construção não fica mais nítida que o próprio morro. Ordem: terreno com o lugar da construção reservado (platô, rocha, rampa), depois a construção, por último a sobreposição e a sombra.
- Contorno só no primeiro e no segundo plano; planos distantes sem contorno ou com contorno na cor de sombra do próprio plano.
- Orçamento de detalhe: o detalhe mais fino e o maior contraste ficam no ponto focal (personagem) e no primeiro plano; o fundo recebe massas. Nada no fundo tem contraste local maior que o ponto focal.
- Vegetação (o que funcionou): textura em aglomerados de 3–5 tons, variação de tamanho, flores multicoloridas espalhadas sem padrão regular. Use o mesmo cuidado nos outros materiais da cena.
- Aberturas na folhagem (copa, arbusto, grama alta) mostram céu ou fundo com pelo menos o tamanho de um aglomerado de folhas (≥ 6 px de área no tamanho nativo; maior em realismo alto) e borda de folhas recortada, perto da borda da copa ou entre grandes massas — nunca ponto solto no meio. Check: componente de céu/fundo cercado de folhagem com menos de ~6 px é furo; feche com folhas ou alargue a abertura.
- Volume de cenário: copa, tronco, colina, torres e casas têm lado de luz e lado de sombra coerentes com a luz da cena, com a mesma regra de massa de sombra das peças.
- Sombra projetada no chão por personagem, árvore e objetos, na direção oposta à luz, em tom da rampa do chão; oclusão de contato onde objetos se tocam (costas no tronco, corpo na grama, base de casas e torres).
- Luz de recorte (rim light) opcional no ponto focal para separá-lo do fundo.

## 7. Entregáveis por personagem

- Direções exigidas pelo jogo e animações (`idle`, `walk`, `run`, depois ataque, pulo, dano, morte), com frames de referência:

| Animação | Frames | Poses-chave |
| --- | --- | --- |
| idle | 4–8 em loop | respiração sutil |
| walk | mín. 4; 6–8 para suavidade | contato, baixo, passagem, alto |
| run | 4–8 em loop | impulso, suspensão, contato inclinado, recuperação |
| ataque | 3–6 (retrô/simples); 8–12 (fluido/detalhado) | preparo (antecipação), golpe/arco, *hitstop*, recuperação |
| pulo | 5 | agachar, impulso, pico, queda, pouso (squash no impulso e no pouso) |
| morte | 6–8 | impacto, desequilíbrio, queda, repouso no chão |

  Aplique antecipação, squash and stretch, follow-through e arcos. Quadros mais longos dão peso, mais curtos dão leveza; ajuste o timing testando no jogo. Use onion skin; tweening só em movimentos simples.
- **Roteiro de movimento temporalmente denso:** antes de desenhar ou gerar um ciclo, descreva o movimento em três estágios físicos objetivos — *estado inicial → transições por fase (antecipação, ação, follow-through) → conclusão ou retorno ao loop* — evitando adjetivos abstratos de humor. Em ciclos dinâmicos (`walk`, `run`, galope), parta de uma pose já em movimento em vez de repouso rígido.
- **Espaço de movimento antes de animar (*reframe*):** para ações amplas (pulo, golpe, projétil, queda), expanda o canvas em escala nativa 1:1 antes de animar com `normalizar_sprite` (`enquadrar=true`, `enquadrar_escala` entre `1.3` e `1.8`, `enquadrar_ancora="base"` para pulo ou lado oposto ao golpe), evitando `borda_cortada` e preservando o deslocamento `(offset_x, offset_y)` do pivô em todos os quadros.
- **Limpeza e polimento pós-auditoria:** após unificar a paleta da folha (`normalizar_sprite` com `sheet="WxH"` em OKLab quando houver cintilação), rodar a auditoria temporal (`checar_sprite` com `sheet`/`quadros` e `loop=true` para ciclos fechados) e `revisar_sprite`, faça o retoque dos 10% finais (pixels soltos, tempo de *hitstop*/FPS) em editor de pixel art (Aseprite, Piskel ou integração `aseprite-mcp`).
- Arquivos no padrão `<dir>_<anim>.png` mais mapas auxiliares; mantenha caminhos de export existentes.
- `.aseprite` com camadas (incluindo `bones`) e tags; PNG base para refinamento.
- Spritesheet: todos os frames com o mesmo tamanho e o mesmo pivô; PNG ou GIF, nunca JPG; padding entre frames conforme a documentação da engine.
- Importação na engine (registre como pedido a quem cuida do código): filtro Point/Nearest, sem compressão com perdas, sem mipmaps, câmera pixel-perfect.

## 8. Fluxo de cada rodada

1. Confira as informações obrigatórias (§1) e pergunte o que faltar. Depois publique os parâmetros resolvidos e, se houver referência, a ficha de referência. Verifique se o binário `pixely` está disponível (`pixely versao` ou MCP ativo); se faltar, informe o comando de instalação (README do repositório) e declare que a rodada rodará sem o binário.
2. Em personagem ou criatura que será animado ou em set de direções de produção, valide uma vista (frente, idle) com a camada `bones` visível antes do set inteiro e confira a pose pelo overlay dos ossos (§3 Pose). Em pranchas de conceito ou exploração visual, `bones` é opcional. Em cena com `criatividade` `média` ou `alta`, mostre antes os roteiros e as miniaturas (§2, item 7).
3. Verifique a proporção por código ou overlay: marque os marcos do cânone sobre o sprite e confira desvios de mais de 1 px. Ao replicar uma referência, com o mesmo extrator na referência e na versão (§4):
   - **Geometria antes de tom:** meça posição e forma de cada peça no mapa de material (IoU por peça e deslocamento do centro); para peça cujo material se confunde com o vizinho (orelha × cabeça, ambas pelo), ajuste a silhueta externa contra qualquer pixel opaco da referência. Peça deslocada mais de 2 px ou com IoU de peça abaixo de ~0,85 tem a geometria corrigida antes de qualquer ajuste de tom: em peça grande, erro de posição domina o erro da região e esconde o efeito do sombreamento (na raposa, posição e forma baixaram o tronco de 17,6 para 13,8; os ajustes de tom, mais 0,7).
   - **Por região:** compare cabeça, tronco, pernas e acessórios com erro de cor após redução 4× e ataque a pior região a cada rodada. Meça todas as regiões e a peça inteira antes e depois de cada mudança: as vizinhas mudam junto, e num sombreamento que conserva a proporção de tons o defeito costuma migrar em vez de sumir. IoU de silhueta sozinho não mede a melhora interna; textura fora de fase engana a métrica por pixel: mudança que só altera textura (dobras, trama, pelo) é aceita se o erro por região não piorar e o histograma local de valor da região ficar mais perto do da referência, além dos dois verificadores.
4. Rode os checks automáticos — usando `checar_sprite` / `pixely checar` (§10, sem Python) como caminho padrão — e mostre o painel cor / silhueta preta / escala de cinza (`--painel`):
   - superfície por região do personagem (`tools/regioes.py`; rosto, mãos e pés ampliados ×4 no painel): planos pelos tercis de L* — na faixa de luz e na de sombra, ≥ 2 manchas de ≥ 3 px em região com 150 px ou mais e maior mancha da faixa ≤ ~80%; no `hiper-realista`, cor quebrada — média de ≥ 7 tons distintos por janela 4×4, desvio de L* na janela ≤ ~10 e ≤ 5% de pixels com vizinhança 3×3 de uma cor só (fundo do hiper: ≥ 6 tons por janela; no metal polido, desvio de L* por janela até ~15, porque o quase-preto ao lado do quase-branco é a assinatura do material). Limites iniciais, calibrados na referência do dono;
   - montagem (a partir de `realista`): painel ×4 por região — cabeça e ombro, braço e mão, perna e joelho, pé — com as camadas de construção e de fluxo ao lado, conferido contra a versão anterior; não há métrica automática confiável de montagem (quinas côncavas, salto do terminador e salto de valor nas costuras não separaram as versões);
   - volume por peça (a partir de `realista`): valor pela forma conferido no zoom ×4 (faixa de luz paralela ao eixo, deslocada para a luz, sem anel escuro em toda a volta) e o `pillow` do pixely sem subir em relação à versão anterior — não há métrica automática confiável para isso ainda; com `tools/volume.py` e a máscara de peças: na faixa de 2–4 px de cada junção, L* ≥ 6 abaixo da mediana das duas peças; na faixa de 1–4 px abaixo/à direita de cada sobreposição, L* ≥ ~4 abaixo do resto da peça de baixo, e a faixa oposta sem escurecer; em lâminas, a sequência claro→escuro uma vez por lâmina, com faixas de ≥ 6 px; cada peça de aço com > 60 px com pixels de L* > ~80 e < ~25;
   - silhueta: 0 px transparentes cercados pela silhueta (buracos); em cena opaca, feche a máscara do personagem e de cada objeto principal (fechamento morfológico de raio 2): pixel de fundo que o fechamento preenche é furo, salvo espaço negativo intencional (entre braço e corpo, entre pernas) com ≥ 3 px de largura;
   - valor: materiais adjacentes com diferença de luminância da base ≥ 12 e distinguíveis em cinza. Dentro de uma rampa, compare só os tons realmente usados e com a referência: o menor degrau não pode ser menor que o da referência para o mesmo material (não use limite fixo; a própria referência pode ter degraus de 9–10);
   - linhas (a borda cortada pelo quadro em `retrato` e `plano médio` não conta): cantos em L na borda da silhueta ≤ 2% sem referência; com referência, mostre a razão gerado/referência e exija ≤ 1,0×;
   - paleta: nenhuma cor fora da paleta mestre; nenhum pixel semitransparente;
   - revisor (crítico v0.5 no binário `pixely`, §10): rode a ferramenta MCP `revisar_sprite` (ou `pixely revisar <img.png> --realismo <nível> [--paleta pal.gpl]`) em cada asset e anexe o JSON ao painel. Corrija os defeitos `confirmada` antes de entregar; trate `apenas_modelo` como dica a conferir no zoom; ignore `invalidada` e `instavel`. Nunca use P(`limpo`) como nota de qualidade: ele mede higiene, e arte rica e texturizada parece "menos limpa";
   - entrega: sprite, prop e personagem com fundo transparente (alfa 0) e silhueta ocupando 10–90% do quadro (em peça modular isolada use `tipo="peca"`, que dispensa o piso de 10% e checa o orçamento de 4–12 cores); cena e tile opacos; nenhuma cor cobrindo mais de ~40% da silhueta (área chapada); sem borda cortada; pixels isolados dentro da regra da §6; em spritesheets/animações, confira tamanho uniforme dos quadros, paleta e auditoria temporal (`flicker_paleta`, `estabilidade_area`, `estabilidade_altura`, `deriva_pivo` e `fechamento_loop` com `loop=true`) com `checar_sprite` (`sheet` / `quadros`), usando `normalizar_sprite` (`sheet` em OKLab) se houver flicker de paleta; em sistemas modulares, audite camadas empilhadas (`camadas`), normal map OpenGL (`normal_map`), máscaras (`mascara`) e isolamento de rampas de *palette swap* (`rampas_isoladas`);
   - cena: `checar_sprite` (`tipo="cena"`, `perfil=true`) / `pixely checar --tipo cena --realismo <nível> --perfil` (ou `tools/planos.py --realismo <nível>`) para conferir razões fundo/frente nas faixas da seção Cena com a caixa do plano distante; assunto ocupando a fração do quadro do enquadramento (§1); aberturas na folhagem sem furos; `--perfil` sem saltos; pelo menos um elemento de continuidade; contraste local do ponto focal ≥ o do fundo; sombra projetada sob personagem e objetos; cada construção conferida no zoom nativo ×4 (base sem linha reta sobre terreno curvo, sombra ou contato escuro, caminho até a entrada, terreno sobrepondo a base);
   - com referência medida: marcos (olhos, nariz, boca, pés) a ±2 px e inclinações a ±3°; fração de transições suaves e largura das bandas a ±15% por material;
   - **dois verificadores independentes** quando houver otimização automática ou ferramentas disponíveis: (a) um discriminador da referência (distância até ela; P(real) em blocos de validação ≥ versão anterior) e (b) um crítico treinado em dataset amplo, como o pixely (`tools/README.md`). O crítico é **guarda, não alvo**: em `chibi`, `estilizado` e em cena ou tile opacos, só a classe `reamostrado` (borrão, reamostragem, JPEG) reprova; `flat`, `bandas`, `pillow` e `chuvisco` só reprovam quando sobem acima do valor da **própria referência** (sem referência: mais de 10% acima da versão anterior e acima do lote aprovado). Quando a referência tem o traço (ex.: `bandas` 0,46), o gerado pode chegar até o valor dela. Nos demais casos, leia de forma relativa: nenhum defeito sobe mais de 10% em relação à versão anterior e chuvisco fica ≤ 1,1× o da referência. O `limpo` não é critério de aceite (num lote de 36, os itens aprovados pelo dono tinham menos `limpo` que os demais), e a classificação de modo do crítico não é juiz. Mudança que só um verificador aprova (ex.: ruído que engana o discriminador) é rejeitada.
5. Mostre prévias ampliadas (3x/6x, nearest neighbor) e GIF das animações.
6. Liste o que mudou em relação à versão anterior e o que precisa de aprovação.
7. Mudanças que afetem o código (escala, luz, nomes de arquivo, pivô) viram pedidos explícitos a quem cuida do código, não alterações por conta própria.
8. Registre a rodada no log de aprimoramento (seção 9).

## 9. Aprimoramento contínuo (SkillOpt)

O [SkillOpt](https://github.com/microsoft/SkillOpt) é um otimizador offline em lote: precisa de um conjunto de casos com nota, um conjunto de validação separado e credenciais de um provedor de LLM, e só mantém uma edição da skill se ela melhorar a nota de validação. Ele não roda a cada rodada. Por isso, em cada rodada:

1. Acrescente um registro em `docs/arte/skill-feedback.jsonl` (ou no caminho que o projeto definir; fora de um repositório de arte, use `~/.local/share/pixel-artist/feedback.jsonl` e informe o caminho ao usuário) com: pedido, parâmetros resolvidos, arquivos gerados, feedback do usuário, status (`aprovado`, `ajustado`, `rejeitado` ou `pendente` quando uma prancha de conceito aguarda revisão no board) e a regra da skill que falhou, se houver.
2. Converta cada feedback em um critério verificável (ex.: "ombros = 2 cabeças ±1 px", "nenhuma cor fora da paleta") para servir de rubrica.

Periodicamente (ex.: a cada 20+ casos registrados), e apenas com autorização do usuário:

3. Rode o SkillOpt com esses casos como benchmark, separando uma parte para validação.
4. Apresente o diff entre a skill atual e o `best_skill.md` gerado, com a nota antes e depois.
5. A skill só muda após aprovação explícita do usuário. Nunca edite esta skill automaticamente.

## 10. Ferramentas de medição e loop gerador × discriminador

Quando houver Python (numpy, scipy, Pillow), meça com as ferramentas em `tools/` (uso em `tools/README.md`); sem Python, faça as mesmas verificações a olho e declare isso.

- `extract.py`: ficha da referência por código (materiais, níveis, luz, bandas, contorno; marcos com `--marcos`).
- `zoom.py` e `overlay.py`: ampliação lado a lado de uma região; borda de um material da referência sobre a gerada, com IoU e chamfer.
- `disc.py`: discriminador de estilo da referência (patches 8×8, regressão logística).
- `planos.py`: checks de cena (contraste, saturação e detalhe por plano, com a faixa de detalhe do nível em `--realismo`; ponto focal × fundo; `--perfil`). Sem `--fundo`, a caixa começa onde o terreno começa e pega a largura toda: passe a caixa do plano distante.
- `volume.py`: volume por peça a partir da máscara de peças (coerência de orientação do gradiente, oclusão nas junções, sombra nas sobreposições, extremos de valor do metal).
- `regioes.py`: superfície por região (tons, maior cor, planos de valor, tons por janela 4×4, desvio de L*, vizinhança uniforme) e ampliação ×4.
- `roteiro.py`: roteiros de cena afastados entre si e o prompt de arte de cada variante (§2, item 7).
- `normalizar.py`: recupera a grade de uma imagem com pixels falsos (difusão, upscale suave, JPEG): período e fase por eixo, célula pela mediana do miolo, alfa binário e cor quantizada; imprime a confiança da grade (§4).
- `textura.py`: textura procedural por arranjo de elementos, orientada pelo fluxo e colorida só com a paleta (§6, Textura por arranjo).
- Binário `pixely` (MCP desta skill; zero dependências Python; instalação no README do repositório):
  - **`revisar_sprite` / `pixely revisar`** (crítico v0.5 de 12 defeitos com mapa por pixel + revisor em 3 camadas): lê PNG e JPEG, aceita `realismo`, `paleta` opcional (`.gpl`, `.hex`, `.txt`, `.json`, `.png`), `corrigido` e `painel`. Confirma ou invalida cada suspeita por correção contrafactual na região e devolve só defeitos confirmados ou estáveis, com a caixa da região, a evidência e a regra desta skill. Roda em CPU (~0,15 s por imagem; sprite já revisado sai do cache).
  - **`checar_sprite` / `pixely checar`**: checks determinísticos da §8 sem Python — alfa binário (com `permitir_alfa_sombra` opcional para sombras de contato nos pés), buracos internos + fechamento raio 2, cantos em L, isolados, borda cortada, aderência à paleta mestre (`.gpl`/`.hex`/`.json`/`.png`), painel cor | silhueta | cinza, modo cena (`tipo="cena"`, `perfil=true`), consistência e auditoria temporal de spritesheet/animação (`sheet="WxH"` ou `quadros="pasta/"`, mais `loop=true` para `fechamento_loop`, além de `flicker_paleta`, `estabilidade_area`, `estabilidade_altura` e `deriva_pivo`) e auditoria modular (`tipo="peca"`, `camadas`, `normal_map`, `mascara`, `rampas_isoladas`).
  - **`normalizar_sprite` / `pixely normalizar`**: recupera a grade de imagens com pixels falsos (PNG ou JPEG) ou encaixa em `tamanho="WxH"`, com `chroma_key` opcional, mediana do miolo, alfa binário, quantização CIELAB em `paleta` (ou paleta mestre conjunta em OKLab para folhas com `sheet="WxH"`), composição opcional de camadas (`compor`) antes de `contorno_seletivo` para evitar costuras internas, e enquadramento pré-animação em escala 1:1 sem reamostrar (`enquadrar`, `enquadrar_escala`, `enquadrar_ancora`, `enquadrar_preenchimento`, devolvendo `offset_x`/`offset_y`).
  - **`gerar_direcao` e `proximo_quadro` / `pixely gerar`**: gerador condicionado na paleta da entrada. Só aceita sprites de **até 64×64 em escala nativa** (faixa útil: 48–62 px de altura); não reduza um sprite maior para caber (a redução perde contorno e detalhes antes do gerador). Fora do estilo LPC o acerto em personagens detalhados é ~0,40: use no máximo como esboço de volume da vista de costas e desenhe/revise à mão.
- Gosto do dono: quando houver o modelo de gosto do repositório (`experiments/avaliacao/gosto/`, embedding DINOv2), use o voto dele só para **ordenar variantes de um mesmo lote**, nunca como portão; o juiz de gosto continua sendo o voto do dono.
- As caixas das ferramentas são relativas ao recorte (padrão: caixa da silhueta da referência); confira a origem que cada script imprime.

Ao otimizar parâmetros automaticamente (loop tipo GAN, sem gradiente):
- o discriminador é independente do gerador (só lê PNGs) e é validado em blocos que não usou no treino; a aprovação de uma versão vale antes e depois do retreino;
- a pontuação do gerador inclui um termo estrutural (erro por região contra a referência), para não "enganar" o discriminador destruindo a forma;
- o vencedor é escolhido pela validação, nunca pelo treino;
- vigie exploits (ruído, dithering ou textura que só um verificador aprova): valem os dois verificadores da §8, item 4;
- as features de maior peso do discriminador são dicas do que corrigir, não alvos a forçar.

