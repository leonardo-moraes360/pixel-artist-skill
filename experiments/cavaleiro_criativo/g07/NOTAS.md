# g07: cavaleiro escorado na árvore, criatividade alta

## Parâmetros

`modo=realista (cabeça 9 px, ~7 cabeças) · detalhe=alto · res=320×180 (cena) · tipo=cena (5 planos: campo florido, prado com árvore e cavaleiro, campos e vila na neblina, colina com castelo, céu) · paleta=mestre própria (62 cores) · luz=sol baixo à direita e à frente · criatividade=alta (variados: enquadramento, ponto de vista, momento/luz, clima de paleta, escala, detalhe narrativo)`

Suposições: não há guia de estilo nem referência, então não existe ficha de referência. A paleta foi definida para esta cena. Os itens do pedido valem acima do roteiro: grama esmeralda saturada e campo colorido.

## Roteiro escolhido: 3 (de 4, `roteiro.py --seed 107`)

A escolha segue os critérios do §2.7.4:
- **Silhueta legível:** a câmera alta põe o cavaleiro contra o prado médio e o caminho claro, sem céu atrás. A cabeça escura fica sobre o caminho ocre. Nos roteiros 1 e 4 o cavaleiro é pequeno demais para ler o gesto de soprar.
- **Ponto focal claro:** o aço tem o maior contraste local da cena (desvio de L* 15,3 contra 11,7 no campo florido e 7,4 no fundo).
- **Leitura em cinza:** as camadas se separam por valor. O céu e a neblina são claros, a copa é escura, o prado tem valor médio e o primeiro plano é médio-escuro com pontos claros (ver `painel.png`).
- **Distância da solução óbvia:** a solução óbvia é árvore à esquerda, cavaleiro olhando para a direita, caminho entrando por baixo, horizonte no meio e pôr do sol. Este roteiro inverte quase tudo isso.
- **Pedido:** é o único roteiro que mostra o caminho inteiro até a vila e o castelo sem espremer nenhum plano. O roteiro 2 conflita com "colorido" e o roteiro 1 dilui o esmeralda.

## Padrões quebrados (§6)

1. **Personagem virado para a esquerda.** Era o padrão quebrado pelo roteiro, e ele está olhando para o castelo.
2. **Luz vindo da direita**, e não do alto à esquerda: sol de amanhecer baixo, à direita e à frente. As sombras do tronco, da copa, do cavaleiro e do elmo vão para a esquerda e para trás.
3. **Árvore e massa principal do lado direito.**
4. **Caminho entrando pela borda direita**, e não pela de baixo. Ele passa atrás do tronco e serpenteia até a vila.
5. **Horizonte alto**, por causa da câmera alta: o chão ocupa cerca de 2/3 da imagem.

Todas as quebras servem a uma única diagonal de leitura: do cavaleiro, pelo rastro de sementes e pelo caminho, até o castelo no alto à esquerda.

## Detalhe narrativo

Categoria **elemento em movimento**. O cavaleiro acaba de soprar um dente-de-leão. A haste continua na manopla, perto da boca, e o pompom tem só 3 sementes. As outras 14 sementes (pixel creme com filamento âmbar) formam uma trilha que sobe pelo prado na direção do castelo, ficam da cor da neblina quando se afastam e somem perto da colina. O elmo com penacho vermelho largado entre as flores diz que ele parou para descansar antes de voltar para casa. As sementes são pontos de 1–2 px de valor claro e não competem com o aço do ponto focal.

## Paleta mestre (62 cores, por rampa, do escuro ao claro)

- céu: `#7d84ad #a497b6 #cfa9ac #ecc69e #f7dfb2`
- longe (colina, castelo, serra, neblina): `#7c7896 #8f8aa8 #aaa2b6 #c6b8bc #ddd0cc`
- vila: `#8c6e7e #b57c70 #d4bea6`
- campos distantes: `#6c8c80 #7f9e8e #94ae9a`
- prado médio: `#2a775a #3a8c66 #52a276`
- grama esmeralda: `#0e3a33 #135243 #18694d #1e8656 #2aa463 #5cc67e`
- caminho: `#8a7064 #ad8a6c #cba478 #e2c290`, mais `#b8a496` para o trecho distante
- tronco/couro: `#2b1f25 #4a352f #6d4c38 #94683f`
- copa: `#163a31 #215040 #2f6a48 #44864e #6ea458`
- aço: `#1a1f2e #323a50 #525d7a #7b88a4 #b0bcd0 #eef0ea`. O primeiro tom também serve de contorno, e o último é o brilho especular, que não é branco puro.
- tabardo: `#5a1c28 #8e2a32 #c0443c`; ouro `#d8aa48`
- pele: `#8a5040 #c4845e #e6b088`; cabelo `#2e1e1e #553628`
- flores: `#e43c3c #f48c34 #f8d44c #9a64d4 #f294b4 #f2ead8 #5a86e0 #b02e48`

O PNG tem 62 cores distintas, todas da paleta mestre (verificado por código).

## Checks

Os resultados estão em `checks.json`. Os de cena vêm de `planos.py`, com frente em y 144–180 e foco no cavaleiro em `196,104,250,162`.

| Check | Resultado | Situação |
| --- | --- | --- |
| Paleta | 62 cores, 0 fora da paleta mestre | ok |
| Alfa | PNG RGB opaco, sem semitransparência | ok |
| Tamanho | 320×180 nativo; `cena_x4.png` 1280×720 nearest | ok |
| planos.py, fundo = colina + castelo (`20,0,110,62`) | contraste 0,63× · saturação 0,37× · detalhe 0,23× | **contraste acima do alvo de 0,5×**, mas abaixo de 1,0× (o limite que manda refazer). Saturação e detalhe ok |
| planos.py, caixa justa do castelo (`26,14,104,62`) | contraste 0,52× · saturação 0,31× · detalhe 0,23× | contraste no limite |
| planos.py, fundo = colina + castelo + vila (`0,0,175,74`) | 0,83× · 0,38× · 0,31× | contraste acima do alvo |
| planos.py, faixa padrão (20–45% da altura) | 1,51× · 0,45× · 0,55× | não vale: a faixa pega a copa escura da árvore em segundo plano, que não é fundo (o README manda passar a caixa certa) |
| Foco × fundo | contraste do cavaleiro 15,3 ≥ fundo 7,4 | ok |
| Sombra projetada | presente sob o cavaleiro, o tronco e a copa (manchada, "luz filtrada"), o elmo; oclusão nas costas contra o tronco | ok |
| Contorno | contorno seletivo só no cavaleiro, no elmo e na copa/tronco (1º e 2º planos); fundo sem contorno | ok |
| Silhueta do cavaleiro | 117 px "fechados" pela silhueta: são o espaço negativo de grama entre a perna dobrada, o braço e o tronco, e não buracos transparentes | ok |
| Cantos em L na silhueta do cavaleiro | 6,5% (20 de 309 px de borda), mesmo depois de raspar os cantos convexos | **acima do alvo de 2%** |
| Maior cor na silhueta do cavaleiro | 22,5% | ok (≤ 40%) |
| Pixels isolados | 1.339 no campo florido (flores e pontas de tufo intencionais); 339 fora dele (folhagem, sementes, seteiras, janelas, pontas de tufo no prado) | as flores do prado médio foram redesenhadas como pares agrupados de 2 px para não virar chuvisco. Algumas pontas de tufo ainda ficam soltas |
| pixely v0.2 (`runs/v02`) | reamostrado 0,013 (parece pixel art); defeito provável "pillow" 0,29, categoria cenário 0,55 | em cena opaca só a classe `reamostrado` vale (§8): ok. Não há versão anterior para leitura relativa |

O painel cor / silhueta preta / cinza está em `painel.png`, e a máscara do cavaleiro em `mascara_cavaleiro.png`.

## O que não consegui

- O contraste do fundo ficou em 0,63×, acima do alvo de 0,5×. A maior parte vem do degradê do céu dentro da caixa (lavanda → âmbar). Juntar os dois tons do castelo só baixou de 0,64× para 0,63×.
- Os cantos em L na silhueta do cavaleiro ficaram em 6,5%, contra o alvo de 2%. Vêm da junção das peças (cápsulas e elipses). Faltou um passe manual de limpeza do contorno.
- O rosto tem 9 px de altura e é legível como perfil soprando, mas é esquemático: olho de 1 px e boca em bico de 1 px.
- Não houve aprovação do usuário entre os roteiros e a arte final (ele não respondeu durante a geração). A escolha foi feita pelos critérios declarados acima.
- Não registrei esta rodada em `docs/arte/skill-feedback.jsonl` (§9), porque a regra é escrever só nesta pasta.

## Arquivos

- `gerar_cena.py`: gerador da cena, dos checks e do painel (determinístico, seed 107).
- `miniaturas.py`: gerador das miniaturas.
- `cena.png` (nativa), `cena_x4.png`, `miniaturas.png`, `miniatura_N_nativa.png`, `painel.png`, `mascara_cavaleiro.png`, `checks.json`, `roteiros_raw.json`.

Rodar com `pixely/.venv/bin/python -I gerar_cena.py`.
