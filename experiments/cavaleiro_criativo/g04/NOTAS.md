# g04: cavaleiro escorado na árvore (criatividade alta)

## Parâmetros
`modo=realista · detalhe=alto · res=cena 320×180 (cavaleiro sentado ≈ 40 px, cabeça 10–11 px) · tipo=cena (4 planos: flores perto da lente / campo + árvore + cavaleiro / vila + caminho / colina + castelo) · paleta=mestre própria, 71 cores (70 usadas) · luz=sol baixo à esquerda, sob nuvens de tempestade · criatividade=alta`

Variado (pela criatividade): enquadramento diagonal, câmera rente ao chão, momento antes da chuva, paleta análoga fria, árvore à direita, perfil para a esquerda.
Não variado (pedido explícito): cavaleiro de armadura sentado e escorado na árvore, campo florido colorido com grama esmeralda à frente, caminho até a vila no pé da colina, castelo fortificado no topo.
Suposições: não há guia de estilo nem assets de projeto. Paleta, escala e luz foram definidas aqui.

## Roteiro escolhido
V1, "Antes da chuva" (ver `roteiros.md` e `miniaturas.png`). Critérios: é a melhor leitura em cinza (céu escuro contra chão claro), tem a silhueta sentada legível, um ponto focal claro (cavaleiro iluminado contra o tronco escuro), fica mais longe da composição óbvia, e o detalhe narrativo lê em 1 px sobre o céu escuro.

## Detalhe narrativo
A manopla do cavaleiro segura uma margarida (miolo amarelo e 2–3 pétalas brancas restantes, em ~228,144). As pétalas que faltam (28 px brancos e rosados) formam uma fila levada pelo vento até o castelo, cada vez mais espaçadas. O vento também inclina toda a grama do primeiro plano para a esquerda, na mesma direção.

## Padrões quebrados (§6)
1. Árvore e massa principal à direita, não emoldurando a esquerda.
2. Perfil virado para a esquerda: o cavaleiro olha o castelo.
3. Horizonte baixo, a ~63% da altura, não no meio.
4. O caminho não entra pela borda de baixo: nasce aos pés do cavaleiro e sobe em diagonal até a vila.
A luz continua vindo da esquerda, mas baixa e por trás da colina, não do alto. Por isso não conto a luz como padrão quebrado.

## Paleta (71 cores na mestre, 70 usadas)
- Céu de tempestade: 7 tons, de ardósia escura a uma fresta clara junto ao horizonte.
- Colina: 2 tons. Castelo: 2 tons. Vila: paredes 2 e telhados 2.
- Campo distante: 3 tons azulados. Caminho: 3 tons.
- Esmeralda: 6 tons (de (8,44,42) a (124,212,124)).
- Árvore: casca 4 tons e copa 4 tons.
- Cavaleiro: aço 6 tons com especular (250,248,236), tabardo violeta 4, pele 3, cabelo/barba 3, couro 3.
- Flores: vermelho 3, amarelo 3, branco 2, rosa 2, violeta 2, azul 2, laranja 2.
- Contorno: (20,22,36).
Tudo foi quantizado às rampas por peça. Não há multiplicação de RGB.

## Checks
Os números brutos estão em `checks.json`, `checks_saida.txt` e `planos_saida.txt`.
- **Paleta**: 0 cores fora da paleta mestre. 70 cores distintas.
- **Alfa**: PNG RGB opaco, sem semitransparência.
- **`planos.py`**: frente = faixa 160–180 (flores); foco = cavaleiro 177,120,264,161.
  - Fundo = colina + castelo (`40,28,112,104`, o plano mais distante): contraste 0,49 ✔, saturação 0,40 ✔, detalhe 0,20 ✔. Foco 17,9 contra 7,3 do fundo ✔.
  - Vila (`110,96,200,120`, plano intermediário-distante): contraste 0,61 ✘, saturação 0,39 ✔, detalhe 0,45 ✔.
  - Faixa padrão (20–45% da altura): contraste 0,61 ✘. Ela pega céu de tempestade, copa e pétalas, não só o fundo.
  - Para passar, o castelo foi escurecido e o céu atrás dele aproximado do valor da colina. O castelo continua legível como silhueta.
- **Silhueta do cavaleiro** (com elmo e espada): 14 px fechados. É o vão de grama sob o joelho erguido, um espaço negativo intencional numa cena opaca. Os buracos de 1 px foram preenchidos.
- **Valor**: diferenças de luminância de base entre materiais adjacentes, todas ≥ 12: aço–tabardo 16,3; aço–couro 48,4; aço–grama 15,5; aço–casca 18,4; tabardo–couro 32,0; pele–aço 35,7; pele–cabelo 69,0. O aço e o cinto foram ajustados para chegar aqui (antes, aço–grama era 1,7 e tabardo–couro 6,2).
- **Área chapada**: a maior cor cobre 18,8% da silhueta do cavaleiro (limite ~40%).
- **Pixels isolados** (sem vizinho de mesma cor):
  - Intencionais: frente 658 (pontas de grama e flores), meio 182 (flores de 1 px), céu 27 (são as pétalas do detalhe), copa 51 e casca 27 (textura).
  - Para inspecionar: castelo e vila 15 (ameias, janelas de 1 px).
  - Sem referência, não há como comparar com a faixa de 50–120% da §6.
- **Cantos em L**: medi blocos 2×2 com 3 px na silhueta, 0,26 por px de borda. Essa métrica conta também todo degrau diagonal legítimo, então não é comparável ao limite de 2% da skill. Não fiz uma medida de "doubles" verdadeiros.
- **Sombra projetada e oclusão de contato**:
  - Contato: grama escurecida sob o cavaleiro, o elmo, a espada e as raízes.
  - Sombras projetadas para a direita (luz da esquerda): 216 px calculados para cavaleiro, elmo e espada. A maior parte cai atrás do próprio corpo e no tronco, e a quantidade visível não foi medida.
- **Painéis**: `painel_cavaleiro_x6.png` (cor / silhueta preta / cinza) e `cena_cinza_x2.png`.
- **pixely**: não rodado. O pacote da Release não está nesta pasta, e não baixei nada.

## Arquivos
- Arte: `cena.png` (320×180 nativa), `cena_x4.png`, `miniaturas.png`.
- Texto: `roteiros.md`, `NOTAS.md`.
- Gerador: `gerar_cena.py`. Rodar com `pixely/.venv/bin/python -I gerar_cena.py`, seed fixa 104.
- Saídas cruas: `roteiro_saida.txt`, `checks.json`, `checks_saida.txt`, `planos_saida.txt`.
- Painéis auxiliares: `painel_cavaleiro_x6.png`, `cena_cinza_x2.png`.

## Limitações
- O cavaleiro é montado com cápsulas e elipses sombreadas por peça, e só a cabeça foi desenhada à mão. As junções braço/joelho ficam um pouco "massudas" a 100%.
- Sem camada `bones` nem `.aseprite`, porque é uma ilustração de cena e não um sprite animado.
- A fila de pétalas termina à direita do castelo, sem chegar a tocá-lo, para não somar detalhe ao plano mais distante.
- Não registrei a rodada em `docs/arte/skill-feedback.jsonl` (§9): fica fora da pasta permitida.
