# Proposta (aprovada e aplicada): geometria antes de tom, escurecer por luminância e cota de tons em peça que mudou de forma

**Status:** aprovada e aplicada em 2026-11-29 (plugin 0.7.0): 46 no §8 item 3, 47 e 48 na §6 (regras de sombra e tons).
**Origem:** rodada 14 da replicação da raposa (skill 0.6.0, `experiments/replicacao/raposa/`, linha 14 de `skill-feedback.jsonl`).
O erro médio por região caiu de 12,6 para 10,6, e o discriminador e o pixely concordaram que não houve regressão.
O subagente que fez a rodada apontou duas lacunas na skill. A terceira lacuna vem da mudança que a rodada rejeitou.

## Evidência

**O maior ganho veio de geometria, não de tom.** Passos do tronco (erro da região após redução 4×):

| passo | tronco |
|---|---|
| v13 | 17,6 |
| alça, gola e entalhe do ombro (posição e forma) | 16,8 |
| braços 4 px mais altos, pulso, luvas, fivela, cartuchos (posição e forma) | 13,8 |
| cinto, alça sob a gola, sombra da gola | 13,4 |
| correções de tom (`shift_lum`, `drop_tones`) | 13,1 |

- Os dois passos de posição e forma valeram 3,8 pontos. Os de tom valeram 0,7.
- O braço reposicionado melhorou também as vizinhas: cauda 11,4 → 10,2, pernas 12,1 → 11,4.
- Na cabeça, ajustar a orelha externa contra a silhueta da referência subiu o IoU da orelha de 0,755 para 0,965 e baixou o
  erro da cabeça de 15,0 para 12,0.
- Nas rodadas 11 a 13, o trabalho foi quase todo de sombreamento. A §8.3 manda atacar a pior região, mas não diz que um
  deslocamento de 3–4 px numa peça grande domina o erro da região e que isso deve ser medido antes de mexer em tom.

**Luva verde-azulada desde a v11 sem erro aparente.** O gerador escurecia a luva e o cinto deslocando a distribuição de tons
"n posições" numa lista de tons extraída por frequência, não ordenada por luminância. Na lista do couro, o 6º tom é um
verde-azulado (26,58,61). As luvas receberam 34 px (v13) e 47 px desse tom. Nenhum check acusou: o tom está na paleta da
referência, então "fora da paleta" passa. A regra da §6 sobre "próximo tom distinto" cobre só textura.

**Peito creme rejeitado.** Aumentar a área creme do peito para o formato em V da referência piorou o tronco de 13,7 para
15,2. A cota de tons copiada da referência para a peça foi medida na área antiga. Na área nova, a cota pinta de escuro a
borda acrescentada. Uma busca em grade de mistura e viés não recuperou.

## 46. Geometria antes de tom (§8, item 3)
Acrescentar ao item 3, antes de atacar a pior região:
- Primeiro meça posição e forma das peças no mapa de material (o mesmo extrator na referência e na versão):
  - IoU por peça;
  - deslocamento do centro de cada peça;
  - para peças cujo material se confunde com o vizinho (orelha × cabeça, ambas pelo), ajuste da silhueta externa contra
    qualquer pixel opaco da referência.
- Peça deslocada mais de 2 px ou com IoU de peça abaixo de ~0,85: corrija a geometria antes de qualquer ajuste de tom. Em
  peça grande, erro de posição domina o erro da região e esconde o efeito do sombreamento.
- Depois de mover uma peça, meça todas as regiões, não só a atacada: as vizinhas mudam junto (para melhor ou para pior).

## 47. Escurecer e clarear em ordem de luminância (§6, junto da regra de textura)
Ampliar a regra do "próximo tom distinto":
- Todo deslocamento de tom feito por código (textura, escurecer uma peça, deslocar a distribuição de tons) anda na rampa
  **ordenada por luminância** do material, nunca por índice numa lista extraída por frequência.
- Escurecer ou clarear uma peça não pode trazer tom de outro matiz. Check: depois do deslocamento, todo tom da peça está a
  menos de ~25° de matiz da base do material, salvo hue-shift declarado na ficha.
- Isso vale também quando o tom está na paleta da referência: estar na paleta não quer dizer estar na rampa daquele material.

## 48. Cota de tons em peça que mudou de forma (§6, junto da regra de distribuição de tons)
Ao copiar a distribuição de tons da referência para uma peça, a cota vale para a área que a peça ocupa **na referência**.
Se a forma da peça mudou (área maior, outro contorno), recalcule a cota de tons na área nova, medida na referência
no mesmo recorte. Também vale: os pixels acrescentados herdam o campo de sombra da peça, não o tom da borda antiga.
Teste antes de rejeitar uma mudança de forma: se a mudança só piora por causa do tom na borda nova, o problema é a cota,
não a forma.

## Próximo teste
Rodada 15 da raposa seguindo 46–48:
- refazer o peito creme em V com a cota recalculada (48);
- medir IoU e deslocamento por peça antes de mexer em tom (46), começando pelos olhos, que seguem menores que a
  referência, e pela aba da bolsa;
- conferir o matiz de luva e cinto com o check de 47;
- critério de aceite como na rodada 14: erro médio por região menor que 10,6, P(real) ≥ 0,410 e pixely sem regressão.
