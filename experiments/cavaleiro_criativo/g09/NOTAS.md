# NOTAS: cavaleiro sob a árvore (g09)

## Parâmetros

`modo=realista · detalhe=alto · res=cena 320×180 (cavaleiro sentado ~48 px, cabeça 10 px) · tipo=cena (4 planos: campo florido / cavaleiro e árvore / planície, caminho e vila / colina, castelo e céu) · paleta=mestre própria (90 cores, 86 usadas) · luz=contraluz de sol baixo atrás da vila · criatividade=alta (variados: enquadramento, ponto de vista, luz, clima de paleta e detalhe narrativo)`

Suposições declaradas: não há guia de estilo nem referência, então valem o modo `realista`* e a paleta proposta aqui. A cena tem 16:9 e 320×180. Tudo o que o pedido fixou foi mantido.

## Arquivos

| Arquivo | Conteúdo |
| --- | --- |
| `roteiros.md` | 4 roteiros (eixos do `roteiro.py --seed 109`, com detalhe narrativo concreto em cada um) |
| `roteiro_saida.txt` | saída bruta do `roteiro.py` |
| `miniaturas.png` | as 4 miniaturas, 48×27 com 4 valores, ampliadas 4× lado a lado |
| `cena.png` / `cena_x4.png` | cena nativa, RGB opaca / 4× nearest |
| `gerar.py` | gera as miniaturas e a cena (`pixely/.venv/bin/python -I gerar.py`), com seed fixa 109 |
| `checks.py` | checks de paleta, alfa, cor dominante, pixels isolados e luminância; gera `painel_cor_cinza_valor.png` |
| `painel_cor_cinza_valor.png` | painel cor / escala de cinza / valor limiarizado (silhueta), 2× |

## Roteiro escolhido: V4 (contraluz e companhia)

O usuário não estava presente, então a escolha seguiu os critérios da §2.7:
- **Silhueta legível:** com contraluz, o cavaleiro, a árvore e o corvo viram massas escuras contra a planície e o céu claros. No painel limiarizado, o cavaleiro sentado, o corvo no joelho e o elmo continuam reconhecíveis em preto.
- **Ponto focal claro:** o maior contraste local da cena está no cavaleiro (L* σ = 29,9 contra 7,4 no fundo), e o sol e a vila puxam o olhar pelo caminho até o castelo.
- **Leitura em cinza:** são 4 valores bem separados (céu ~183, colina e castelo ~167, grama ~111, armadura ~65, tronco ~40).
- **Distância da solução óbvia:** V4 quebra o maior número de padrões (veja abaixo). A V3 (cavaleiro grande à esquerda) repetia a árvore emoldurando a esquerda, e a V1 deixava o cavaleiro pequeno demais para o pedido.

## Padrões quebrados (§6)

1. **Luz alto-esquerda → contraluz.** O sol baixo fica atrás da vila (x=190, y=90). Os objetos recebem luz de recorte nas bordas voltadas ao sol, e as sombras projetadas vêm para a frente e para a direita.
2. **Horizonte no meio → horizonte em y=113 (63% da altura).** A câmera baixa deixa o céu dominante.
3. **Árvore emoldurando a esquerda → árvore na lateral direita.** A copa fecha o canto superior direito.
4. **Objeto centralizado → cavaleiro no terço direito.**
5. **Caminho pela borda de baixo → caminho entrando pela lateral esquerda**, que segue em curva até a vila.

## Detalhe narrativo

Um corvo pousado na joelheira do cavaleiro encara o pedaço de pão na mão dele, e uma migalha está caindo. O elmo, com a pluma vermelha, foi largado na grama ao lado. A cena conta que ele parou para comer e está dividindo o lanche com um bicho que apareceu. O corvo fica recortado contra a planície clara para ler no tamanho nativo, e é menor e de contraste mais baixo que o rosto e a armadura, então não compete com o ponto focal.

## Paleta mestre (90 cores; rampas do escuro para o claro)

- **Céu:** 6 tons lilás → pêssego. Sol: 2 tons. Nuvem: 3.
- **Colina:** 3 tons. Castelo: 3 tons. Janela acesa: 1. Tudo puxado para o lilás do céu (perspectiva atmosférica).
- **Planície:** 3 tons. Parede: 3. Telhado: 3. Caminho: 4.
- **Campo médio:** 5 verdes menos saturados. Grama do primeiro plano: 7 tons de esmeralda (`#0d3631` → `#3fb578` → `#c8eaa0`, este último para as pontas em contraluz).
- **Casca:** 5 tons. Folha: 6.
- **Aço:** 6 tons (`#1a1b2a` → `#929bb6`, mais o especular quente `#f6e2c8`). Pele: 4. Cabelo: 3. Capa: 4. Couro: 3. Contorno: `#17121f`.
- **Flores:** vermelho 3, amarelo 3, violeta 3, branco 2, rosa 2, azul 2.

São 90 cores, acima da faixa "32–64 moderno coeso" da §2.5 e abaixo do limite de ~128. A cena usa 86 delas.

## Checks

| Check | Resultado |
| --- | --- |
| Paleta | 0 cores fora da paleta mestre (assert no `gerar.py` e no `checks.py`) |
| Alfa | PNG RGB opaco, 0 pixels semitransparentes |
| Área chapada | a cor mais frequente cobre 8,7% da imagem (limite ~40%) |
| `planos.py --frente 156,180 --fundo 94,34,146,104 --foco 212,103,272,152` | fundo/frente: contraste **0,43** (≤0,5 ✓), saturação **0,53** (≤0,6 ✓), detalhe **0,26** (≤0,5 ✓); foco σL* 29,9 ≥ fundo 7,4 ✓ |
| `planos.py` com as caixas padrão | contraste 1,38 ✗, saturação 0,50 ✓, detalhe 0,34 ✓. A faixa padrão de 20–45% da altura pega a copa escura da árvore contra o céu, caso que o próprio script manda corrigir passando a caixa do fundo. Por isso vale a medida acima. |
| Pixels isolados em área plana | céu 0; colina e castelo 2 (janelas acesas, intencionais); campo médio 17 (flores de 1 px, textura intencional); frente 5; cavaleiro 2 (olho e especular) |
| Sombra projetada | presente sob o cavaleiro, a árvore e o elmo, em tons da rampa da grama, na direção oposta ao sol. Há oclusão de contato nas costas contra o tronco, no assento e nos pés. |
| Contorno | só no primeiro e no segundo plano (cavaleiro, elmo e copa). Colina, castelo e vila não têm contorno. |
| Proporção | cabeça 10 px, ombros 20 px (2 cabeças ✓), coxa e canela ~19–20 px (2 cabeças cada) |
| pixely v0.2 (`runs_v2/final/w64_d4`, crítico local) | `reamostrado` 0,010 ("parece pixel art" ✓; é a única classe válida em cena opaca, §8). As demais classes saem da distribuição em cena e não foram usadas. |

## O que não foi feito ou ficou limitado

- O usuário não escolheu entre as miniaturas. A escolha foi minha, pelos critérios declarados.
- Não havia referência, então não há ficha medida nem discriminador. Também não houve versão anterior para a leitura relativa do pixely.
- As miniaturas são esboços muito grosseiros: servem para silhueta e valor, não para pose.
- O rosto tem só 10 px e está em contraluz. A expressão se reduz a olho, nariz e barba. O cavaleiro foi desenhado inteiro em capsules e polígonos, sem camada `bones` nem `.aseprite`.
- Não houve overlay dos marcos do cânone; a proporção foi conferida pelas coordenadas.
- A colina ainda tem um perfil bem regular (um cone suave), e a divisa luz/sombra dela é uma única curva.
- Não registrei a rodada em `skill-feedback.jsonl` (§9) porque a regra deste trabalho proíbe alterar arquivos fora de `g09/`.
