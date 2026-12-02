# Proposta (aprovada e aplicada): informações obrigatórias e pergunta quando faltarem

**Status:** aprovada pelo dono em 2026-12-02 e aplicada (plugin 0.16.0).

## Problema
A §1 resolvia o que faltava no pedido com o guia de estilo e, sem ele, com os padrões marcados (*), declarando a
suposição. Na prática, isso deixava o agente desenhar um sprite inteiro em `realista`, `média` e `2D` quando o usuário
queria outra coisa, e o erro só aparecia na entrega. Pedido do dono: tornar obrigatórias as informações para rodar a
skill e, se o usuário não passar, perguntar por formulário ou de forma iterativa.

## Mudança (SKILL.md §1 e §8)
- **Obrigatórias:** assunto e tipo de asset; realismo; resolução; tipo e vista; paleta; conforme o asset, direções e
  animações (personagem ou criatura animado) e enquadramento (cena). Valem se vierem do pedido, das referências ou do
  guia de estilo.
- **Se faltar:** perguntar antes de desenhar, de uma vez e só pelo que falta. Com ferramenta de pergunta estruturada
  (formulário, ex.: `AskUserQuestion`), uma questão por item, 2–4 opções, o padrão (*) primeiro e marcado
  "recomendado". Sem ela, uma lista numerada com o padrão sugerido de cada item.
- **Saídas:** "use o padrão" → padrões declarados na linha de parâmetros. Sem interação (subagente, lote,
  experimento) → padrões, com os itens marcados `suposto`, para não travar os experimentos do repositório.
- Complexidade e criatividade continuam com padrão declarado, sem pergunta: têm padrão seguro por tipo de asset.
- §8, passo 1: conferir as obrigatórias e perguntar o que faltar antes de publicar os parâmetros.

## Como medir
Nos próximos pedidos interativos, conferir que (a) pedido incompleto gera uma única rodada de perguntas antes de
qualquer pixel, (b) pedido completo ou com guia de estilo não gera pergunta e (c) execuções de subagente seguem sem
travar, com `suposto` na linha de parâmetros.
