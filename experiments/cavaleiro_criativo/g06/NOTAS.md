# Cavaleiro sob a árvore: g06

## Parâmetros
`modo=realista (7 cabeças; cabeça 9 px, sentado ≈ 50 px) · detalhe=alto · res=cena 320×180 · tipo=cena (4 planos: flores/grama, cavaleiro+árvore, prado+caminho+vila, colina+castelo) · paleta=mestre própria (57 cores) · luz=alto à direita, sol baixo numa brecha de tempestade · criatividade=alta`
Variado pela criatividade: composição (terço direito, espaço negativo), momento e luz (pré-chuva), clima de paleta (análoga quente), direção da luz e da árvore, origem do caminho, detalhe narrativo. Não variou o que foi pedido: armadura, sentado e escorado na árvore, campo florido colorido, grama esmeralda, caminho até a vila no pé da colina, castelo fortificado no topo.
Suposições: não havia guia de estilo nem referência, então a paleta e a luz são próprias da cena. O cavaleiro está de elmo fechado, porque com 9 px a cabeça não comporta rosto legível.

## Roteiros e escolha
Os quatro roteiros (seed 106) estão em `roteiros.md`, e as miniaturas 48×27 (4 valores, ampliadas 5×) estão em `miniaturas.png`, na ordem 1–4.
Escolhi o **roteiro 3, "Antes da chuva"**. Comparação pelos critérios da skill:
- Silhueta: no 3 e no 2, o cavaleiro escuro contra o chão claro lê bem. No 1 ele some na massa escura do primeiro plano. No 4 as flores grandes competem com ele.
- Ponto focal: no 3, o céu escuro em cima e o chão claro embaixo põem o maior contraste justo no cavaleiro sob o tronco. O 2 é forte, mas o cavaleiro grande esmaga a vila e o castelo pedidos.
- Leitura em cinza: o 3 é o único que separa os planos só por valor (céu escuro / colina média / chão claro).
- Distância da solução óbvia: o 3 quebra mais padrões (luz, árvore à direita, caminho, centro) e troca o céu azul de sempre por uma tempestade iminente.

## Padrões quebrados (§6)
1. Ponto focal fora do centro: cavaleiro no terço direito, com espaço negativo de céu escuro à esquerda (o padrão do roteiro).
2. Luz do alto à **direita** em vez do alto à esquerda. É a brecha de sol baixo sob as nuvens, e as sombras projetadas vão para a esquerda.
3. A árvore emoldura a **direita**, não a esquerda, e a copa sai pelo topo e pela borda direita.
4. O caminho **nasce no meio-plano**, aos pés do cavaleiro, e serpenteia até a vila. Não entra pela borda de baixo.
Além disso, o cavaleiro está virado para a esquerda, olhando o castelo. Todas as quebras servem à leitura: o olhar vai do cavaleiro pelo caminho até a vila e o castelo.

## Detalhe narrativo
A espada está fincada no chão ao lado do cavaleiro, longe da mão dele, e uma roseira silvestre sobe em zigue-zague pela lâmina, com folhas verdes e rosas vermelhas na guarda e no meio da lâmina. Ela não sai dali há uma estação: o cavaleiro largou a guerra e passa os dias olhando o castelo que defendeu. No tamanho nativo, o detalhe são pontos vermelhos na lâmina cinza e não compete com o tabardo. Há também 5 pétalas soltas levadas pelo vento em direção ao castelo, mas elas quase não se leem (ver limitações).

## Paleta (57 cores, todas usadas)
| Rampa | Tons | Uso |
| --- | --- | --- |
| céu | 6 | tempestade de ameixa escura até a faixa âmbar da brecha |
| colina / castelo | 2 + 2 | plano mais distante, puxado para o valor do céu, sem contorno e sem textura |
| parede / telhado | 2 + 2 | vila |
| distante / meio | 2 + 3 | prado esmeralda dessaturado |
| caminho | 3 | terra ocre |
| grama | 5 | esmeralda do primeiro plano (12,50,40 → 96,196,114) |
| casca / folha | 4 + 5 | árvore |
| aço | 5 | armadura (especular quente 228,214,188, sem branco puro) |
| pano / couro / ouro | 4 + 3 + 2 | tabardo, cinto e punho, guarda e cruz |
| contorno | 1 | (24,18,26) |
| flor | 6 | vermelho, amarelo, creme, violeta, laranja, rosa |

## Checks (`checar.py`, `planos.py`, pixely)
- Paleta: 57 cores distintas, 0 fora da paleta mestre. O PNG é idêntico ao canvas de índices. RGB opaco, sem semitransparência.
- Área chapada: a maior cor cobre 9,7% da cena e 25,7% da silhueta do cavaleiro (limite ~40%).
- Linhas: 0% de cantos em L na borda do cavaleiro (antes da limpeza de doubles: 5,2%).
- Buracos na silhueta do cavaleiro: 1 componente de 61 px. É o triângulo de grama entre a perna dobrada e a estendida, espaço negativo anatômico (cena opaca, não transparência). Aceito e declarado.
- Pixels isolados: 575 no total. São 464 no primeiro plano (flores de 1–2 px e lâminas de grama, textura intencional), 18 no cavaleiro (especulares, respiros do visor, recorte) e 61 na copa (textura de folhas). Não há nenhum no céu, na colina nem no prado: o chuvisco de quantização foi limpo por código.
- Valor (L em cinza): aço 112 × tabardo 92 × casca 74 (diferenças ≥ 12). O painel cor/cinza está em `painel.png`. Em cinza, o cavaleiro claro se separa do tronco escuro, e os planos se separam por valor.
- Sombra projetada: a grama na sombra tem L 52 contra 104 fora, na faixa y 146–158. Há sombra do cavaleiro e da árvore para a esquerda, oclusão de contato nas costas contra o tronco e no corpo sobre a grama.
- `planos.py cena.png --fundo 0,12,95,80 --foco 196,98,240,152` (colina + castelo como plano mais distante): razões fundo/frente de contraste **0,44** (≤ 0,5), saturação **0,28** (≤ 0,6) e detalhe **0,17** (≤ 0,5). O contraste do foco (17,7) é ≥ o do fundo (7,7). **Passa.**
  - Com a faixa padrão (20–45% da altura), o contraste dá 0,86 e falha. Essa faixa pega a copa da árvore (segundo plano) e a borda do céu de tempestade, que é exatamente o caso que o README do script manda evitar passando a caixa. A vila (plano intermediário, caixa 92,74,162,100) dá contraste 0,74, saturação 0,45 e detalhe 0,39, um degrau entre a frente e o fundo.
- pixely v0.2 (`pixely/runs/v02`): `reamostrado` **0,009** (≈ 0, "parece pixel art"), a única classe válida em cena opaca. As outras classes (pillow 0,29 como "provável") saem da distribuição numa cena e não foram usadas como juiz, como a skill manda. Não há versão anterior para leitura relativa.

## Limitações / não feito
- As pétalas no vento (5 pares de pixels sobre o prado) praticamente não se leem no tamanho nativo. O detalhe narrativo que conta é a roseira na espada.
- Em escala de cinza, o caminho tem pouco contraste com o prado do meio e lê mais pela cor do que pelo valor.
- A copa é feita de bolhas sombreadas; de perto ela ainda lembra "brócolis", e um ajuste à mão daria folhagem mais orgânica.
- Não houve aprovação do usuário entre as miniaturas e a arte final (ele estava ausente). A escolha seguiu os critérios declarados acima.
- Não há arquivo `.aseprite`/camadas nem registro no `skill-feedback.jsonl` (fora do escopo desta pasta).

## Arquivos
`gerar_cena.py` (gera miniaturas, cena, ×4 e painel; rode com `pixely/.venv/bin/python -I gerar_cena.py`), `checar.py`, `roteiros.md`, `miniaturas.png`, `cena.png` (320×180), `cena_x4.png` (1280×720, nearest), `painel.png`.
