# Handoff da sessão: skill pixel-artist, pixely e testes (0.2.0 → 0.12.0)

**Data:** 2026-11-30
**Projeto:** `/home/leonardo/workspace/pessoal/pixel-artist-skill`
(repositório `leonardo-moraes360/pixel-artist-skill`)
**Duração:** sessão longa, de 29 a 30/11

## Estado atual
- `main` em `08b6e6bb` (merge do PR #29), árvore limpa e sem PR aberto.
- Skill instalada: **pixel-artist 0.12.0**, pelo marketplace do GitHub (`claude plugin list`).
- Container `inkling` (sglang, Inkling-2-Mini, porta 30000) está **no ar** e ocupa ~29 GB da RTX 5090. O id do modelo
  agora aparece como `inkling-2-min`.
- Nada rodando em segundo plano.

## O que foi feito, por linha de trabalho

### Skill (todas as propostas em `docs/propostas/`, marcadas como aplicadas)
| versão | o que entrou | origem |
|---|---|---|
| 0.3.0 | regras de cena, edições do SkillOpt | lote 1 do cavaleiro e SkillOpt r4 |
| 0.4.0 | parâmetro `criatividade` e `tools/roteiro.py` | pedido do dono |
| 0.5.0 | continuidade entre planos, transição suave (`planos.py --perfil`), pose | votos no lote criativo |
| 0.6.0 | construção assentada no terreno, eixos `massa` e `olhar`, caixa do fundo | lote 0.5.0 |
| 0.7.0/0.7.1 | geometria antes de tom, tom por luminância, cota recalculada; deduplicação | raposa v14 |
| 0.8.0 | eixos separados (**realismo, resolução, enquadramento, complexidade**), escala de realismo | referência do esqueleto |
| 0.9.0 | planos de valor e **cor quebrada** por região, `tools/regioes.py`; hiper até ~256 cores | cavaleiro "chapado" |
| 0.10.0 | **volume pela forma** (sólidos, seções, oclusão, sombra entre peças, lâminas), `tools/volume.py` | protótipo 3D + ablação |
| 0.11.0 | **construção 2D** (cabeça Loomis, manequim com interpenetração por pixel, linhas de fluxo) | cavaleiro por construção |
| 0.12.0 | calibração dos checks (pixely como guarda; pixels isolados por nível e tipo; cor quebrada em aglomerados; `roteiro.py --tipo sprite/prop/efeito`) | lote de 36 referências |

### pixely (modelo local, `pixely/`)
- **v0.3** (PR #25):
  - **dataset v3:** 89.813 itens com licença por item, 24% opacos. O git versiona só metadata e scripts; as imagens se
    reconstroem com `fetch_sources_v3.sh`, `oga_fetch.py` e `build_v3.py`.
  - **crítico:** acurácia 0,69 → 0,82; em opacos 0,46 → 0,75.
- **Limitações:**
  - o "limpo" em cena opaca segue baixo (0,17);
  - o pixely **não separa os votos do dono** (`experiments/avaliacao/pixely_votos/`). No lote de 36, os itens aprovados tinham
    *menos* "limpo".
- **Uso decidido:** guarda de higiene (classe `reamostrado`), não juiz de gosto.

### Experimentos (`experiments/`)
- **Cavaleiro:** lotes votados em `experiments/cavaleiro/v1*/`. A série de rodadas hiper-realistas está em `geracoes/`
  (fora do git):
  - `cavaleiro_3d` (render SDF), `cavaleiro_2d_volume` ("corpo resolvido");
  - `cavaleiro_construcao` ("rosto resolvido"), `cavaleiro_construcao_v2` ("sensacional").
- **Raposa v15** (PR #27): erro médio por região 10,6 → 9,9; regra 47 aplicada (o vazamento do verde-azulado estava na
  limpeza por mediana); discriminador v2 (`ml/disc2.py`).
- **Ruivo** (PR #29, `experiments/replicacao/ruivo/`): 6 rodadas, erro 25,5 → 13,9, discriminador 0,26 → 0,46 (referência 0,72).
- **Lote de 36** (PR #29, `experiments/lotes/referencias/`): 36 referências do dataset v3 × matriz de parâmetros,
  12 subagentes no Aseprite. Votos: 18/36 aprovados, 7 excelentes.
- **SkillOpt** (`experiments/agentes/skillopt/`): r5 **sem ganho** no teste repetido (0,707 contra 0,721). Parado: o ruído vem
  de scripts que o Inkling quebra, e o benchmark está desatualizado em relação à skill 0.8+.

## Decisões importantes (com o porquê)
- **A skill só muda com aprovação explícita do dono.** O fluxo é: proposta em `docs/propostas/`, aprovação, aplicação,
  bump de versão, PR, merge, troca da instalação.
- **3D é meio, não dependência.** O render 3D eliminou o "flat" e mostrou as features certas, e a skill as pede no desenho
  2D. O 3D fica opcional, só para conferir a forma.
- **O voto do dono é o juiz de gosto.** Nenhuma métrica (pixely, perfil, coerência, montagem) separou os votos.
- **Referências sem licença** (raposa, ruivo, esqueleto, fotos) nunca entram no git nem viram dado. Painéis com elas
  ficam no scratchpad.
- **Hiper-realista:** paleta até ~256 cores (o dono aprovou 220), sem contorno, plano médio por padrão.
- **Peito em V da raposa mantido** pelo dono. O problema que ele apontou era gola × pescoço, já corrigido.

## Pegadinhas (economizam tempo)
- **O Skill tool desta sessão carregava uma versão antiga da skill** (anterior à 0.8). Em subagentes, mande ler o
  `SKILL.md` direto do arquivo: `~/.claude/plugins/cache/pixel-artist-skill/pixel-artist/<versão>/skills/pixel-artist/SKILL.md`.
  Também não confie no `SKILL.md` do repositório quando a cópia de trabalho estiver em branch antiga.
- **Push por SSH trava** desde a queda de energia. Use HTTPS:
  `timeout 120 git -c credential.helper= -c credential.helper='!gh auth git-credential' push -q https://github.com/leonardo-moraes360/pixel-artist-skill.git <branch>`.
  O fetch usa a mesma forma.
- **Merge de PR:** use `gh api -X PUT repos/.../pulls/N/merge -f sha=<head>`. Fixar o sha evita mergear sem o último
  commit (aconteceu no PR #22 e exigiu o #23). `gh pr edit` falha por causa do Projects classic; use `gh api -X PATCH`.
- **Trocar a instalação:**
  - antes do merge: `claude plugin marketplace add "$PWD"` (ou a worktree);
  - depois: `marketplace update` / `add leonardo-moraes360/pixel-artist-skill`, depois `uninstall` e `install`;
  - confira com `grep` no `SKILL.md` do cache.
- **GPU:** a RTX 5090 (32 GB) não roda o `inkling` e um treino ao mesmo tempo. O dono para o container para treinar;
  pergunte antes. Render 3D e geradores rodam em CPU.
- **Python:** use `pixely/.venv/bin/python -I`, porque o python do sistema não tem numpy.
- **Aseprite 1.3.18** em `/usr/bin/aseprite`. Funciona em batch: `aseprite -b --script-param out=... --script build.lua`;
  `saveCopyAs` exporta.
- **Commits** sem linha de coautoria (AGENTS.md). A memória do projeto tem 2 notas em
  `~/.claude/projects/-home-leonardo-workspace-pessoal-pixel-artist-skill/memory/`.

## Pendências e perguntas abertas
- [ ] **Seres vivos são o ponto fraco** (animais e antropomórficos 2/12, retratos 0/2) e **animação idle** (2/8). O
  próximo lote deve focar aí, com a 0.12.0.
- [ ] Raposa: gola 1,8 px à direita, olho direito, cantos em L a 1,10× a referência (limite 1,0×).
- [ ] Ruivo: gola branca barrada pelo pixely (bandas). Com a 0.12.0 (pixely como guarda, referência tem bandas 0,46), ela
  deve passar; refazer a rodada 7.
- [ ] Cavaleiro: versão combinada (cabeça da construção + ombros/peito da v2 com ombreiras menores + pernas arredondadas)
  nunca foi feita.
- [ ] `volume.py`: limites de junção e metal ainda descalibrados (reprovam até o 3D); a regra 61 (valor pela forma)
  segue sem métrica automática.
- [ ] Teste dos datasets sintéticos (Angais 1,4M, azygod 172k) contra o pixely v0.3, como conjunto separado. O dono
  aprovou fazer.
- [ ] SkillOpt: só volta depois de revisar o benchmark (eixos 0.8+, regras de volume, nome `inkling-2-min`) e de reduzir
  a quebra de scripts do Inkling.

## Caminhos novos e de melhoria (sugestões)
1. **Lote focado em seres vivos e animação** (24–36 itens, mesma mecânica do lote de 36). Medir se a 0.12.0 sobe
   animais, antropomórficos, retratos e idle.
2. **Juiz de gosto aprendido:** com ~60 votos acumulados (30 cenas do cavaleiro + 36 do lote + rodadas), treinar um
   classificador de preferência leve por cima de features do pixely ou do extrator. Só usar como sinal, nunca como portão,
   e só se separar votos fora da amostra.
3. **Pipeline de animação:** a skill tem §7 (idle, walk, ataque), mas nada medido. Criar checks de animação (arcos,
   antecipação, consistência de volume entre quadros, pivô fixo) e um teste de walk cycle.
4. **Construção 2D como ferramenta:** transformar `loomis.py`, o manequim com profundidade por pixel e as linhas de
   fluxo dos geradores de `geracoes/cavaleiro_construcao*` numa biblioteca em `tools/`, para que cada subagente não
   reescreva o mesmo código.
5. **Aseprite como entrega padrão:** todos os itens do lote saíram com `.aseprite` por script. Vale um
   `tools/aseprite_build.py` comum (camadas, tags, slices, export) e um check que recompõe camadas == PNG.
6. **pixely v0.4:**
   - mais cena opaca real (só 678 itens hoje);
   - classe de pseudo pixel art (os sintéticos);
   - calibração por nível de realismo, para o "flat" não punir chibi e estilizado.
7. **Revisão do benchmark SkillOpt** para os eixos novos, se ainda houver interesse em otimização automática.

## Arquivos para ler ao retomar
- `plugins/pixel-artist/skills/pixel-artist/SKILL.md`: a skill 0.12.0 (~8.600 palavras).
- `docs/propostas/2026-11-30-calibracao-lote-36.md`: última proposta, com a evidência dos votos.
- `experiments/lotes/referencias/README.md` e `votos.json`: o lote de 36.
- `treino/runs/v03/RELATORIO.md` e `treino/MODEL_CARD.md`: o pixely atual.
- `experiments/replicacao/raposa/README.md` e `experiments/replicacao/ruivo/README.md`: as replicações.
- `plugins/pixel-artist/skills/pixel-artist/tools/README.md`: ferramentas (`planos.py`, `regioes.py`, `volume.py`,
  `roteiro.py --tipo`).
