# Proposta (aprovada e aplicada): criatividade e originalidade

**Status:** aprovada e aplicada ao `SKILL.md` (plugin 0.4.0) em 2026-11-29; `roteiro.py` movido para `tools/`. O item 36 (diversidade no benchmark) é do benchmark, não da skill.
**Origem:** lote do cavaleiro (`experiments/cavaleiro/`): 10 gerações independentes do mesmo pedido convergiram para quase a
mesma imagem — árvore à esquerda, castelo no alto à direita, caminho saindo da borda de baixo, cavaleiro de perfil olhando
para a direita, luz do alto à esquerda. A causa é a própria skill: "o que faltar vem dos padrões (*) e declare a suposição".
Isso é o certo para consistência de assets de jogo e mata a originalidade de uma ilustração.
**Ferramenta de apoio:** `plugins/pixel-artist/skills/pixel-artist/tools/roteiro.py`.

## 31. Parâmetro `criatividade` (§1)
Novo parâmetro do pedido: `criatividade = baixa | média | alta`.
- `baixa` (padrão para sprites, tiles, props, UI e qualquer asset de jogo): os padrões da skill e o guia de estilo decidem o
  que o pedido não disse.
- `alta` (padrão para `tipo=cena` e ilustração): o que o pedido deixou em aberto é **explorado**, não preenchido pelo padrão.
- `média`: explora só composição e detalhe narrativo; luz e paleta seguem o padrão.
- Nunca varia: o que o usuário pediu explicitamente, o guia de estilo do projeto (paleta mestre, tile, resolução, luz do jogo)
  e a consistência com assets existentes. A linha de parâmetros declara `criatividade=…` e o que foi variado.

## 32. Divergência antes de convergir: miniaturas (§2 e §8)
Com `criatividade` `média` ou `alta`, antes da arte final:
1. Monte de 3 a 5 **roteiros de cena** diferentes (item 33).
2. Desenhe uma **miniatura** de cada: só silhueta e 3–4 valores, pequena (ex.: 48×27 para uma cena 16:9).
3. Escolha por critérios explícitos e declarados: silhueta legível, ponto focal claro, leitura em cinza e **distância da
   solução óbvia**. Com o usuário presente, mostre as miniaturas lado a lado e deixe-o escolher (ou combinar).
4. Só então siga a §6 na miniatura escolhida.

## 33. Roteiro de cena e detalhe narrativo (§2, nova etapa)
Antes de desenhar uma cena, escreva um **roteiro curto** que monta e descreve a cena a partir do pedido, e **varie o roteiro**
(não só a imagem) para buscar opções diferentes. Cada roteiro fixa:
- enquadramento (diagonal, primeiro plano emoldurando, horizonte alto/baixo, terço da imagem, camadas);
- ponto de vista (nível do olhar, câmera baixa, câmera alta, 3/4 por trás, perfil, de frente);
- momento e luz (amanhecer com neblina, sol duro, contraluz no entardecer, nublado, luz entre as folhas, antes da chuva);
- clima de paleta (análoga quente/fria, complementar, dessaturada com um acento);
- escala do personagem (grande, médio, pequeno na paisagem);
- um padrão a quebrar (item 34);
- **um detalhe que conte uma história.**

**Detalhe narrativo:** um elemento concreto, específico do pedido, que conte o que aconteceu antes ou depois do instante
desenhado. Ele precisa ler no tamanho nativo e não pode competir com o ponto focal. Categorias para variar:

| categoria | exemplo no cavaleiro |
|---|---|
| marca do tempo (algo parado há tanto tempo que a natureza ou os bichos se apropriaram) | o elmo virando ninho de pássaro |
| natureza tomando conta (planta crescendo em algo feito pelo homem) | flores enroscadas na espada fincada |
| companheiro inesperado (animal ou criatura pequena interagindo) | um corvo no ombro |
| rastro de ação recente | escudo amassado, flecha cravada no tronco |
| objeto pessoal (revela quem é o personagem) | uma carta aberta no colo, um medalhão |
| contraste de escala (minúsculo e vivo junto ao grande e pesado) | uma joaninha na manopla de aço |
| elemento em movimento (vento, água, luz contando o instante) | pétalas levadas pelo vento em direção ao castelo |

Cada roteiro vira o **prompt da arte** daquela variante (o pedido original + o roteiro). Com o mesmo pedido, roteiros
diferentes levam a imagens diferentes; sem roteiro, o modelo cai sempre na mesma solução.

**Ferramenta:** `roteiro.py` sorteia N roteiros afastados entre si (cada par difere em pelo menos 3 eixos livres; o teste
com o pedido do cavaleiro deu no mínimo 5), sem repetir categoria de detalhe, e monta o prompt de cada variante. Eixos que o
pedido ou o guia já fixaram são travados com `--fixar eixo=valor`. A ferramenta não inventa o conteúdo do detalhe: sorteia
a categoria e pede ao artista um detalhe concreto. Proposta: mover para `tools/roteiro.py` se aprovado.

```bash
python3 -I roteiro.py "<pedido>" --n 4 --seed 3 --fixar paleta="grama esmeralda e flores na frente; fundo frio"
```

## 34. Padrões a questionar (§6)
Lista dos padrões que a skill e os modelos repetem: luz do alto à esquerda, perfil virado para a direita, objeto
centralizado, horizonte no meio, árvore ou massa emoldurando a lateral esquerda, caminho entrando pela borda de baixo.
Com `criatividade=alta`, pelo menos **dois** são quebrados de forma consciente (e declarados), desde que o guia de estilo não os
fixe. A quebra serve à composição; não é aleatória.

## 35. Originalidade não é cópia (§4)
A ficha de referência já separa o generalizável do específico. Falta verificar: o resultado não pode ser quase-cópia da
referência nem de uma obra conhecida — confira por distância de dHash e de silhueta em baixa resolução contra as referências
usadas. Criar algo original é recombinar princípios (paleta, luz, técnica), não reproduzir composição e personagem.

## 36. Medir diversidade sem premiar ruído (benchmark)
No benchmark `pixelart` (`experiments/agentes/skillopt/`), a mesma tarefa roda 3 vezes. Acrescentar uma nota de **diversidade entre
repetições** só para cenas e só entre as imagens que passam no corte de qualidade: distância de composição (silhueta e valores
em 16×9), de paleta (cores dominantes em Lab) e de layout (posição do ponto focal). Assim o otimizador não aprende que variar
ao acaso dá ponto. O voto do dono continua sendo o juiz do gosto; o benchmark só mede se a variedade existe.

## Teste sugerido depois de aprovar
Repetir o lote do cavaleiro com `criatividade=alta`: 4 roteiros do `roteiro.py`, miniaturas, 1 arte final por roteiro;
comparar a diversidade com o lote anterior (mesma métrica do item 36) e levar para o voto do dono.
