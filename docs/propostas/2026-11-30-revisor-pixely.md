# Proposta (aprovada e aplicada): a skill passa a usar o revisor do pixely v0.5

**Status:** aprovada pelo dono e aplicada em 2026-11-30 (plugin 0.13.0).
**Origem:** pixely v0.5 (`treino/MODEL_CARD.md`), revisor em 3 camadas (`pixely/pixely/revisor.py`) e voto cego do gosto
(`experiments/avaliacao/gosto/README.md`).

## Evidência
- O crítico do v0.5 detecta 12 defeitos ao mesmo tempo, condicionados ao realismo (F1 macro 0,680 no teste), e diz
  **onde** estão (mapa por pixel, mIoU 0,38). A §10 ainda cita o pixely v0.2 (6 defeitos, um por vez).
- O revisor confirma ou invalida cada suspeita por correção contrafactual: confirmou os defeitos injetados e invalidou um
  falso `rgb_float` em arte rica. Roda em CPU em 0,1–0,2 s por imagem.
- P(`limpo`) é inverso ao gosto do dono (ρ −0,71 no lote de seres vivos). Como nota, só atrapalha; como guarda de
  defeito localizado, funciona.
- O gosto só tem sinal com embedding DINOv2 (AUC ~0,69 fora da amostra), não com o pixely.

## Mudanças propostas
**92 (§10, ferramentas).** Trocar a linha do pixely por: "pixely v0.5 (Release `pixely-v0.5`, conferir o SHA256): use
`pixely/revisor.py <png> --realismo <nível>`. Ele devolve só defeitos **confirmados** por correção contrafactual ou
**estáveis**, cada um com a caixa da região, a evidência e a regra desta skill. Corrija os `confirmada` antes de entregar;
trate `apenas_modelo` como dica a conferir no zoom; ignore `invalidada` e `instavel`."

**93 (§8, fluxo da rodada, passo de verificação).** Rodar o revisor em cada asset antes da entrega e anexar o JSON ao
painel da rodada. Nunca use P(`limpo`) como nota de qualidade: ele mede higiene, e o dono prefere arte rica, que o
crítico lê como "menos limpa".

**94 (§10).** Opcional, quando houver o modelo de gosto (`experiments/avaliacao/gosto/`): usar o voto do `classificador:gosto_dino`
só como sinal de ordenação entre variantes de um mesmo lote, nunca como portão.

## Pendências antes de aplicar
- Publicar o Release `pixely-v0.5` com `revisor.py` dentro do pacote (hoje o zip do v0.4 traz só `predict.py`).
