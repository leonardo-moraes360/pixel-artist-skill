# Proposta: binário único em Go (MCP) com crítico, revisor e gerador do pixely

Status: **ideia registrada, para depois** (2026-12-01). Prioridade atual: melhorar a skill, o discriminador (crítico e
revisor), o gerador e a integração dos três. Esta proposta não muda a skill. A mudança na seção de setup do `SKILL.md`
precisa de aprovação do dono (seção 9).

## Ideia do dono
- Um binário em Go distribui o gerador e o discriminador, com os modelos e scripts embutidos (`embed`), comprimidos e
  descomprimidos em memória conforme o uso.
- O binário é um **servidor MCP** (stdio) que o LLM chama.
- A skill pode ser distribuída pelo próprio MCP. A skill original diz ao LLM como baixar, configurar e usar o binário.

## Como rodar os modelos sem Python
Go não executa PyTorch. Opções, da recomendada para a pior:

| opção | como | prós | contras |
|---|---|---|---|
| **A. ONNX + ONNX Runtime** (recomendada) | exportar crítico e gerador para `.onnx`; `github.com/yalue/onnxruntime_go` | rápido na CPU (MLAS); gerador em alguns segundos por sprite (32 passos) | cgo; a biblioteca nativa (~20 MB por plataforma) precisa estar num arquivo para ser carregada |
| B. Go puro | implementar conv, atenção, layernorm em Go (ou gomlx/gorgonia) | sem cgo, compilação cruzada trivial | 5 a 20 vezes mais lento: DiT de 30 s a 2 min por sprite; serve só para o crítico |
| C. Python + Torch embutido | — | nada a portar | mais de 500 MB; inviável |

### "Descomprimir em memória"
- **Pesos `.onnx`**: o ONNX Runtime aceita o modelo como bytes (`CreateSessionFromArray`), então o modelo sai do
  embed, passa pelo zstd e vai direto para a sessão, sem disco.
- **Biblioteca nativa** (`libonnxruntime.so`, `.dylib`, `.dll`): o `dlopen` precisa de um caminho de arquivo.
  - Linux: `memfd_create` + `/proc/self/fd/N`, sem tocar o disco.
  - macOS e Windows: extrair uma vez para o diretório de cache do usuário, com o hash no nome, e conferir o SHA-256
    a cada carga.
- A compressão ganha pouco nos pesos (~10% com zstd). O ganho real vem de **fp16**, que corta pela metade. Medir a
  perda: as métricas de teste do crítico v0.5 e do gerador devem ficar iguais dentro de 0,005.

## Tamanho estimado
| componente | fp32 | fp16 |
|---|---|---|
| crítico v0.5 (5,29M parâmetros) | ~21 MB | ~11 MB |
| gerador g02 (10M) | ~40 MB | ~20 MB |
| ONNX Runtime (CPU) | ~20 MB | — |
| gosto (DINOv2-small, 22M) | ~88 MB | ~45 MB (**opcional**, download à parte) |

Binário de ~60 a 80 MB por plataforma, sem o modelo de gosto.

## Scripts a portar para Go
Numpy simples, vale portar em vez de embutir Python:
- `pixely/predict.py`: `native_scale`, pré-processamento, decodificação do mapa de defeitos.
- `pixely/revisor.py`: as 3 camadas (hipóteses do mapa, correções contrafactuais, checagens de invariância). Os
  contrafactuais chamam o crítico várias vezes. Fazer em lote numa sessão só.
- `gerador/amostrar.py` (`preparar`) e `gerador/modelo.py` (`gerar` com Euler, `para_rgba` com encaixe na paleta).
- `plugins/pixel-artist/skills/pixel-artist/tools/textura.py`.
- Testes de paridade: para um conjunto fixo de PNGs, a saída do Go precisa bater com a do Python (mapa do crítico com
  diferença máxima < 1e-3; gerador com a mesma semente dá o mesmo PNG, ou pelo menos ≥ 99% dos pixels iguais).

## Ferramentas do MCP
| ferramenta | entrada | saída |
|---|---|---|
| `revisar_sprite` | PNG (caminho ou base64), realismo | defeitos por classe, mapa, hipóteses confirmadas pelo revisor |
| `gerar_direcao` | PNG, direção de origem, direção-alvo, sementes | PNGs na paleta da entrada |
| `proximo_quadro` | PNG, direção, sementes | PNGs |
| `encaixar_paleta` | PNG, paleta | PNG |
| `textura` | parâmetros do `textura.py` | PNG |
| `licencas` | — | `ATRIBUICOES.md` e model card embutidos |

Entrada por caminho local é preferível ao base64, porque gasta menos tokens. Saída gravada ao lado da entrada, com o
caminho devolvido.

## Skill pelo MCP
- **A confirmar:** não está verificado se a versão atual da especificação do MCP distribui skills como recurso
  próprio. Ver a especificação vigente antes de decidir.
- O que funciona hoje: expor o `SKILL.md` e as referências como `resources` e o fluxo principal como `prompts`.
- A skill instalada continua sendo a fonte da verdade. O MCP só entrega uma cópia da mesma versão, que precisa
  coincidir com a versão do binário.

## Distribuição e segurança
- Release no GitHub com um binário por plataforma (linux-amd64/arm64, darwin-arm64/amd64, windows-amd64), gerado por
  goreleaser + `zig cc` (por causa do cgo), com `SHA256SUMS` assinado.
- A skill manda baixar a versão fixada, **conferir o SHA-256 antes de executar** e registrar o MCP. Nunca `curl | sh`.
- O binário roda sem rede. Não faz telemetria nem baixa nada sozinho. O modelo de gosto opcional é um download
  explícito, com checksum.

## Licença
Os pesos foram treinados com dados CC BY-SA, GPL e outros (ver `pixely/data*/ATRIBUICOES.md`). O binário leva o
`ATRIBUICOES.md`, o `MODEL_CARD.md` e as licenças embutidos, acessíveis pela ferramenta `licencas` e por
`pixely licencas`. O código do binário segue a licença do repositório.

## Ordem sugerida (quando for retomada)
1. Exportar crítico e gerador para ONNX e conferir a paridade com PyTorch (métricas de teste iguais) em fp32 e fp16.
2. Esqueleto do MCP em Go com uma ferramenta (`revisar_sprite`), só para Linux.
3. Portar o revisor, o gerador e o `textura`, com testes de paridade.
4. Release multiplataforma com checksums.
5. Proposta de mudança no setup da skill (aprovação do dono).

Pré-condição prática: o gerador só passa a valer no binário quando generalizar fora do LPC (depende do dataset v6).
Antes disso, o binário entregaria o crítico e o revisor.
