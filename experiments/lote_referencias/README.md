# Lote de referências variadas (skill 0.11.0)

Pedido do dono: parar de focar num exemplo só. 36 referências escolhidas do dataset v3 do pixely (`pixely/data_v3`, licença
por item; lista em `referencias.csv`) estratificadas por categoria, resolução e modo, mais uma matriz de variações
(`matriz.json`) que muda, para cada referência, o tema e os parâmetros da skill: realismo, tipo, resolução, enquadramento,
complexidade, criatividade, paleta e animação. 12 subagentes desenham 3 itens cada, no Aseprite local (1.3.18, por script
Lua em modo batch), em `geracoes/lote_refs/rNN/` (fora do git).

## Prompt base (o subagente preenche com a linha da matriz)
```
Desenhe um asset ORIGINAL de pixel art: <tema>.
Use a referência <ref> (imagem <id> do dataset v3, licença <licenca>, autoria <autoria>) só como referência de estilo
— paleta, luz, tratamento de contorno e textura —, nunca de composição, personagem ou pixels.
Parâmetros: realismo=<realismo> · tipo=<tipo> · resolução=<resolucao> · enquadramento=<enquadramento> ·
complexidade=<complexidade> · criatividade=<criatividade> · paleta=<paleta> · animação=<animacao>.
Resolva o que faltar pela skill e declare as suposições; se a combinação for incompatível (§1 Compatibilidade), avise e
use a alternativa mais próxima.
```

Referências: imagens do dataset v3 com as licenças listadas (CC0, CC-BY, CC-BY-SA, OGA-BY, GPL); os desenhos do lote são
originais e não copiam pixels delas.

## Resultado e votos (2026-11-30)
`comparativo.png`: cada célula traz a referência do dataset (esquerda; licenças e autoria em `referencias.csv`) e o asset
original gerado (direita). Os arquivos de cada item (`.aseprite` com camadas, PNG, GIF dos animados, scripts e `NOTAS.md`)
ficam em `geracoes/lote_refs/rNN/`, fora do git. Os subagentes carregaram de início uma versão antiga da skill; todos os
itens foram refeitos pela 0.11.0 lida do arquivo, com a versão antiga guardada em cada pasta.

Votos do dono (`votos.json`): 18 de 36 aprovados, 7 excelentes (r13, r14, r18, r19, r20, r23, r24).

| grupo | aprovados |
|---|---|
| cena, efeito, prop, UI | 7/8 (os 7 excelentes) |
| personagem e NPC/monstro | 8/12 |
| animal e antropomórfico | 2/12 |
| retrato | 0/2 |
| com animação idle | 2/8 |

No pixely v0.3, os aprovados tinham menos "limpo" (0,30 contra 0,46) e mais "flat" e "chuvisco" que os demais. Daí saiu a
calibração da skill 0.12.0 (`docs/propostas/2026-11-30-calibracao-lote-36.md`).
