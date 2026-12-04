# Proposta: alinhar a skill ao binário sem Python (`checar`/`normalizar`) e às lições da Rodada 3

**Status:** itens 1–4 aprovados pelo dono e aplicados em 2026-12-04 (skill `0.17.0`); item 5 opcional (modularização em `references/`) adiado para preservar o recurso MCP `skill://pixel-artist/SKILL.md` completo em arquivo único.

## Origem e evidência

1. **Uso real na Rodada 3 (*Infinity Adventure / Magicless*, 2026-12-04):** produção de 16 conceitos (8 personagens `88×128`, 4 construções `176×176`, 4 cenários `320×180`) no Antigravity + Paprika com a skill `0.16.0` e o binário `pixely` `v0.2.1`.
   - O `python3` do sistema não tinha `numpy`, `scipy` nem `Pillow`, impedindo o uso de todos os scripts em `tools/` (`normalizar.py`, `extract.py`, `planos.py`, `regioes.py`, `volume.py`). O agente precisou improvisar um script próprio em stdlib + `godot --headless` para JPG→PNG.
   - Os sprites aderiram à paleta mestre HD do projeto (`paleta.py`, `rampas_hd()`, 104–240 cores em `realismo=realista`), gerando conflito aparente com o teto estrito de 64 cores da §2.5 (que hoje só prevê exceção para `hiper-realista`).
   - Em pranchas de exploração/conceito no board, `bones` e o registro imediato de feedback em `skill-feedback.jsonl` não cabem da mesma forma que em sprites finais de produção.
2. **Itens de skill pendentes da triagem v0.2.0** ([2026-12-02-atritos-pixely-v0.2.0.md](2026-12-02-atritos-pixely-v0.2.0.md)): itens 1/G1 (limite 64×64 do `gerar`), 3 (`pixely checar`), 6 (checar `pixely versao` na §8), 7 (trocar "pixely v0.5" por "crítico v0.5"), 9 (exemplos de referência protegida), 10 (`bones` e caminho padrão do `skill-feedback.jsonl`) e G4 (uso do gerador fora de LPC).

## Mudanças propostas no `SKILL.md` (→ versão `0.17.0` no `plugin.json`)

### 1. Paleta mestre HD do guia de estilo prevalece (§2, item 5)
Acrescentar após a faixa de cores da §2.5:

> Quando o guia de estilo do projeto definir uma paleta mestre própria acima de 64 cores (ex.: *pseudo pixel art detalhada* com rampas HD de 100–256 cores em `realista`), **a paleta mestre do projeto prevalece** sobre o teto genérico de 64 cores — mantendo obrigatórias a quantização estrita nessa paleta, a grade fixa e o alfa binário.

### 2. Referência protegida com exemplos concretos (§4)
Expandir o parágrafo de separação generalizável × específico (§4, linha 195):

> - **Vocabulário do gênero (reaproveitável):** proporção, direção de luz, paleta ou temperatura de cor, tipo de equipamento ou arquitetura, técnicas de sombreamento e traços genéricos da criatura.
> - **Assinatura da obra (não reproduzir):** elemento narrativo único, composição e pose idênticas, rosto/silhueta reconhecíveis, marcas e logotipos. Confira que a silhueta do resultado não coincide com a da referência.

### 3. Separar conceito/exploração de asset de produção (§8 e §9)
- **§8, item 2 (`bones`):** tornar a camada `bones` obrigatória em personagem/criatura que será animado ou em set de direções de produção; opcional em pranchas de conceito/direção visual.
- **§8, item 8 e §9, item 1 (`skill-feedback.jsonl`):**
  - Quando não houver repositório de arte, gravar em `~/.local/share/pixel-artist/feedback.jsonl` e informar o caminho ao usuário.
  - Em pranchas aguardando retorno no board, registrar o rascunho com `status: "pendente"` ou atualizar logo após o feedback humano.

### 4. Binário `pixely` como caminho primário de normalização e checks (§4, §8, §10)
- **§8, início:** conferir `pixely versao` (ou MCP ativo); se faltar, mostrar o comando de instalação (`README.md`) e seguir declarando que rodou sem o binário.
- **§4 (`normalizar`):** usar `normalizar_sprite` / `pixely normalizar` (lê PNG e JPEG, aceita `.gpl`/`.hex`/`.json`/`.png`, `--tamanho WxH` e `--chroma-key`) antes de recorrer a `tools/normalizar.py`.
- **§8, item 4 (`checar`):** usar `checar_sprite` / `pixely checar` (com `--paleta`, `--painel`, `--tipo cena --perfil` para cenários e `--sheet WxH` / `--quadros pasta/` para animações) como verificador padrão sem Python.
- **§8 e §10 (nomenclatura e limites do gerador):**
  - Trocar "pixely v0.5" por "crítico v0.5 (binário `pixely`)".
  - Documentar explicitamente na §10 que `gerar_direcao` e `proximo_quadro` aceitam **apenas até 64×64 em escala nativa** (faixa útil 48–62 px), não devem receber sprites maiores reduzidos, e têm acerto de ~0,40 fora de LPC (usar no máximo como esboço de volume da vista de costas).

### 5. Decisão opcional em aberto: modularização do `SKILL.md`
O `SKILL.md` atual tem 364 linhas (~6,5 mil palavras). Fica à decisão do dono aprovar junto ou numa segunda rodada a extração dos blocos especializados (`hiper-realista`, `cena`, `quadrupedes`, `aseprite`, `skillopt-gan`) para `plugins/pixel-artist/skills/pixel-artist/references/*.md`, mantendo `SKILL.md` focado no fluxo principal (§1, §2, §8 e tabela de parâmetros).

## Critério verificável
1. Aprovação explícita do dono listando quais dos itens 1–5 entram.
2. Versão em [plugins/pixel-artist/.claude-plugin/plugin.json](../../plugins/pixel-artist/.claude-plugin/plugin.json) incrementada para `0.17.0`.
3. `claude plugin validate .` e `claude plugin validate ./plugins/pixel-artist` verdes no job `skill` do CI.
4. `pixely checar`, `pixely normalizar` e `pixely revisar --paleta` cobertos por testes em `internal/engine/` e `internal/mcp/`.
