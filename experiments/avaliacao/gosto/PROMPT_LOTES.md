# Prompt para o agente que produz lotes de voto

Copie o bloco abaixo para o agente. Ele complementa `experiments/avaliacao/gosto/PRODUZIR_PARA_VOTO.md` (como produzir e postar).

```
Leia e siga experiments/avaliacao/gosto/PRODUZIR_PARA_VOTO.md no repositório /home/leonardo/workspace/pessoal/pixel-artist-skill.
Produza o próximo lote de 200 itens para o voto cego do dono, com as condições abaixo. O objetivo é treinar e testar um
modelo do gosto do dono que generalize, então cobertura, variância e separação treino/teste importam mais que capricho.

1. COBERTURA (planeje os 200 briefs antes de desenhar e grave a matriz em experiments/<lote>/briefs.json):
   - Categorias: personagem, npc_monstro, animal, antropomorfico, retrato, prop, tile, efeito, ui, cenario.
   - Realismo: chibi, estilizado, realista, hiper-realista. Use as combinações que fazem sentido (ui e efeito sobretudo
     chibi/estilizado; cenario e retrato sobretudo realista/hiper).
   - Meta: ~5 itens por combinação categoria × realismo válida, de modo que nenhuma categoria passe de 15% do lote.
   - Varie também a resolução (32/48/64/96), a animação (~30% com idle de 4 quadros) e os temas (sem repetir o
     mesmo tema no lote; evite os temas de lotes anteriores listados em experiments/*/briefs.json).

2. REFERÊNCIA: metade dos itens com referência de estilo do dataset (ref_id sorteado na mesma categoria e resolução,
   como no handoff) e metade sem referência (ref vazio; poste com referencia=None).

3. VARIÂNCIA DE QUALIDADE (o modelo precisa ver de ruim a excelente):
   - 70% "completo": até 3 passadas, revisão visual ampliada, NOTAS.md.
   - 30% "rascunho": 1 passada, sem revisão visual (só o verificar.py precisa passar).
   - Registre no campo origem: "claude-completo:<item>" ou "claude-rascunho:<item>". Nunca na descrição.

4. TESTE SEPARADO: sorteie 20% dos briefs (40 itens, estratificados por categoria) para teste. Poste o lote em DOIS
   nomes de lote: "<lote>" (os 160 de treino) e "<lote>_teste" (os 40 de teste). A ordem de postagem dos 200 é uma só,
   embaralhada, para o dono não perceber a divisão.

5. CONSISTÊNCIA DO DONO: além dos 200, reposte às cegas 20 itens que o dono JÁ votou em lotes anteriores (sorteie entre
   os votados com nota 0, 1, 2 e 3, ~5 de cada), copiando o mesmo PNG e a mesma referência para um item novo do lote
   "<lote>_repeticao", com origem "repeticao:<id do item original>" e a mesma descrição do original. Misture-os aos
   200 na ordem de postagem. Não leia as notas antigas para nada além de sortear.

6. Classificadores: rode os 3 comandos da seção 4 do handoff depois de postar.

7. Entregue: experiments/<lote>/README.md (matriz de cobertura, contagens por categoria × realismo, % com referência, %
   rascunho, quais lotes são teste e repetição) e avise o dono com o endereço http://127.0.0.1:8765/ e o número de
   pendentes. Não faça commit sem o dono pedir.

Para paralelizar, use subagentes com 3 a 5 itens "completos" cada (os rascunhos podem ir em grupos de 10). Nos lotes de
100 e 200, com 10 itens por subagente, a nota média do dono foi 0,97; com 3 por subagente (lote misto), foi 2,17. O
esforço por item pesa. Use nomes de lote sequenciais (lote_300, lote_400, ...).
```

## Como os dados são usados
- **Treino do gosto:** todos os lotes com voto do dono, exceto os `_teste` e os `_repeticao`.
- **Teste:** os lotes `_teste`, nunca usados no treino. Com eles a avaliação fica robusta e comparável entre versões do modelo.
- **Teto de consistência:** concordância entre o voto original e o da repetição (exata, ±1, kappa ponderado). Nenhum
  modelo deve superar isso.
- **Curva de aprendizado:** AUC no teste com 25%, 50%, 75% e 100% do treino. Se ela parar de subir, não é preciso
  produzir mais lotes.
