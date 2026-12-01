# Proposta (aprovada e aplicada): anatomia de quadrúpedes e animais realistas

**Status:** aprovada pelo dono e aplicada em 2026-11-30 (plugin 0.13.0).
**Origem:** `experiments/lotes/vivos/`: 12 briefs de seres vivos desenhados por subagentes Claude com a skill 0.12.0 e votados
às cegas pelo dono em 4 níveis.

## Evidência

| item | realismo | voto do dono | ponto fraco relatado pelo subagente (NOTAS.md) |
|---|---|---|---|
| raposa-vermelha sentada | realista | razoável | quadril e barriga viram uma massa só na sombra; a coxa só aparece pela borda |
| lobo uivando | realista | razoável | "lê como canguru": tronco numa diagonal única, cabeça pequena, sem massa de peito; patas como "pernas de mesa", sem pulso nem cotovelo |
| cavalo de tração | realista | razoável | "tubo sobre colunas": corpo comprido, pernas curtas e retas, jarrete quase invisível |
| urso-pardo em pé | hiper-realista | razoável | "pessoa fantasiada de urso": quadril largo e humano, patas como mãos na cintura, sem a corcova dos ombros; a textura domina o valor |

No mesmo lote, os seres vivos **estilizados e chibi** foram bem: sapo guerreiro, gato mago e menina com cesta ficaram
excelentes, e a coruja ficou boa. Retratos e antropomórficos realistas ficaram bons. O problema é específico: **corpo
de quadrúpede (ou animal bípede) em realismo alto**. A §3 só tem o cânone humano de 7,5 cabeças, e nada da skill trata
de massas, proporções ou articulações de animal.

## Regras propostas (nova subseção na §3: "Quadrúpedes e animais")

**85. Construção por três massas.** Todo quadrúpede começa por três sólidos (§6 "Construção por sólidos"): **caixa
torácica** (ovoide fundo, maior massa do corpo), **pelve/garupa** (menor e mais alta no ungulado, mais baixa no
felino), ligadas pelo **lombo**, com o **pescoço** como cilindro que sai do alto e da frente do peito. O peito fica **à
frente** das patas dianteiras. Proibido construir o corpo como um cilindro de raio constante ("tubo sobre colunas").

**86. Proporções por família, em comprimentos de cabeça (cabeça = focinho à nuca).** Use a família mais próxima e declare-a
na ficha:

| família | corpo (peito à garupa) | altura na cernelha | profundidade do peito | traços que identificam |
|---|---|---|---|---|
| equino (cavalo de tração) | ~2,5 cabeças | ≈ comprimento do corpo | ≈ metade da altura na cernelha (perna = peito) | pescoço grosso e arqueado, garupa redonda, jarrete alto |
| canídeo (lobo, raposa) | ~3 cabeças | ≈ comprimento do corpo (lobo); menor na raposa | até o cotovelo | peito fundo e estreito, cintura recolhida, cauda espessa |
| felino | ~3,5 cabeças | menor que o comprimento | raso | cabeça pequena, corpo longo, ombros que sobem e descem ao andar |
| ursídeo | ~2,5 cabeças | baixa | fundo | **corcova** acima dos ombros, cabeça larga, membros curtos e grossos, plantígrado |
| cervídeo | ~2,5 cabeças | maior que o comprimento | raso | pernas finas e longas, pescoço longo, garupa mais alta que a cernelha |

**87. Membros em zigue-zague, nunca "pernas de mesa".** Cada membro tem pelo menos **duas dobras alternadas**:
- dianteiro: ombro → **cotovelo** junto ao peito, apontando para trás → **pulso** (carpo), apontando para a frente → mão;
- traseiro: quadril → **joelho** junto à barriga, apontando para a frente → **jarrete** (calcanhar alto), apontando para
  trás → pata.

O membro afina do corpo para a pata. O apoio segue a família: digitígrado (canídeo, felino), ungulado (equino, cervídeo)
ou plantígrado (urso). Em pixel, a dobra aparece como mudança de direção do contorno e como plano de luz próprio da
coxa ou do antebraço (§6 "Valor pela forma"), não só pela borda.

**88. Linha do dorso e espaço negativo.** O dorso tem a curva cernelha → lombo → garupa e não é uma reta. O vão entre
barriga, pernas e chão fica **aberto** (≥ 2 px, salvo animal deitado), com a sombra projetada no chão separada da
barriga. Check: a silhueta toda preta identifica a espécie (§6, passada 1).

**89. Animal bípede ou em pé (urso em pé, antropomórfico realista).** Mantenha a anatomia do animal: quadril estreito e
baixo, pernas curtas com joelho para a frente, pés largos plantígrados, braços pendendo **à frente** do peito com as
garras para baixo. Proibido "mãos na cintura" e quadril humano. Os traços de família da regra 86 (corcova, cabeça larga)
vêm antes da pose.

**90. Pelo: valor antes de textura.** Primeiro as massas de luz e sombra de cada sólido (peito, garupa, coxa, pescoço),
depois as mechas de pelo, que seguem a direção de crescimento e a forma. A textura não altera o valor médio da massa
(desvio de L* da textura ≤ metade do contraste entre as massas de luz e de sombra). Com o urso, a textura dominou a
forma.

**91. Check medido (ferramenta nova opcional, `tools/anatomia.py`).** Com a máscara de peças (peito, garupa, cabeça e
membros), meça a razão comprimento do corpo / altura na cernelha, a profundidade do peito / altura total, as dobras por
membro (mudanças de direção do eixo ≥ 25°, mínimo 2) e o vão sob a barriga. Compare com a linha da família na tabela da
regra 86 (tolerância ±20%).

## Evidência adicional (lote misto, 2026-11-30)

No `experiments/lotes/misto/`, o brief de três animais realistas (cervo, javali, gato) tinha **uma frase** pedindo para estudar
a anatomia real do quadrúpede: proporção, articulações, massa do peito e da garupa. Os três ficaram em "bom" no voto cego,
contra 0/4 no lote de seres vivos sem essa frase. Só a instrução já ajuda. As regras 85–91 a tornam concreta e medível.

## Como medir se funcionou

No lote misto em votação (`experiments/lotes/misto/`), três animais realistas (cervo, javali, gato) servem de linha de base
com a skill 0.12. A dica de anatomia no brief deles foi só uma frase, o que torna a base um pouco otimista. Depois da
aprovação, um lote com os mesmos 3 temas e os 4 do lote de seres vivos (raposa, lobo, cavalo, urso), refeitos com as
regras 85–91, vai para o voto cego. A regra fica se os animais realistas subirem de "razoável" para bom na maioria.
