# Proposta (aprovada): pixel art e pseudo pixel art sintéticas geradas por IA nos datasets

**Status:** decisão do dono em 2026-12-03. As salvaguardas abaixo são a proposta de aplicação e podem ser ajustadas
pelo dono.

## Problema
O gerador do pixely está preso em ~0,40 de acerto nos personagens detalhados. Os ajustes de treino g06c a g06h não
mudaram esse patamar ([docs/resultados/gerador.md](../resultados/gerador.md), seção g06), e a alavanca é dado. Duas
rodadas de prospecção com 7 agentes (2026-12-03) mostraram que as fontes abertas com acesso automático estão
esgotadas: a meta do bloco A (1.500 personagens multi-direção com altura ≥ 48) foi de 681 para 707 no
[dataset v7](../../datasets/v7/FONTES_V7.md), e o resto exigiria download manual em volume que não é viável.

## Decisão
1. O **dataset v7** é o baseline publicado **sem nenhuma imagem gerada por IA** (Release `dataset-v7`), e o g06b é o
   baseline do gerador. Os modelos treinados depois se comparam com eles.
2. A partir do v8, os datasets aceitam **pixel art e pseudo pixel art detalhadas sintéticas geradas por IA**.

## Salvaguardas propostas
- **Marcação:** todo item de IA sai com `sintetico=1` e `origem_sintetica=ia:<modelo>@<versão>`, com o prompt e a
  semente no `extra`. A síntese por render 3D continua `origem_sintetica=render3d:...`.
- **Modelo e licença:** só modelos cuja licença permite usar as saídas para treinar outro modelo, registrados por
  item (por exemplo FLUX.1-schnell, Apache-2.0; SDXL e SD 1.5, OpenRAIL). Licença de saída `CC0-1.0` quando o modelo
  não reivindica direitos sobre ela; senão, a licença que o modelo der.
- **Prompts:** nada de personagem, marca ou franquia protegida, nem "no estilo de" artista vivo. As imagens de
  referência só podem vir dos datasets com licença aberta.
- **Pseudo pixel art:** toda saída de difusão passa por `tools/normalizar.py`, para voltar à grade real, e pela
  quantização de paleta antes de entrar. O que não tiver grade detectável sai.
- **Filtro:** o crítico e o revisor do pixely rodam em cada item; saem os com defeito confirmado e os de nota baixa.
- **Avaliação honesta:** validação e teste continuam **só com dado real** (os splits do v7). O sintético de IA entra
  só no treino, com a fração no sampler medida e reportada, como no g05.
- **Separação:** um conjunto de IA por arquivo (`v8_ia_*`), para dar para ligar, desligar e pesar no sampler, e para
  retreinar sem ele se a decisão for revista.

## O que muda nos documentos
- `CONTRIBUTING.md`, seção Datasets: a regra "nada gerado por IA" passa a valer só até o v7.
- Memória do projeto: a regra "sintético só por render 3D; IA fora" é substituída por esta.
- `SKILL.md`: nada muda (a skill segue sem usar IA de imagem no desenho).

## Critério verificável
- `checar_licencas.py` aceita `sintetico=1` com `origem_sintetica=ia:*` e licença de saída permitida.
- Nenhum item de IA nos splits de validação e teste.
- O primeiro gerador treinado com IA é comparado com o g06b na mesma validação real do v7.
