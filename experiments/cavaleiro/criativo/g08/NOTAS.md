# g08: cavaleiro sob a árvore (criatividade alta)

## Parâmetros

`modo=realista · detalhe=alto · res=cena 320×180 (cavaleiro sentado ≈ 60 px de altura, cabeça ≈ 9 px) · tipo=cena (4 planos: moldura/campo florido, cavaleiro+árvore, prado médio+caminho, vila+colina+castelo+céu) · paleta=mestre própria (70 cores) · luz=da direita (sol baixo de amanhecer) · criatividade=alta`

Pelo roteiro 1, variei composição, ponto de vista, momento e luz, clima de paleta, escala e detalhe narrativo. Não houve guia de estilo do projeto, então a paleta e a luz foram definidas aqui. O que o pedido diz explicitamente foi mantido: armadura, sentado e escorado, árvore em segundo plano, campo florido colorido com grama esmeralda, caminho até a vila no pé da colina e castelo fortificado no topo.

## Roteiro escolhido

Roteiro 1 de `roteiros.md`: moldura de hastes e flores, cavaleiro de frente olhando para fora da cena, amanhecer com neblina baixa, pastel nos planos distantes e cavaleiro de tamanho médio. Os motivos da escolha (silhueta, ponto focal, leitura em cinza, distância da solução óbvia e compatibilidade com o pedido) estão no fim de `roteiros.md`. O usuário não estava presente, então a escolha foi minha e está declarada.

## Padrões quebrados (§6)

1. **O caminho entra pela lateral esquerda**, e não pela borda de baixo. Ele faz um S até a vila.
2. **A árvore e a massa principal ficam do lado direito.** A copa emoldura o alto à direita, e o castelo fica livre à esquerda.
3. **A luz vem da direita** (sol baixo atrás da cumeeira), e não do alto à esquerda. Por isso o flanco direito da colina e as faces direitas das torres estão iluminados, a borda direita do aço tem brilho e a sombra projetada vai para a esquerda e para baixo.
4. O horizonte também ficou fora do meio, a ≈ 56% da altura.

## Detalhe narrativo

Uma **flecha de penas claras cravada no tronco, um palmo acima do elmo** (x 259–270, y 87–94), com uma fenda escura na casca no ponto de entrada. É rastro de ação recente: houve uma emboscada à noite e o tiro passou rente. Lê no tamanho nativo porque a haste e as penas claras ficam sobre a casca escura, e não compete com o ponto focal: tem 1 px de espessura, fica fora da silhueta e o contraste é menor que o do aço.

## Paleta (70 cores, todas na `PAL` de `gerar_cena.py` e em `paleta.json`)

| Material | Tons |
| --- | --- |
| Céu pastel | 5 bandas (S0–S4), mais nuvem, sol e neblina |
| Planos distantes | cumeeira 1, colina 2, castelo 2, telhados 2, paredes 2 (de 1 a 2 tons por material) |
| Prado | distante 2, médio 3, esmeralda do primeiro plano 5 (E1–E5) |
| Caminho | perto 4, longe 2 |
| Árvore | tronco 4, copa 5 |
| Cavaleiro | aço 5 + contorno `O`, sobreveste vermelha 4, ouro 3; o cinto e o punho usam a rampa do tronco |
| Flores | 6 matizes × 2 (vermelho, amarelo, branco, violeta, rosa, azul), mais 3 tons pastel no prado médio |

A saturação alta fica só na grama esmeralda e nas flores do primeiro plano e no vermelho da sobreveste (o ponto focal). Os planos distantes são pastel e frios.

## Checks (`checks.py` → `checks.json`)

| Check | Resultado | Situação |
| --- | --- | --- |
| Cores fora da paleta mestre | 0 (70 cores distintas = 70 da paleta) | ok |
| Pixels semitransparentes | 0 (cena opaca) | ok |
| Área chapada | maior cor = 22% da silhueta do cavaleiro; 7% da cena | ok (≤ 40%) |
| `planos.py --frente 150,180 --fundo 20,0,176,104 --foco 230,92,292,155` | fundo/frente: contraste **0,34**, saturação **0,30**, detalhe **0,21**; contraste do foco 20,1 contra 5,3 do fundo | ok (alvos 0,5 / 0,6 / 0,5) |
| Sombra projetada | 638 px de sombra no chão à esquerda e abaixo do cavaleiro; oclusão de contato sob o corpo e nas costas contra o tronco | ok |
| Valor entre materiais adjacentes (luminância da base) | aço×vermelho 68, vermelho×grama 21, aço×casca 83, casca×prado 39, vermelho×casca 15, copa×céu 123, caminho×grama 75, colina×prado distante 18 | ok (≥ 12), exceto o castelo×céu, com 11,1 |
| Cantos em L na borda da silhueta do cavaleiro | 14 / 301 = **4,7%** | **não atende** (alvo ≤ 2%) |
| Buracos na silhueta do foco | 386 px | não se aplica a cena opaca: são espaços negativos (entre braço e tronco, entre perna e espada) onde aparecem grama e casca |
| Pixels isolados | 6 no céu chapado; os demais são flores de 1 px e pontas de lâminas de grama (textura intencional); 18 dentro do cavaleiro (brilho especular, fenda do visor, emblema) | aceitável |
| pixely v0.2 (`predict.py --run runs/v02`) | `reamostrado` 0,02, ou seja, "parece pixel art"; as outras classes não valem para cena opaca (§8) | ok |

Sobre a caixa do fundo: na primeira medição usei `20,0,200,100`, que pegava a borda esquerda da copa (x ≥ 178). Com ela a razão de contraste dava 0,74, e o motivo eram os tons escuros da folhagem, não o fundo. A caixa certa cobre só a colina, o castelo, a vila e o céu atrás deles: `20,0,176,104`. Com a variante `30,45,176,104` (só a colina e a vila, sem o céu alto), a razão de contraste fica em 0,39 e também passa. Antes da medição final, clareei e aproximei os tons da colina, do castelo, dos telhados, das paredes e da neblina.

## Arquivos

- `gerar_cena.py`: gera a cena (`python -I gerar_cena.py`) e escreve `cena.png`, `cena_x4.png`, `painel.png` (cor | cinza | silhueta do foco), `paleta.json` e `mascara_foco.npy`.
- `miniaturas.py`: gera `miniaturas.png` (4× com rótulos) e `miniaturas_nativas.png` (48×27 cada).
- `checks.py`: roda os checks e o `planos.py` e escreve `checks.json`.
- `roteiros.md` e `roteiro_saida.txt` (saída bruta do `roteiro.py --seed 108`).

## O que não ficou bom ou ficou de fora

- Os cantos em L na borda do cavaleiro ficam em 4,7%, acima do alvo de 2%. A maior parte vem de cantos retos de peças retangulares (base da lâmina, sola e pomo) e da pluma, que ficou fina depois da limpeza de *doubles*.
- O castelo fica a 11,1 de luminância do céu, abaixo do degrau de 12. Foi deliberado, pela perspectiva atmosférica, mas é uma exceção à regra de valor.
- A perna erguida lê como joelho e canela sob o braço. A coxa fica quase toda escondida pela sobreveste.
- Não há `.aseprite` nem camadas: cena gerada só por código.
- O registro no `skill-feedback.jsonl` (§9) não foi feito, porque a regra é só escrever nesta pasta.
