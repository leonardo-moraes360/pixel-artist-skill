# Proposta: suporte a sprites modulares no `pixely` (checks inter-camadas, normal maps, rampas e contorno pós-composição)

**Status:** itens 1–5 e item A (`SKILL.md` / skill `0.18.0`) aprovados pelo dono e aplicados em 2026-12-05; síntese 3D Fase 2 (5/8 direções e normal map OpenGL) implementada no `sintese3d`; gerador 96–128 px com diagonais pendente de rodada de treino.

## Origem e evidência

Levantamento empírico de 20 jogos open-source de pixel art e análise do pipeline modular dos Vagantes em `HANDOFF_SPRITES_MODULARES.md` (seção 5.4, 2026-12-05). Os principais defeitos encontrados em produção de sprites modulares (LPC, SS14, Flare, DCSS, Stendhal, Wesnoth, Mindustry, Widelands e Infinity Adventure) não aparecem olhando um único PNG isolado:

- **Cortes na borda do frame** em golpes/anexos (ex.: `club_arc`, `dodge_dust` em `88×128`).
- **Furos ao desequipar** quando a camada-base depende de uma peça de roupa para fechar a silhueta.
- **Desalinhamento de grade/pivô e de normal map (`_n.png`)** entre camadas empilhadas, ou normais fora da convenção OpenGL (+Y up, Z > 0,5).
- **Falsos alertas de cobertura e cores** quando `checar_sprite` audita uma peça modular isolada (luva, bota, arma: mediana de **3–10 cores** nos 20 jogos e cobertura < 10% do canvas) ou sprites com sombra semitransparente nos pés (Wesnoth, BrowserQuest, CDDA).
- **Costuras escuras duplicadas** ao aplicar contorno seletivo peça por peça em vez de aplicar na silhueta externa pós-composição (lição Mindustry).
- **Vazamento de cores de *palette swap*** quando cores reservadas (`pele`, `cabelo`, `metal`, `cristal`, chave magenta) aparecem por engano em peças fixas.

## O que entra no binário Go (`pixely`)

### 1. Auditoria de camadas modulares, normal maps e máscaras em `checar_sprite`
Novas opções opcionais em `pixely checar` e na ferramenta MCP `checar_sprite` (todas retrocompatíveis):
- `--camadas` (`camadas: []string`): lista ordenada de PNGs sobrepostos ao `png` base. Verifica dimensões idênticas (e compatibilidade de grade com `--sheet WxH`), `furo_ao_desequipar` (base sem buracos internos), `borda_cortada` em base + overlays (e por quadro quando `--sheet` está ativo), pivô (`base_y`) de cada camada e buracos na silhueta composta.
- `--normal-map` (`normal_map: string`): valida um mapa normal `_n.png` contra o albedo (ou contra a silhueta composta de `--camadas`): dimensões idênticas, cobertura de alfa 1:1 (`alfa_faltando == 0` e `alfa_sobrando == 0`), convenção OpenGL (`B > 127` / Z > 0,5, norma do vetor em `[0,85; 1,15]`) e detecção de mapa chapado (`(128,128,255)` uniforme).
- `--mascara` (`mascara: string`): valida máscara auxiliar (`_pc.png` / `_m.png`): dimensões idênticas e pixels opacos contidos dentro do alfa do albedo.
- `toca_borda` / `passa["sem_borda_cortada"]`: reportado diretamente também para sprite único (não só em `--sheet`).

### 2. Tipo `peca` (peça modular isolada) em `checar_sprite`
- `tipo="peca"` dispensa o piso de 10% de cobertura (peças como luvas, elmos e armas ocupam poucos pixels no canvas alinhado do corpo) e checa orçamento empírico de peça isolada (`passa["orcamento_cores_peca"]` para ≤ 16 cores, com aviso acima de 12 cores — referência real de 4–12 cores nos 20 jogos).

### 3. `--permitir-alfa-sombra` em `checar_sprite`
- Quando ativo (`permitir_alfa_sombra: true`), separa `alfa_parcial` em `alfa_parcial_sombra` (faixa inferior de 20% da caixa da silhueta, onde ficam sombras de contato) e `alfa_parcial_corpo` (restante do sprite). `passa["alfa_binario"]` avalia `alfa_parcial_corpo == 0`.

### 4. Contorno pós-composição em `normalizar_sprite` (`--compor`)
- `compor: []string` (`--compor a.png,b.png`): compõe (alpha-over) as camadas sobre a imagem base **antes** de aplicar `--limpar-furos` e `--contorno-seletivo`, desenhando o contorno seletivo apenas na silhueta externa final e evitando costuras escuras entre slots encaixados.

### 5. Validação de isolamento de rampas remapeáveis (`--rampas-isoladas`)
- `rampas_isoladas` (paleta `.gpl/.hex/.txt/.json/.png` ou lista hex) + opcional `mascara_rampa` (PNG):
  - Com `mascara_rampa`: verifica que nenhuma cor reservada aparece fora da máscara (`vazamento_pixels == 0`).
  - Sem `mascara_rampa`: verifica que nenhuma cor reservada aparece na imagem (ideal para auditar peças fixas que não podem usar cores de `pele`/`cabelo`/time).

## Mudanças propostas (pendentes de aprovação do dono)

### A. Texto proposto para `SKILL.md` (item 2 — orçamento empírico de cores)
Não aplicado ao `SKILL.md` até aprovação explícita (§9):
- Registrar na seção de paleta/checks a referência empírica dos 20 jogos: **peça modular isolada: 4–12 cores** (`checar_sprite` com `tipo="peca"`); **personagem completo estilizado: 20–40 cores**; **realista/hiper-realista: até a paleta mestre HD do guia de estilo**.

### B. Evolução do gerador neural (item 6 — Fase 2)
Dependente da avaliação do experimento `g08b` e decisão do dono sobre o próximo salto de dataset/canvas:
- Expandir síntese 3D para `96×96` ou `128×128` com **5 direções canônicas** (`s`, `sl`, `l`, `nl`, `n`, espelhando `so`/`o`/`no`), câmera inclinada (~30–35°), animações e pares `(corpo_base, overlay)` para futura flag `--base_camada` no `gerar_direcao` / `proximo_quadro`.

## Critério verificável

- `go test ./...` passa com testes unitários cobrindo:
  - `checar`: `tipo="peca"`, `sem_borda_cortada`, `permitir_alfa_sombra`, `camadas` (dimensão, furo na base, borda cortada, sheet alinhada), `normal_map` (alfa 1:1, Z > 0,5, norma, mapa chapado), `mascara` e `rampas_isoladas` (com e sem `mascara_rampa`);
  - `normalizar`: `compor` + `contorno_seletivo` aplicando contorno apenas na silhueta externa composta.
- CLI (`pixely checar`, `pixely normalizar`) e schema MCP (`internal/mcp/mcp.go`) expõem todas as opções novas sem quebrar nenhuma chamada existente.
