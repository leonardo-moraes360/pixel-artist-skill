# Roteiros de cena (criatividade alta)

Pedido: cavaleiro de armadura sentado, escorado numa árvore (2º plano); campo florido colorido com grama esmeralda (1º plano);
caminho até uma vila no pé de uma colina (último plano); castelo medieval fortificado no topo da colina.

Gerados com `tools/roteiro.py "<pedido>" --n 4 --seed 206`, sem `--fixar` (não há guia de estilo no repositório e o pedido
não define luz, ponto de vista ou paleta; a grama esmeralda e o campo colorido valem acima de qualquer roteiro).
Menor diferença entre pares: 6 eixos livres (mínimo 3). Miniaturas 48×27 em `miniaturas.png` (V1–V4, silhueta + 4 valores).

## V1
- Enquadramento: diagonal forte da frente para o fundo · Ponto de vista: nível do olhar
- Luz: entardecer quente em contraluz · Paleta: tons pastel de manhã · Escala: personagem grande
- Padrão a quebrar: personagem virado para a esquerda
- Detalhe (elemento em movimento): pétalas arrancadas do campo voando em direção ao castelo.

## V2 (escolhido)
- Enquadramento: horizonte alto e chão dominante · Ponto de vista: personagem de frente, olhando para fora da cena
- Luz: pouco antes da chuva, céu escuro e chão iluminado · Paleta: complementar laranja × azul · Escala: personagem médio
- Padrão a quebrar: horizonte fora do meio
- Detalhe (rastro de ação recente): uma flecha de penas vermelhas cravada no tronco, a um palmo da cabeça descoberta dele;
  o elmo largado na grama e a espada fincada ao lado dizem que ele acabou de escapar e só agora se sentou.

## V3
- Enquadramento: primeiro plano emoldurando a cena (flores na borda) · Ponto de vista: câmera baixa, rente ao chão
- Luz: filtrada entre as folhas, em manchas · Paleta: dessaturada com um único acento no ponto focal · Escala: pequeno
- Padrão a quebrar: árvore do lado direito
- Detalhe (contraste de escala): uma joaninha pousada na manopla de aço.

## V4
- Enquadramento: personagem descentrado no terço · Ponto de vista: 3/4 por trás do personagem
- Luz: meio-dia de sol duro · Paleta: análoga quente (âmbar, ocre, vermelho) · Escala: grande
- Padrão a quebrar: horizonte fora do meio
- Detalhe (companheiro inesperado): um corvo empoleirado na ombreira, olhando para a vila.

## Escolha (critérios da §2.7.4)
- **V2.** Melhor leitura em cinza: céu escuro em cima e chão claro embaixo separam os planos só pelo valor, e o castelo sai
  em silhueta contra o rasgo de luz. O horizonte alto dá o chão que o pedido exige (campo florido, caminho, vila). Ponto
  focal claro: o cavaleiro de frente, com a sobreveste laranja como único acento quente forte. É a mais distante da solução
  óbvia (dia ensolarado, luz do alto à esquerda).
- V1 descartada: contraluz com paleta pastel se contradizem, e o contraluz apaga o "campo florido colorido" do pedido.
- V3 descartada: a paleta dessaturada briga com "campo florido colorido", e com o cavaleiro pequeno o foco se perde.
- V4 descartada: visto por trás e escorado numa árvore, o tronco cobre o cavaleiro e a silhueta não se lê.
