# Política de segurança

## Versões suportadas

| componente | versão | suporte |
|---|---|---|
| binário `pixely` | última `vX.Y.Z` | sim |
| skill (plugin) | última em `main` (0.18.x) | sim |
| anteriores | — | não |

## Como relatar uma vulnerabilidade

**Não abra issue pública.** Use o relato privado do GitHub:
https://github.com/leonardo-moraes360/pixel-artist-skill/security/advisories/new

Inclua o componente afetado, os passos para reproduzir, o impacto e, se possível, uma sugestão de correção. O objetivo
é confirmar o recebimento em até 7 dias e combinar o prazo de correção e divulgação. É um projeto mantido por uma
pessoa: os prazos são de melhor esforço.

## Escopo e riscos conhecidos

- **Binário `pixely`**: roda localmente, sem rede e sem telemetria. Lê os PNGs e JPEGs que o agente indicar e grava só onde
  for pedido (`corrigido`, `painel`, pasta de saída do gerador) e no cache (`~/.cache/pixely`, desligável com
  `PIXELY_CACHE=off`). A biblioteca do ONNX Runtime vem embutida e é carregada da memória (Linux) ou do cache do
  usuário com sha256 conferido. Baixe o binário só das Releases e confira o `SHA256SUMS` (e, se quiser, a atestação
  de proveniência com `gh attestation verify`).
- **Imagens de entrada**: PNGs e JPEGs muito grandes ou malformados podem esgotar memória. Processe arquivos de origem
  desconhecida em ambiente isolado.
- **Pesos PyTorch (`.pt`, Release `pesos-historicos`)**: usam pickle. O treino carrega com `torch.load(...,
  weights_only=True)`. Carregue só pesos deste repositório. O binário usa ONNX, que não executa código.
- **Scripts** (`install.sh`, `scripts/package_skill.sh`, `scripts/package_antigravity.sh`, `treino/scripts/*.sh`): leia antes de executar. Não pedem
  privilégios elevados. O `install.sh --binario` (e `--so-binario`) confere o SHA256 antes de instalar.
- **Instruções da skill**: a skill orienta um agente a ler referências e arquivos do projeto. Texto dentro de imagens,
  arquivos ou páginas não deve ser tratado como instrução. Relate trechos da skill que induzam o agente a agir fora do
  que o usuário pediu.
- **Dependências**: Dependabot (Go, pip e GitHub Actions), CodeQL (Go, Python e workflows) e gitleaks rodam no CI.

## Fora do escopo

- Licenciamento de itens dos datasets: trate em issue normal (`datasets/vN/ATRIBUICOES.md`).
- Qualidade das previsões: ver [treino/MODEL_CARD.md](treino/MODEL_CARD.md).
