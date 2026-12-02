# Lote 400: cobertura × qualidade × ref × treino/teste

200 briefs (`c001`–`c200`) + 20 repetições cegas para treinar/testar o modelo de
gosto do dono. Skill alvo: pixel-artist 0.12.0.

## Status

**Produzido, postado e classificadores votaram.** Aguardando 220 votos do dono em
http://127.0.0.1:8765/ (`lote_400` 160 + `lote_400_teste` 40 + `lote_400_repeticao` 20).

## Matriz de cobertura (categoria × realismo)

| categoria | chibi | estilizado | realista | hiper-realista | total |
|---|---:|---:|---:|---:|---:|
| personagem | 5 | 5 | 5 | 5 | 20 |
| npc_monstro | 5 | 5 | 5 | 5 | 20 |
| animal | 5 | 5 | 5 | 5 | 20 |
| antropomorfico | 5 | 5 | 5 | 5 | 20 |
| retrato | 2 | 3 | 8 | 7 | 20 |
| prop | 5 | 5 | 5 | 5 | 20 |
| tile | 5 | 5 | 5 | 5 | 20 |
| efeito | 7 | 8 | 3 | 2 | 20 |
| ui | 8 | 8 | 3 | 1 | 20 |
| cenario | 2 | 3 | 8 | 7 | 20 |

Nenhuma categoria >15% (todas 20/200 = 10%).

## Contagens

| eixo | distribuição |
|---|---|
| categoria | 20× cada |
| realismo | chibi 49, estilizado 52, realista 52, hiper-realista 47 |
| resolução | alta (64 px): 54, alta (96 px): 51, baixa (32 px): 56, média (48 px): 39 |
| animação | 60 idle 4 quadros (30%), 140 estáticos |
| com_ref | 100 com referência (50%), 100 sem |
| qualidade | completo 140 (70%), rascunho 60 (30%) |
| split | treino 160, teste 40 (4 por categoria) |

## Lotes na UI

| lote | conteúdo | postado |
|---|---|---:|
| `lote_400` | 160 treino (`claude-completo:` / `claude-rascunho:`) | 160 |
| `lote_400_teste` | 40 teste (mesma regra de origem) | 40 |
| `lote_400_repeticao` | 20 já votados (origem `repeticao:<id>`) | 20 |

Postagem: 220 itens numa ordem só embaralhada. `descricao` = tema · realismo ·
resolução [· 4 quadros]; origem nunca na descrição. Referência: path do dataset se
`com_ref`, senão `None`.

## Produção

- Completo → `geracoes/lote_400/claude-completo/<item>/`
- Rascunho → `geracoes/lote_400/claude-rascunho/<item>/`
- Repetições copiadas → `geracoes/lote_400/repeticao/<id_original>/`
- Completude verificada: 200/200 PNGs (+ sheets animados)

## Classificadores (cegos; só nos 220 deste lote)

| votante | n | média | distribuição |
|---|---:|---:|---|
| `classificador:w96_gosto` | 220 | 1,40 | razoável 133 · bom 87 |
| `classificador:w96_gosto98` | 220 | 1,00 | razoável 220 |
| `classificador:w96` | 220 | 0,88 | ruim 63 · razoável 120 · bom 37 |

## Aguardando dono

220 pendentes em http://127.0.0.1:8765/

## Arquivos

- `briefs.json` — 200 briefs
- `workers.json` — partilha de produção
- `repeticao.json` — 20 repetições (notas só no manifesto)
