# Triagem dos atritos do primeiro uso do pixely v0.2.0

Status: aplicada (`v0.2.1`: itens 1 doc, 2, 4, 7, 8, G2, G5, G6, G7, G10, G11; `v0.3.0` + skill `0.17.0`: itens 3, 5, 6, 9, 10, 11, G8 e G9; só G3 no treino fica para a próxima rodada do gerador).

## Origem

Quatro relatórios do mesmo uso, em 2026-12-02: um goblin de 96×144, de frente, desenhado a partir de referência, com
o plugin `pixel-artist@pixel-artist-skill` e o binário `pixely` v0.2.0 (linux/amd64, SHA256 conferido). O revisor
deu `limpo_antes` 0.403, categoria `animal` e nenhum defeito. Os três primeiros se sobrepõem e viram uma lista
única de 11 itens. O quarto testa o `pixely gerar` nas outras vistas do goblin, reduzido a 54×64, e vira a seção
"Gerador" (G1 a G11). A seção (b) do terceiro relatório trata do Paprika, que é outro projeto: ela só aparece listada no
fim, sem triagem.

Base conferida: `main` em `08baa250` e a tag `v0.2.0` (`59a207ff`). Não há diferença em `cmd/` e `internal/` entre as
duas, então o que vale para o código da `main` vale para o binário usado.

## Resumo

| # | atrito | procede? | classe | ação proposta | depende de aprovação da skill? |
|---|---|---|---|---|---|
| 1 | `gerar` só aceita até 64×64 | sim | documentação + binário | documentar já; tamanho maior depende de outro gerador | sim, para a linha no `SKILL.md` |
| 2 | `revisar` dá nota sem explicação, categoria errada e modo instável | em parte | binário + documentação | probabilidades no JSON, `limpo` explicado no README e na ajuda | não |
| 3 | os checks da §8 não existem no binário | sim | binário | `pixely checar` com saída JSON | sim, para a skill passar a chamá-lo |
| 4 | vocabulário de modos diverge | quase não | documentação | ajuda e enum do MCP com a grafia da skill | não |
| 5 | duas cópias da skill carregadas | sim | release (instalação) | `install.sh` detectar o plugin; README com um caminho só | não |
| 6 | plugin sem binário e MCP que não sobe em silêncio | sim | skill + plugin | checar `pixely versao` no início; hook do plugin que avisa | sim |
| 7 | releases confusas (a v0.0.2 não existe) | sim | release | títulos distintos para binário e modelos; versão atual no README | não |
| 8 | `gerar --saida` é pasta | sim | binário (bug de UX) | aceitar arquivo `.png` com uma semente | não |
| 9 | pouca orientação sobre referência protegida | sim | skill | exemplos do que manter e do que tirar | sim |
| 10 | `bones` e `skill-feedback.jsonl` fora de um repositório de arte | sim | skill | marcar como opcionais e dar um caminho padrão | sim |
| 11 | calibrar o revisor com as referências do projeto (`--ref`) | sim, como pedido novo | binário (pesquisa) | proposta à parte, depois do item 2 | não |

## Itens

### 1. `gerar` limitado a 64×64

- **Procede.** O canvas do gerador é fixo: `Lado = 64` em `internal/engine/gerador/gerador.go:27`, e `Preparar`
  recusa o sprite maior depois de desfazer a escala inteira (`gerador.go:145`). O modelo foi treinado nesse canvas,
  então não é uma validação a remover.
- O limite só aparece na descrição da ferramenta MCP `gerar_direcao` (`internal/mcp/mcp.go:237`). O README, a ajuda
  da CLI (`cmd/pixely/main.go:32`) e a §10 do `SKILL.md` não falam dele.
- **Ação curta (documentação):** citar "até 64×64 em escala nativa" no README, no texto de uso da CLI e na §10 da
  skill. A mudança na skill pede aprovação.
- **Médio prazo (binário/treino):** um gerador para 96 a 144 células depende de dados nessa escala. A proposta de
  [síntese 3D em 96 a 128 células](2026-12-01-sintese-3d-96-128.md) e o treino g06 vão nessa direção, mas o g06 ainda
  é 64×64. Fatiar o sprite em partes não é recomendado: o gerador vê a figura inteira para virar a direção.

### 2. `revisar`: nota, categoria e modo

O que procede:
- **A nota não explica nada.** `limpo` é `média(prod(1 − p))` sobre os 12 defeitos (`docs/desenvolvimento/binario.md:56`).
  A skill já diz que ele não é nota de qualidade (`SKILL.md` §8, linhas 301 e 305) e o `tools/README.md` também, mas
  o README e a ajuda do binário não. Por isso a leitura "0.265 no herói, 0.514 no ferreiro" parece contraditória.
- **`defeitos: []` não diz nada.** Só vira hipótese o defeito com `p ≥ 0,35` (`LimiarHipotese`,
  `internal/engine/revisor/revisor.go:13`). Abaixo disso o JSON não mostra probabilidade nem região.
- **A categoria sai sem confiança.** É um argmax (`internal/engine/revisor/pixely.go:239`). O modelo tem acurácia 0,757
  e F1 macro 0,518 (`treino/MODEL_CARD.md:86`). Hipótese, não medida: para caber em 64×64, `FitCanvas` amostra o
  sprite de 96×144 de 3 em 3 pixels (`internal/engine/imagem/imagem.go:216`), e o goblin vira 32×48 com aliasing; isso
  pode explicar o "animal".
- **O modo oscila por construção.** A cabeça `modo` só tem `chibi`, `realista` e `hiper_realista`
  (`treino/pixely/critico/train.py:31`), sem `estilizado`, e 78% dos dados são `realista`
  (`treino/MODEL_CARD.md:264`). Um jogo em estilo intermediário cai em qualquer um dos três.

O que não procede: a categoria e o modo não mudam a revisão. São só informativos (`revisor.go:343-358`), então um
`--categoria` manual não mudaria o resultado.

Ação proposta (binário + documentação, sem mudar modelo):
1. No JSON, acrescentar `probabilidades` (P de cada defeito) e, para os 3 maiores abaixo do limiar, a caixa da região
   do mapa. Isso responde "o que puxa a nota para baixo" sem afirmar defeito.
2. Devolver `categoria` e `modo` com a probabilidade (top 3) e renomear `modo` para `modo_detectado`, deixando claro
   que não é o `realismo` pedido.
3. Explicar `limpo` no README e na ajuda: faixa 0 a 1, mede higiene e não qualidade, e não serve para comparar sprites
   de estilos diferentes.

### 3. Os checks da §8 não existem no binário

- **Procede.** A §8 pede silhueta sem buracos, valor entre materiais, cantos em L, paleta mestre, alfa binário,
  marcos de proporção e o painel cor / silhueta / cinza. Em `plugins/pixel-artist/skills/pixel-artist/tools/` há
  `regioes.py`, `planos.py` e `volume.py`, mas nenhum script cobre buracos, cantos em L, paleta, alfa, proporção ou o
  painel. Cada agente escreve os seus.
- O relatório mostra o custo: 59 px cercados no goblin contra 20 a 28 nos v6, sem saber qual parte é espaço negativo
  intencional (a §8 já define: fechamento de raio 2 e vão ≥ 3 px).
- **Ação (binário):** `pixely checar sprite.png [--paleta x.gpl] [--ref outro.png] [--painel p.png]`, em Go, com
  saída JSON (buracos com e sem o vão intencional, cantos em L, cores fora da paleta, pixels de alfa parcial, pixels
  isolados, razão contra a referência) e o painel. Também como ferramenta MCP `checar_sprite`. A proporção pelo cânone
  precisa dos marcos e fica para uma segunda etapa.
- A skill passa a chamá-lo na §8 item 4: mudança na skill, com aprovação.

### 4. Vocabulário de modos

- **Quase não procede.** O binário aceita `hiper-realista`: `validarRealismo` troca hífen por sublinhado desde a
  v0.2.0 (`internal/engine/engine.go:76`). E o `estilizado` está na skill do repositório desde a 0.8.0, de
  2026-11-29 (`SKILL.md:14`), no `plugin.json` e no `marketplace.json`.
- A cópia que os relatórios descrevem sem `estilizado` é mais antiga que a 0.8.0 (ver item 5).
- O que procede: a ajuda da CLI (`cmd/pixely/main.go:67`) e o enum do MCP (`mcp.go:230`) só mostram `hiper_realista`,
  e o campo `modo` da saída usa um vocabulário de 3 valores (item 2).
- **Ação (documentação):** ajuda e enum com a grafia da skill (`hiper-realista`), mantendo o sublinhado como
  sinônimo. Um `pixely modos --json` é dispensável: a lista já é única em `engine.Realismos`.

### 5. Duas cópias da skill

- **Procede.** O `install.sh` copia para `~/.claude/skills` sem olhar se o plugin está instalado, e o README oferece os
  dois caminhos sem avisar que não devem coexistir.
- A cópia sem `estilizado` é anterior à skill 0.8.0. Plugin instalado pelo marketplace não se atualiza sozinho; uma
  cópia antiga também pode vir de um zip enviado ao claude.ai (há uma assim na conta, com a descrição "modo chibi,
  realista ou hiper-realista").
- **Ação (instalação):** o `install.sh` avisa e para quando encontra o plugin `pixel-artist` instalado (com
  `--forcar` para seguir), e o README diz "escolha um: plugin ou cópia manual", com o comando para remover a cópia
  manual e o comando `claude plugin update` para atualizar o plugin.

### 6. Plugin sem binário; MCP que falha em silêncio

- **Procede.** O `.mcp.json` do plugin chama `pixely` pelo PATH. Sem o binário, o MCP não sobe e nada avisa. A skill
  não confere o binário em nenhum passo. O README já pede para reiniciar a sessão (passo 4 do prompt de instalação),
  mas só no prompt, não na instalação manual.
- **Ação (skill, com aprovação):** no início da §8, rodar `pixely versao`. Se faltar, mostrar o comando de instalação e
  seguir sem o revisor, declarando isso.
- **Ação (plugin):** um hook `SessionStart` no plugin que só verifica `command -v pixely` e imprime o comando de
  instalação. Não recomendo que o hook baixe o binário: seria um download executável sem a conferência do SHA256 pelo
  usuário.
- **README:** "reinicie a sessão" também na instalação manual.

### 7. Releases

- **Procede.** A v0.0.2 nunca existiu: as tags do binário são `v0.1.0` e `v0.2.0`. A marca "Latest" está certa (a API
  devolve `v0.2.0`, e as Releases de modelos e datasets saem com `--latest=false`, `docs/desenvolvimento/release.md:50`).
- O problema é o título: o binário sai como "pixely v0.2.0" (`.github/workflows/release.yml:59`), e os modelos como
  "pixely v0.6 (modelos)", "pixely v0.5", "pixely v0.4". A skill ainda chama o crítico de "pixely v0.5" (§8 e §10).
  Três numerações diferentes usam o mesmo nome.
- **Ação (release):** títulos "pixely v0.2.0 (binário)" e "modelos pixely-v0.6" (editar título é reversível; não
  renomear tags, que quebram links e o `MANIFESTO`), e no README um link para `releases/latest` com a versão atual. Na
  skill, trocar "pixely v0.5" por "crítico v0.5" vai junto com o item 6.

### 8. `gerar --saida` é pasta

- **Procede, e o efeito é pior que um erro.** `Gerar` chama `os.MkdirAll(q.Saida)` (`internal/engine/engine.go:195`):
  `--saida gen.png` cria uma pasta chamada `gen.png` e grava `gen.png/<nome>_<para>_s0.png` dentro dela.
- **Ação (binário):** se `--saida` termina em `.png` e há uma semente, gravar nesse arquivo; com mais sementes,
  recusar com erro claro. Acrescentar um teste em `engine`.

### 9. Referência protegida

- **Procede.** A §4 (`SKILL.md:178`) separa o generalizável do específico e diz para não reproduzir, sem exemplos.
- **Ação (skill, com aprovação):** um parágrafo com o que é vocabulário do gênero (proporção, tipo de equipamento,
  paleta, luz, traços genéricos da criatura) e o que é assinatura da obra (elemento narrativo único, como a aranha no
  barbante, composição e pose idênticas, marcas, logotipos), e um check: a silhueta do resultado não pode coincidir
  com a da referência.

### 10. `bones` e `skill-feedback.jsonl` fora de um repositório de arte

- **Procede.** A §8 item 2 exige a camada `bones` visível, e a §9 item 1 exige o registro em
  `docs/arte/skill-feedback.jsonl` "ou no caminho que o projeto definir", sem dizer o que fazer quando não há projeto.
- **Ação (skill, com aprovação):** `bones` obrigatória só em personagem que vai ser animado ou em set de direções; o
  log vai para `~/.local/share/pixel-artist/feedback.jsonl` quando não há repositório de arte, e o agente avisa onde
  gravou.

### 11. Calibrar o revisor com as referências do projeto

- Pedido novo (`--ref pasta/`): comparar as probabilidades do sprite com as dos sprites aprovados do projeto, em vez
  de valores absolutos. A §8 já manda ler o crítico de forma relativa à referência; hoje o agente faz isso à mão.
- **Ação:** proposta à parte, depois do item 2, porque depende das probabilidades no JSON.

## Gerador (quarto relatório)

O teste: a frente do goblin reduzida de 88×104 para 54×64 por vizinho mais próximo, `gerar --sementes 4` para
direita, costas e esquerda, com 8, 16 e 32 passos, uma entrada de 48 px e o caso de identidade (`--para frente`).
Conclusão do relatório: as vistas saem inutilizáveis sem redesenho.

Contexto que o código e os resultados confirmam: o g04 (gerador do binário) acerta 0,73 da cor ao trocar a direção
nos compostos LPC/Eliza e só 0,397 nos personagens detalhados (`docs/resultados/gerador.md`, tabela do g03/g04). O
canvas 64 foi decisão do dono: 93% dos personagens do bloco A do v6 cabem nele. O goblin é exatamente o caso
"detalhado e fora do LPC", então a qualidade baixa é esperada. O que a triagem separa é o que dá para melhorar no
binário sem treinar outro modelo.

| # | atrito | procede? | classe | ação proposta |
|---|---|---|---|---|
| G1 | o limite de 64×64 obriga a reduzir o sprite | sim | modelo | igual ao item 1; documentar que reduzir pixel art para caber destrói contorno e olhos antes do gerador |
| G2 | a saída sai recortada, com tamanho variável e sem o pivô | sim | binário (bug de UX) | devolver no canvas e na posição da entrada; `--recortar` opcional; caixa no JSON |
| G3 | o personagem encolhe (64 px viram 58 a 61) | sim, causa não medida | modelo + binário | medir a razão de altura na validação; reportar a altura no JSON |
| G4 | qualidade muito baixa fora do LPC | sim, esperado | modelo + documentação | README com os números do g04 nos detalhados; aviso no JSON quando a entrada está fora da faixa de treino |
| G5 | mais passos não melhoram | sim, esperado | documentação | dizer na ajuda que 8 é o padrão medido e que 16 ou 32 não melhoram |
| G6 | entrada menor fica pior | sim | documentação | documentar a faixa de altura de 48 a 62 px |
| G7 | `--de frente --para frente` não devolve a frente | sim, por construção | binário | recusar `--de` igual a `--para` com erro claro |
| G8 | esquerda não é espelho da direita | sim | binário + skill | `--espelhar`: gera uma lateral e espelha a outra |
| G9 | não há como escolher a melhor semente | sim | binário | rodar o crítico em cada semente e ordenar no JSON |
| G10 | o JSON só traz os arquivos | sim | binário | `tamanho`, `caixa`, `cores`, `segundos` por arquivo |
| G11 | nome fixo e sobrescrita sem aviso | sim | binário | `--prefixo`; junto do item 8 (`--saida`) |

### G1. Limite de 64×64

- Mesmo achado do item 1. O dado novo é o custo: reduzir 88×104 para 54×64 perde o contorno, os olhos e os dentes
  antes de o gerador entrar, e nenhum método de redução (vizinho mais próximo, moda por bloco) salvou isso.
- O treino só usa personagens com altura de 48 ou mais (bloco A). A saída não volta para 96×144 sem redesenho.
- **Ação:** documentar no README e na skill que o `gerar` não serve para sprites acima de 64 px, em vez de sugerir a
  redução. O canvas maior depende do gerador treinado em 96 a 128 (síntese 3D).

### G2. Saída recortada e sem pivô

- **Procede.** `Gerador.Gerar` recorta a saída pela caixa do alfa (`internal/engine/gerador/gerador.go:277-279`).
  Antes, `Preparar` já tinha posto o sprite num canvas de 64×64 com os pés em y = 62 e x centralizado
  (`gerador.go:125-158`). Por isso cada semente sai com um tamanho e o `import_sprite` do Paprika recusou os quadros.
- **Ação (binário):** desfazer o deslocamento de `Preparar` e devolver a saída no tamanho e na posição da entrada,
  com os pés na mesma linha. Manter o recorte como opção `--recortar`. Informar no JSON a caixa de cada saída.
  Acrescentar um teste: a saída tem o tamanho da entrada.

### G3. O personagem encolhe

- **Procede, causa não medida.** A validação do gerador mede IoU da silhueta (0,89 a 0,98) e acerto de cor, não a
  razão de altura. Hipótese: o modelo aprende a altura média dos alvos do treino, e personagens de 64 px estão no
  topo da faixa.
- **Ação:** acrescentar a razão de altura (saída/entrada) à validação do gerador (`treinar.py`) e ao JSON do `gerar`.
  Só depois decidir se vale corrigir no treino.

### G4. Qualidade fora do LPC

- **Procede e é esperado.** O README já diz "experimental, fraco fora do LPC", mas não dá números. Nos detalhados, o
  g04 acerta 0,397 da cor ao trocar a direção, contra 0,157 de copiar a origem.
- **Ação (documentação):** README e §10 da skill com esses números e a recomendação do relatório: no estilo
  detalhado, usar o `gerar` só como esboço de volume da vista de costas e desenhar as vistas à mão.
- **Ação (binário):** um campo `aviso` no JSON quando a entrada está fora da faixa de treino: altura abaixo de 48,
  mais de 64 cores, ou categoria diferente de personagem. Uma métrica de confiança de verdade precisa de calibração e
  fica para depois.

### G5. Mais passos não melhoram

- **Procede e já foi medido.** O padrão de 8 vem de `docs/resultados/integracao.md`: 8 passos dão o mesmo acerto que
  32 e são 4× mais rápidos; abaixo de 4 a saída perde cor (`gerador.go:29`). A ajuda da CLI não diz isso.
- **Ação (documentação):** ajuda e README: "8 é o padrão medido; mais passos não melhoram". Manter a opção, que serve
  para medir.

### G6. Entrada menor fica pior

- **Procede.** O treino só tem personagens com altura de 48 ou mais, e o 48 px do relatório está na borda inferior.
- **Ação (documentação):** faixa de uso de 48 a 62 px de altura em escala nativa.

### G7. Identidade

- **Procede, mas não mostra o que o relatório conclui.** O treino nunca sorteia a mesma direção: `rng.choice(4, 2,
  replace=False)` e `d != e` em `treino/pixely/gerador/treinar.py:45` e `:112`. Pedir `frente → frente` está fora da
  distribuição de treino, então o resultado não prova que o modelo não preserva a aparência; a falta de fidelidade
  nos detalhados já aparece no G4.
- **Ação (binário):** recusar `--de` igual a `--para` com uma mensagem clara. Não serve como teste de regressão.

### G8. Esquerda e direita

- **Procede.** O g04 ganha do espelho nos pares esquerda ↔ direita da validação (0,685 contra 0,578 nos detalhados),
  porque os artistas não desenham as laterais como espelho exato. Num design quase simétrico, o espelho é melhor, e a
  skill já diz que `left` pode ser espelho de `right` (§1, Tipo).
- **Ação (binário):** `--espelhar`: com `--para esquerda` ou `direita`, devolve também a lateral oposta espelhada.

### G9. Escolher a semente

- **Procede.** O JSON traz só os arquivos. O binário já tem o crítico carregado.
- **Ação (binário):** com mais de uma semente, rodar o crítico em cada saída e devolver as sementes ordenadas, com os
  defeitos de cada uma, os pixels soltos fora do corpo e a razão de altura (G3). Escolher a semente continua sendo
  decisão do agente.

### G10. JSON do `gerar`

- **Procede.** `RespostaGeracao` só tem `arquivos` e `cache` (`internal/engine/engine.go:149`).
- **Ação (binário):** por arquivo, `tamanho`, `caixa` em relação ao canvas da entrada, `cores` e `semente`; no total,
  `segundos`.

### G11. Nome fixo e sobrescrita

- **Procede.** O nome é `<entrada>_<para>_s<n>.png` (`engine.go:179`), e um novo run sobrescreve o anterior sem aviso.
- **Ação (binário):** `--prefixo`, e aviso no JSON quando um arquivo já existia. Entra no mesmo PR do item 8.

## Ordem sugerida

1. Um PR de binário e documentação, sem tocar na skill: itens 2 (JSON e README), 4, 7 (README e workflow), 8 e a parte
   de documentação do 1, mais G2, G5, G6, G7, G10 e G11. Sai como `v0.2.1`. O G2 é o mais urgente do gerador,
   porque quebra a importação dos quadros em qualquer editor.
2. Um PR de instalação: item 5 e o hook do item 6.
3. Uma proposta de skill, para aprovação: itens 1 e G1 (linha da §10 sobre o limite), 6, 9, 10, G4 e a troca de
   "pixely v0.5" do item 7.
4. `pixely checar` (item 3) e a ordenação de sementes (G9) como trabalho próprio, porque os dois usam os mesmos checks.
5. `--espelhar` (G8) e o aviso de fora da faixa (G4) num PR pequeno depois do 1.
6. Treino: a razão de altura na validação (G3), junto com a próxima rodada do gerador.

## Fora desta triagem: seção (b), Paprika

Listados só para registro; pertencem ao projeto do Paprika.

1. O Paprika não está registrado como MCP; foi usado por HTTP com o `Mcp-Session-Id` à mão.
2. `create_sprite` não aceita `.gpl`.
3. No modo indexed, a cor *i* da `.gpl` vira o índice *i+1* (o 0 é transparente).
4. `paint_pixels` em 4 camadas funcionou de primeira (positivo).
5. Não há ferramenta para separar ou mesclar camadas.
6. Não há paleta compartilhada entre sprites nem `.gpl` exportável.
7. `render_screenshot` amplia sem suavizar (positivo).
8. `create_page {ensure:true}` evita página duplicada (positivo).
