# Proposta (aprovada e aplicada): edições do SkillOpt com o Inkling, revisadas

**Status:** aprovada e aplicada ao `SKILL.md` (plugin 0.3.0) em 2026-11-29; o item 30 entrou junto com o item 21 (seção Cena).
**Origem:** rodada r4 do SkillOpt com o benchmark `pixelart` (`experiments/agentes/skillopt/`), Inkling-2-Mini local como alvo e
otimizador. Skill otimizada completa: `experiments/agentes/skillopt/skill_otimizada_r4.md`.
**Evidência:** no teste (8 tarefas × 3 repetições), a skill otimizada teve 0,690 ± 0,092 contra 0,549 ± 0,054 da original;
menos scripts quebrados (4 × 7 em 24) e nota maior quando o script roda (0,828 × 0,775). Evidência moderada: a mesma skill
varia até 0,17 entre repetições. Piorou em duas tarefas (cavaleiro de frente 0,56 → 0,29; caverna 0,74 → 0,47).

O SkillOpt propôs 6 acréscimos (~2,4 mil caracteres). Revisão de cada um:

## Aceitar

### 25. Quantizar para a paleta antes de salvar (§2, após o item 5 "Paleta mestre")
> Quantize tudo à paleta antes de salvar: gradientes, variação de luz e texturas podem ser calculados em float, mas a imagem
> final contém apenas cores da paleta mestre. Verifique por código o número de cores distintas do PNG (alvo: o tamanho da
> paleta do projeto). Cores a meio caminho entre tons da rampa viram ruído de paleta.

*Revisão:* tirei o "alvo ≤ 24" fixo da versão do SkillOpt — a paleta é do projeto (§2 já dá as faixas).

### 26. Sombreamento mínimo em toda peça (§6, Sombreamento e técnicas)
> Toda peça recebe sombreamento de no mínimo 2–3 tons, com massa de sombra no lado oposto à luz (~10–15% em rosto e peças
> finas, ~25% no corpo) e o tom intermediário — inclusive em `chibi` e em detalhamento `médio`. Preenchimento chapado não é
> estilo, é defeito.

*Revisão:* tirei a menção ao pixely do texto da regra (a regra vale sem a ferramenta). Coerente com a crítica do dono
("volume e sombra fracos") e com a §6 atual (massa de sombra).

### 27. Sombra sempre dentro da rampa (§6, Sombreamento e técnicas)
> Nunca sombreie multiplicando ou ajustando RGB em float na imagem toda: isso gera cores fora da paleta e apaga a rampa.
> Calcule o campo de sombra por peça (normal, profundidade até a borda, oclusão por outros objetos), quantize cada pixel para
> o tom mais próximo da rampa daquela peça e confira por histograma local que a sombra não migrou.

### 28. Alfa binário também em efeitos (§6, regras gerais)
> Pixel art usa alfa 0 ou 255. Sombra projetada, brilho, glow e blush não usam transparência parcial: use uma cor opaca da
> paleta ou remova o efeito. Nenhum pixel semitransparente, inclusive no AA de curvas (tons da rampa, nunca alfa).

## Aceitar corrigida

### 29. Conferência de entrega (§8, item 4 dos checks)
A versão do SkillOpt manda "fundo transparente" sempre — **errado para cena e tile**, que são opacos. Proposta:
> Antes de entregar, verifique por código: sprite, prop e personagem com fundo transparente (alfa 0) e silhueta ocupando
> 10–90% do quadro; cena e tile opacos; nenhuma cor fora da paleta mestre; nenhuma cor cobrindo mais de ~40% da silhueta
> (área chapada); nenhum pixel isolado fora de AA ou textura intencional.

## Adiar

### 30. Números da perspectiva atmosférica em "Planos" (§6 Tiles)
O SkillOpt acrescentou "contraste e detalhe do plano distante ≤ 0,5× os do primeiro plano; planos distantes como massas
simples; medir em vez de estimar". É o item 21 da proposta `2026-11-29-regras-de-cena.md` — mas aqui foi **aprendido da
própria nota do benchmark**, que usa esses limiares, então não é evidência independente. Decidir junto com o item 21.

## Não incluído
- Blocos vazios `<!-- SLOW_UPDATE_START/END -->` (marcadores internos do SkillOpt).

## Próximos passos
1. Mais tarefas por split (8 é pouco para ganhos menores que ~0,1) e 3+ repetições na validação do gate.
2. pixely v0.3 com cabeça "é pixel art?" treinada também com negativos bicúbicos e JPEG, e válida em cena opaca.
3. Incluir os votos do dono (aprovado/rejeitado) como sinal: hoje a nota não mede gosto.
