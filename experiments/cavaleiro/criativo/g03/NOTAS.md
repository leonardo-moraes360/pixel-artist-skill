# g03: cavaleiro sob a árvore, com o castelo ao amanhecer

Pedido: cavaleiro de armadura sentado, escorado numa árvore (segundo plano); campo florido colorido com grama esmeralda (primeiro plano); caminho até uma vila no pé de uma colina (último plano); castelo medieval fortificado no topo da colina. Gerado com a skill pixel-artist 0.4.0, lida do arquivo.

## Parâmetros
`modo=realista · detalhe=alto · res=cena 320×180 (cavaleiro sentado ≈ 60 px; cabeça 14 px) · tipo=cena (4 planos: céu / colina+castelo+vila+neblina / campo+caminho+árvore+cavaleiro / grama florida) · paleta=própria, 86 cores em 29 rampas (83 usadas) · luz=sol nascendo baixo à direita · criatividade=alta (variados: enquadramento, ponto de vista, luz, clima de paleta, escala, padrão quebrado, detalhe narrativo)`

Suposições: não há guia de estilo de projeto, então paleta, luz e resolução foram definidas aqui. Mantive o modo realista e o detalhe alto, que são os padrões. Não há referência anexada, então não há ficha de referência.

## Roteiro escolhido
**Roteiro 2** de `roteiro.py --seed 103`: cavaleiro grande no terço direito, ao nível do olhar, amanhecer frio com neblina baixa, paleta análoga fria, caminho entrando pela lateral. Os quatro roteiros e o detalhe de cada um estão em `roteiros.md`; as miniaturas, em `miniaturas.png`.

Por que este: dos quatro, é o que tem a silhueta do cavaleiro mais legível (pose sentada reconhecível em preto) e o ponto focal mais claro (luz rasante recortando o lado direito dele). Também separa melhor em 4 valores e é o que mais se afasta da solução óbvia. O R3 (paleta dessaturada) contrariaria o pedido de flores coloridas e grama esmeralda. O R1 e o R4 deixam o cavaleiro pequeno demais para ler.

## Padrões quebrados (§6)
1. **Luz da direita**, não do alto à esquerda. O sol nasce fora do quadro, à direita, e o clarão aparece no céu da direita. As sombras projetadas se alongam para a esquerda.
2. **Árvore (massa principal) do lado direito**, não emoldurando a esquerda.
3. **Caminho entrando pela lateral esquerda**, não pela borda de baixo.
4. **Cavaleiro virado para a esquerda** (3/4), olhando o castelo, não em perfil para a direita.
5. **Ponto focal fora do centro** e horizonte em 55% da altura (y≈100), fora do meio.

Essas quebras servem à composição: o olhar dele, a sombra longa e o caminho levam todos à colina da esquerda.

## Detalhe narrativo
Marca do tempo: a espada que ele cravou no chão, à esquerda dos pés, virou poleiro. Na guarda há um ninho de gravetos com um ovo à mostra, e um chapim-azul (azul e amarelo) está pousado na borda. Ele está parado ali há uma estação inteira. O detalhe lê no tamanho nativo (ninho de 15×5 px e pássaro de 5×4 px) e não compete com o foco: tem área pequena e fica longe do cavaleiro, na linha do olhar dele para o castelo.

## Paleta (rampas, escuro → claro)
- contorno (1): roxo-escuro, não preto.
- Céu (6) + clarão (2) + nuvem (3).
- Plano distante, 2 tons cada e mais frio e dessaturado: colina, castelo, telhado, vila, telha, serra.
- Meio: campo (4, verde-azulado frio), cerca viva (1), caminho (3).
- Frente: esmeralda (6).
- Árvore: casca (5) e copa (6).
- Cavaleiro: aço (6, com especular pontual), tabardo índigo (4), couro (3), pele (4), cabelo (3).
- Detalhe: ninho (3), chapim (4).
- Flores (2 cada): violeta, azul, amarela, rosa, branca.

São 86 cores definidas e 83 usadas, acima da faixa de 32–64 da skill e abaixo do limite de ~128. A imagem final contém só cores da paleta: o script faz `assert` disso e o `checks.py` confirma.

## Checks (`checks.py` → `checks.json`)
| Check | Resultado |
| --- | --- |
| Cores fora da paleta | 0 (83 cores distintas) |
| Semitransparência | 0 px; PNG RGB opaco (cena) |
| `planos.py --frente 156,180 --fundo 40,24,124,98 --foco 186,94,247,154` | fundo/frente: contraste **0,46** (≤0,5 ✔), saturação **0,58** (≤0,6 ✔), detalhe **0,23** (≤0,5 ✔); contraste do foco 20,95 ≥ fundo 7,82 ✔ |
| `planos.py` com as caixas padrão | contraste 0,91 ✘, saturação 0,63 ✘, detalhe 0,41 ✔. A faixa padrão (y 36–81) pega a copa da árvore de segundo plano, que é escura e texturizada. O próprio `planos.py` recomenda passar a caixa certa; o número fica registrado. |
| Pixels isolados | Céu, fundo, meio e copa: 0, depois de uma passada de limpeza no gerador. Frente: 987, que são as flores de 1 px e as pontas de lâmina de grama (textura intencional). Foco: 76 (olho, brilho do fio, ovo, bico) |
| Silhueta do cavaleiro | cantos em L na borda: 1,4% (≤2% ✔). "Buracos": 56 px, que são espaço negativo de cena (triângulo sob o joelho dobrado e vão entre braço e tronco), não alfa |
| Área chapada | maior cor dentro do cavaleiro: 14,7% (≤40% ✔) |
| Valor entre materiais adjacentes | aço×tabardo 24,1; tabardo×couro 14,3; pele×cabelo 97,5; pele×gorjal 50,2; aço×casca 77,5; ninho×aço 58; chapim×ninho 34,2 (todos ≥12). Aço×esmeralda[3] dá só 5,7 nas bases, mas o cavaleiro fica sobre grama sombreada e contornado; medido no anel de 3 px em volta dele, a diferença é 12,8 ✔ |
| Sombra projetada | 841 px (634 à esquerda do cavaleiro, longa por causa do sol baixo) + oclusão de contato nas costas contra o tronco e no corpo sobre a grama |
| Contorno | Seletivo, só no foco (cavaleiro e espada): do lado da luz, o tom mais escuro do material; do lado da sombra e embaixo, a cor de contorno; contorno interno separando o braço da coxa. Os planos distantes ficam sem contorno |
| Anatomia | cabeça 14 px; ombros ≈ 26 px em 3/4 (≈ 2 cabeças com escorço); tronco até a pelve ≈ 4 cabeças, inclinado contra o tronco; coxa ≈ 2,3 e canela ≈ 2 cabeças. Conferido na geometria do script, sem overlay de marcos |

Prévias: `cena_x4.png` (4×, nearest) e `painel.png` (cor / silhueta preta do cavaleiro e da árvore / cinza, 2×).

## O que não foi feito ou ficou abaixo do ideal
- **pixely** não foi rodado: ele fica fora do plugin (Release `pixely-v0.2`) e as instruções não autorizavam baixá-lo. Por isso não houve segundo verificador independente.
- **Proporção:** não houve overlay de marcos do cânone sobre o sprite. A proporção foi conferida pelas coordenadas do script. O rosto, com 14 px de cabeça, tem só olho, sobrancelha, nariz no contorno, boca e barba.
- **Paleta:** 86 cores, acima da faixa moderna coesa (32–64) da skill.
- **Colina:** forma simples de domo, com a divisória luz/sombra quase vertical no cume. A muralha que desce a encosta e as janelas foram simplificadas porque estão no plano distante.
- **Sem aprovação:** como o usuário não acompanhou a rodada, não houve aprovação de guia, paleta nem miniaturas.
- **Log da §9:** o registro em `docs/arte/skill-feedback.jsonl` não foi feito, porque não era permitido alterar arquivos fora desta pasta.

## Arquivos
`roteiros.md`, `roteiros_seed103.json`, `miniaturas.py`, `miniaturas.png`, `miniatura_1..4.png`, `gerar_cena.py` (gerador, seed 103), `cena.png`, `cena_x4.png`, `painel.png`, `mascaras.npz` (máscaras usadas nos checks), `checks.py`, `checks.json`.

Para reproduzir: `pixely/.venv/bin/python -I gerar_cena.py && pixely/.venv/bin/python -I checks.py`, rodados dentro desta pasta.
