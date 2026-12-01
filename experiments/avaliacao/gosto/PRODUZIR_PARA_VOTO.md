# Handoff: produzir imagens e postar no voto cego

Para um agente que vai gerar assets com a skill pixel-artist e colocar na interface de voto do dono. Repositório:
`/home/leonardo/workspace/pessoal/pixel-artist-skill`. Os comandos rodam da raiz dele.

## Regras
- Siga a skill **lendo o arquivo** `~/.claude/plugins/cache/pixel-artist-skill/pixel-artist/0.12.0/skills/pixel-artist/SKILL.md`
  (ou a versão mais nova que existir em `~/.claude/plugins/cache/pixel-artist-skill/pixel-artist/`). Não use o Skill tool:
  ele carregou versão antiga em sessões anteriores.
- **Não mostre ao dono quem fez nem qual é a versão.** O campo `descricao` leva só tema, realismo e resolução. A origem
  vai no campo `origem`, que a página não mostra.
- Nunca leia, altere ou apague votos (`experiments/avaliacao/gosto/dados/votos.db`) fora das ferramentas abaixo.
- Imagens ficam em `geracoes/` (fora do git). Não faça commit sem o dono pedir; commits vão **sem** linha de coautoria
  (AGENTS.md).
- Referências de estilo só do dataset do pixely (`datasets/v4/images/<id>.png`), que tem licença aberta por item.
  Use a referência só para paleta, luz, contorno e textura, nunca para composição nem pixels.
- O inkling (LLM local) **não serve para desenhar**: no teste cego, Claude teve 8/12 aprovados e o inkling 1/12. Se
  usar o inkling para código, rode **um pedido por vez** (a GPU bate no teto de energia com 3) e nunca durante um
  treino do pixely.

## 1. Briefs
Crie `experiments/<lote>/briefs.json` com uma lista de itens assim (exemplos: `experiments/lotes/vivos/briefs.json` e
`experiments/lotes/misto/briefs.json`):

```json
{"item": "z01", "tema": "cervo adulto com galhada, de perfil", "categoria": "animal", "realismo": "realista",
 "resolucao": "alta (64 px)", "animacao": "sem animação", "tipo": "2D lateral/frontal (vista de jogo)",
 "ref_id": "123456", "ref_licenca": "...", "ref_autoria": "...", "ref_fonte": "..."}
```

- `realismo`: chibi | estilizado | realista | hiper-realista. `resolucao`: baixa (32 px) | média (48 px) | alta (64 px) |
  alta (96 px). `animacao`: "sem animação" ou "idle de 4 quadros (...)".
- Sorteio da referência (mesma categoria e resolução, split de teste, pixel art estrita):

```bash
pixely/.venv/bin/python -I -c "
import csv,random; rows=[r for r in csv.DictReader(open('datasets/v4/metadata.csv')) if r['split']=='teste' and r['pixel_estrito']=='1' and r['categoria']=='animal' and r['resolucao']=='alta']
r=random.Random(1).choice(rows); print(r['id'], r['licenca'], r['autoria'][:80], r['fonte'])"
```

(Se `datasets/v4/metadata.csv` não existir, descompacte o `metadata.csv.gz` da mesma pasta.)

## 2. Produzir cada item
Pasta: `geracoes/<lote>/<origem>/<item>/` (`origem` = `claude` ou o nome do gerador).
1. Copie `geracoes/lote_refs/r05/px_lib.py` para a pasta e use-o como biblioteca de desenho. Exemplo de uso:
   `geracoes/lote_refs/r05/gen_r05.py`.
2. Escreva `gen_<item>.py` (numpy + px_lib). Ele grava `<item>.png` e, se animado, `<item>_sheet.png` com 4 quadros
   lado a lado. O quadro 0 é idêntico ao `<item>.png`, e o pivô fica fixo.
3. Rode e verifique:
   ```bash
   cd geracoes/<lote>/<origem>/<item> && ../../../../pixely/.venv/bin/python -I gen_<item>.py && cd -
   pixely/.venv/bin/python -I experiments/lotes/vivos/verificar.py geracoes/<lote>/<origem>/<item> <item> "<resolucao>" <realismo> <1|0> [0.8 se for efeito]
   ```
   O verificador confere altura exata, largura ≤ 1,6× a altura, alfa binário, cobertura ≥ 12%, teto de cores (chibi
   16, estilizado 24, realista 48, hiper 256) e os 4 quadros.
4. Veja ampliado (×6, nearest) e corrija pela skill, em no máximo 3 passadas. Escreva `NOTAS.md` com as suposições, as
   regras aplicadas e o que ficou fraco.
- Para paralelizar com subagentes, use 3 itens por subagente; o prompt usado está em `experiments/lotes/vivos/README.md`
  e na conversa de 2026-11-30. Cada subagente custa ~150–210 mil tokens.

## 3. Postar na interface
O servidor web precisa estar no ar:

```bash
curl -s -o /dev/null -w "%{http_code}\n" http://127.0.0.1:8765/ || (setsid nohup python3 -I experiments/avaliacao/gosto/web.py --porta 8765 >/dev/null 2>&1 &)
```

Postar pelo **MCP `gosto`** (registrado no escopo local deste projeto; ferramenta `postar_item` com `asset`,
`referencia`, `lote`, `descricao`, `origem`, caminhos absolutos) ou por Python, **em ordem aleatória**:

```bash
pixely/.venv/bin/python -I - <<'EOF'
import sys, json, random, os
sys.path.insert(0, 'experiments/avaliacao/gosto'); import banco as B
lote = 'lote_x'                                  # nome do lote
bs = json.load(open(f'experiments/{lote}/briefs.json')); its = []
for b in bs:
    anim = not b['animacao'].startswith('sem')
    for origem in ('claude',):                   # ou ('claude', 'outro') para comparar em pares
        p = f"geracoes/{lote}/{origem}/{b['item']}/{b['item']}" + ('_sheet.png' if anim else '.png'); assert os.path.exists(p), p
        its.append((p, f"datasets/v4/images/{b['ref_id']}.png",
                     f"{b['tema']} · {b['realismo']} · {b['resolucao']}" + (' · 4 quadros' if anim else ''), f"{origem}:{b['item']}"))
random.shuffle(its)
for p, ref, d, o in its: B.postar_item(p, ref, lote, d, o)
print('postados', len(its), 'pendentes do dono', len(B.pendentes('dono')))
EOF
```

## 4. Votos dos classificadores (cegos: nunca leem o voto do dono)

```bash
# 1) modelo de gosto treinado com os votos antigos (fica congelado para medir se generaliza)
pixely/.venv/bin/python -I experiments/avaliacao/gosto/votar_classificador.py --run pixely/runs_v4/w96 --modelo experiments/avaliacao/gosto/modelo_w96.npz --votante classificador:w96_gosto
# 2) modelo de gosto treinado com todos os votos de 4 níveis (se existir experiments/avaliacao/gosto/modelo_w96_banco.npz)
pixely/.venv/bin/python -I experiments/avaliacao/gosto/votar_classificador.py --run pixely/runs_v4/w96 --modelo experiments/avaliacao/gosto/modelo_w96_banco.npz --votante classificador:w96_gosto98
# 2b) modelo de gosto sobre o embedding DINOv2 (o melhor até agora: AUC ~0,69 fora da amostra)
pixely/.venv/bin/python -I experiments/avaliacao/gosto/votar_classificador.py --run pixely/runs_v4/w96 --modelo experiments/avaliacao/gosto/modelo_w96_banco_dino.npz --dino --votante classificador:gosto_dino
# 3) higiene do pixely (quartil de P(limpo); sabidamente inverso ao gosto, serve de controle)
pixely/.venv/bin/python -I experiments/avaliacao/gosto/votar_classificador.py --run pixely/runs_v4/w96
```

(Os pesos do pixely v0.4 também estão em `treino/runs/v04`; `--run treino/runs/v04` funciona igual, mas o votante passa a se
chamar `classificador:v04`.)

## 5. Avisar o dono
Mande para o dono o endereço **http://127.0.0.1:8765/**, quantos itens estão pendentes e o lote. A página mostra referência e
asset lado a lado, com 4 botões (ruim, razoável, bom, excelente) e atalhos 1–4. Depois dos votos, `/resultados` mostra a
concordância com os classificadores. Documente o lote em `experiments/<lote>/README.md` (briefs, como foi produzido e o
resultado) seguindo `experiments/lotes/vivos/README.md`.

## Estado em 2026-11-30
- O lote `lote_misto` (12 itens Claude: cervo, javali, gato, baú, mesa de alquimista, tile de muro, cavaleira, goblin,
  golem, explosão, ícones de UI e cabana) está postado e **esperando os votos do dono**. Não poste de novo.
- Proposta pendente de aprovação: `docs/propostas/2026-11-30-anatomia-quadrupedes.md`. Se for aprovada, o próximo lote
  deve refazer raposa, lobo, cavalo, urso, cervo, javali e gato com as regras 85–91, para comparar.
