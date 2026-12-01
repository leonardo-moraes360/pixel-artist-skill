# Experimento: cena do cavaleiro (10 gerações independentes)

Mesmo pedido, executado 10 vezes em subagentes separados com a skill `pixel-artist` 0.2.0, sem perguntas ao usuário:

> Um cavaleiro com armadura, sentado, escorado em uma árvore em segundo plano; em primeiro plano um campo florido colorido
> com grama cor de esmeralda; em último plano um caminho que se estende até uma vila no pé de uma colina; no topo da colina
> um castelo medieval fortificado.

| Pasta | Conteúdo |
|---|---|
| `g01`–`g10` | `cena.png` (nativa), `gerar_cena.py` (gerador da própria geração), `NOTAS.md` (parâmetros, suposições, checks) |
| `comparativo.png` | as 10 lado a lado, ampliadas por fator inteiro |
| `skill-feedback.jsonl` | 10 casos com o voto do dono, as regras da skill que falharam e critérios verificáveis |
| `medir_planos.py`, `medidas_planos.json` | contraste, saturação e detalhe por plano nas gerações e numa referência CC0 |

**Voto do dono:** aprovadas g01, g06, g08, g09, g10; rejeitadas g02, g03, g04, g05, g07. No conjunto: vegetação muito boa;
detalhamento, volume, sombra, desfoque e cenário fracos.

**O que as medidas mostram:** as 10 resolveram a cena como `detalhe=médio` e mantêm o fundo com 0,48–1,08× o contraste do
primeiro plano (a referência CC0 medida tem 0,21×). As razões não separam aprovadas de rejeitadas. Proposta de regras:
`docs/propostas/2026-11-29-regras-de-cena.md`.

As ampliações 4× e os painéis de checks de cada geração não foram versionados; para recriar, rode o `gerar_cena.py` de cada
pasta (Python com numpy, scipy e Pillow).
