# Proposta (aprovada e aplicada): construção assentada no terreno, caixa do fundo e lado da massa principal

**Status:** aprovada e aplicada em 2026-11-29 (plugin 0.6.0): 42 na §6 Cena, 43 no §8, 44 em `tools/roteiro.py` e na §6
Padrões a questionar, 45 em `tools/planos.py` (com a mudança descrita no item).
**Origem:** lote do cavaleiro com a skill 0.5.0 (`experiments/cavaleiro/v05/`). O dono aprovou g01, g03, g05, g06,
disse que "melhorou bastante" e apontou que, na maioria, o castelo não se integra ao morro onde está.

## Evidência

**Castelo e morro.** Recorte da metade de cima das 10 cenas: em quase todas o castelo é uma silhueta à parte, colada no topo.
- A base do castelo é uma linha reta pousada sobre a curva do morro. Não há rocha aflorando, aterro nem muralha descendo
  a encosta.
- O castelo não projeta sombra no morro. A regra de oclusão de contato da §6 cita "base de casas e torres", mas os
  subagentes não aplicaram isso ao castelo.
- O caminho sobe o morro, mas termina antes do portão ou passa ao lado dele.
- Nada sobrepõe a base: árvores, casas e muralhas externas ficam todas abaixo ou ao lado.
- Na g03 o castelo não tem morro. Ele aparece recortado contra o céu, atrás da copa.
- Causa na skill: a §6 Cena trata planos, transição e volume, mas não diz como uma construção encontra o terreno. O gerador
  desenha morro e castelo como duas formas separadas e empilha uma sobre a outra.

**Árvore sempre à direita.** 9 das 10 cenas puseram a árvore à direita (só a g06 a pôs à esquerda), como no lote anterior.
Causa encontrada em `tools/roteiro.py`: a lista `padrao_quebrado` sorteia, entre outros, "árvore ou massa principal do lado
direito" e "personagem virado para a esquerda". Isso era quebra de padrão no primeiro lote, mas virou o novo padrão. Mesmo
quando o roteiro sorteia outro eixo, os subagentes repetem esses dois itens como "padrões quebrados" extras (g02, g04, g07).
A regra 40 (espelhar não conta) não segura isso, porque a ferramenta oferece o espelho como opção.

**Caixa do fundo de `planos.py`.** Sem `--fundo`, a caixa padrão é a faixa de 20–45% da altura. Com horizonte alto ou baixo,
essa faixa pega céu (detalhe perto de zero) e reprova cenas boas. Todos os subagentes passaram a caixa à mão.

## 42. Construção assentada no terreno (§6 Cena)
Castelo, torre, casa, ponte ou muro é desenhado **junto** com o terreno onde está, não colado por cima:
- **Base que segue o terreno:** a base acompanha a curva do chão. No morro, isso pode ser rocha aflorando sob as muralhas,
  aterro ou talude, ou muralha externa descendo a encosta em degraus. Uma linha reta pousada sobre uma curva só funciona
  em chão plano.
- **Sombra e contato:** a construção projeta sombra no terreno na direção oposta à luz. Onde a parede encontra o chão, um
  pixel de tom escuro (oclusão de contato), também nos planos distantes, em tom da névoa.
- **Acesso:** o caminho chega à entrada (portão, porta, ponte). Uma estrada que sobe o morro termina no portão.
- **Sobreposição:** pelo menos um elemento do terreno cobre parte da base: árvores ou arbustos à frente da muralha, casas
  da vila subindo a encosta, a borda do morro passando à frente do pé da torre.
- **Mesma luz e névoa:** construção e terreno usam o mesmo lado de luz e a mesma mistura com a cor do céu do plano onde
  estão. O castelo não fica mais nítido nem mais contrastado que o morro dele.
- **Ordem de desenho:** desenhe o terreno com o lugar da construção já reservado (platô, rocha, rampa), depois a construção,
  e por último a sobreposição e a sombra. Não desenhe a construção como silhueta separada.

## 43. Check de assentamento (§8, cena)
Na conferência da cena, para cada construção: a base não tem linha reta sobre terreno curvo; há sombra ou contato escuro
sob ela; o caminho chega à entrada; pelo menos um elemento do terreno sobrepõe a base. A conferência é visual, no zoom
nativo ×4 (`tools/zoom.py`). O motivo é que ainda não há métrica confiável para isso.

## 44. Lado da massa principal sorteado pelo roteiro (`tools/roteiro.py`, §6 Padrões a questionar)
- Tirar de `padrao_quebrado` os itens "árvore ou massa principal do lado direito" e "personagem virado para a esquerda".
- Criar o eixo `massa`: **esquerda, centro, direita, ausente** (ex.: a massa vira a construção ou o céu). Criar também o
  eixo `olhar`: **para dentro da cena, para fora, para o observador**. Ambos são sorteados como os demais e entram no
  `MIN_DIF`.
- Texto da §6: o que vale é o lado sorteado; repetir o lado do lote anterior por conta própria não é quebrar padrão.

## 45. Caixa padrão do fundo em `planos.py`
Sem `--fundo`, achar a linha de cima do terreno pelo perfil: a primeira linha, de cima para baixo, em que o detalhe
passa de 0,05 e assim fica por 3 linhas. A caixa padrão vira as próximas 25% da altura a partir dela. A saída mostra a
caixa usada. O limiar de 0,05 é inicial e ainda precisa de calibração nas 30 cenas dos três lotes.

**Como foi aplicado (diferente do texto acima):** o limiar de detalhe não funciona: céu com dithering e copa de árvore
passam de 0,05 já na linha 0 em 29 das 30 cenas. A linha do terreno passou a ser a primeira em que as cores exclusivas do
céu (cores do topo que não aparecem na metade de baixo) cobrem menos da metade. Ela cai no morro ou no castelo nas 30 cenas.
Mesmo assim, nenhuma das 30 cenas passa com a caixa automática (antes também eram 0 de 30). Na largura toda, copa e tronco
de árvore entram na faixa e o contraste do fundo fica entre 0,6× e 1,5× o da frente. Por isso a caixa manual com só o plano
distante continua sendo a recomendada; a saída agora mostra a caixa usada (`caixa_fundo`, `caixa_fundo_automatica`).

## Próximo teste
Mesmo pedido, novo lote. Comparar com o lote 0.5.0:
- quantas cenas passam no check de assentamento (43);
- distribuição do lado da árvore (esperado: não mais de 4 de 10 no mesmo lado);
- se `planos.py` passa sem caixa manual;
- perfil de profundidade e diversidade, para confirmar que nada regrediu;
- voto do dono.
