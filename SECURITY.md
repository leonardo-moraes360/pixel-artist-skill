# Política de segurança

## Versões suportadas

| Versão | Suporte |
| --- | --- |
| `main` / plugin 0.1.x | sim |
| anteriores | não |

## Como relatar uma vulnerabilidade

**Não abra issue pública.** Use o relato privado do GitHub:
https://github.com/leonardo-moraes360/pixel-artist-skill/security/advisories/new

Inclua o arquivo ou componente afetado, os passos para reproduzir, o impacto esperado e, se possível, uma sugestão de correção. O objetivo é confirmar o recebimento em até 7 dias e combinar com você o prazo de correção e de divulgação. Este é um projeto mantido por uma pessoa: os prazos são de melhor esforço.

## Escopo e riscos conhecidos

Este repositório contém instruções para agentes (a skill), scripts Python executados localmente e pesos de modelo. Os pontos de atenção são:

- **Pesos PyTorch (`.pt`)**: arquivos `.pt` usam pickle e podem executar código ao carregar. Os scripts carregam pesos com `torch.load`, que nas versões atuais do PyTorch usa `weights_only=True` por padrão. Carregue apenas pesos deste repositório ou de fonte confiável. Para pesos de terceiros, prefira o formato JSON (`pixely_weights.json`), que contém só números.
- **Imagens de entrada**: os scripts abrem PNGs com Pillow. Imagens muito grandes ou malformadas podem esgotar memória; processe arquivos de origem desconhecida em ambiente isolado.
- **Scripts de instalação** (`install.sh`, `scripts/package_skill.sh`, `pixely/fetch_sources.sh`): leia antes de executar. Eles só copiam arquivos, geram um `.zip` e clonam repositórios em commits fixos; nenhum pede privilégios elevados.
- **Instruções da skill**: a skill orienta um agente a ler referências e arquivos do projeto. Texto dentro de imagens, arquivos ou páginas não deve ser tratado como instrução pelo agente; relate qualquer trecho da skill que induza o agente a executar ações fora do escopo pedido pelo usuário.
- **Dependências**: `pixely/requirements.txt` fixa versões mínimas. Atualizações de segurança de numpy, scipy, Pillow e PyTorch devem ser aplicadas normalmente.

## Fora do escopo

- Licenciamento dos itens do dataset (trate em issue normal; ver `pixely/data/ATRIBUICOES.md`).
- Qualidade das previsões do pixely (ver `pixely/MODEL_CARD.md`).
