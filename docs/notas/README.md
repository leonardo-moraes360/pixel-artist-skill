# Notas

Notas do vault Obsidian (decisões, achados, resumos de sessão). Use links Markdown relativos para os arquivos do repositório citados. Veja a seção "Grafo (graphify) e vault Obsidian" em [AGENTS.md](../../AGENTS.md).

Mapa gerado do projeto: `graphify-out/GRAPH_REPORT.md` e `graphify-out/obsidian/` (locais, regenerados pelo graphify).

## Índice

- [2026-12-02: avaliação de trocar 100% da stack por Go](2026-12-02-avaliacao-stack-go.md): não migrar; treino e export ficam em Python
- [2026-12-02: GPU grátis e GPU alugada para o treino](2026-12-02-gpu-nuvem.md): GPU grátis não serve como base; gerador na nuvem (5090 no Vast/RunPod, ~US$ 2 por rodada), crítico local ou com ≥ 28 vCPUs
- [2026-12-03: literatura sobre detalhe fino em pixel art gerada por IA](2026-12-03-literatura-detalhe-pixel-art.md): fluxo deslocado, imputação multi-vista, Gumbel-softmax e quantização discreta para o gerador
- [2026-12-05: complemento dos datasets `v7s`, `v7_pares`, `v8_ia` e `v7_critico`](2026-12-05-complemento-datasets-v7-v7s-ia.md): síntese 3D Fase 2 (8 direções + normal maps), pacotes 96/128 px, OKLab e base unificada do crítico v0.6
- [2026-12-06: animação completa de pixel art — Pixel Engine e 14 fontes adicionais](2026-12-06-animacao-pixel-art-pixelengine-e-literatura.md): análise de `pixelengine.ai/#how-to`, 5 plataformas, 6 artigos de animação/keyframes e arquiteturas pixel-space sem VAE (U-JiT, PixelFlow, PixelDiT)
- [2026-12-06: como funciona a animação moderna de pixel art (guia para o Paprika)](2026-12-06-como-funciona-animacao-pixel-art-guia-paprika.md): explicação técnica ponta a ponta + diagnóstico das ferramentas atuais do Paprika e roadmap em 3 camadas (determinístico, híbrido e motor leve)
- [2026-12-07: fila de treino — Crítico v0.6 e Gerador v2 (128×128, 8 dirs + *keyframes*)](2026-12-07-fila-treino-critico-v06-e-gerador-v2.md): Crítico v0.6 concluído em `v7_critico` (F1 macro 0,689, 4 níveis nativos, 0 `Other`), `gerador.go` liberado para 96/128 + 8 direções + *keyframes* (paridade 1,0000), `g10b` e `g11b --subpixel` concluídos e Release `pixely-v0.10` publicada
- [2026-12-07: decisões sobre pendências secundárias](2026-12-07-decisoes-pendencias-secundarias.md): `lote_400` aprovado e fechado (830 votos, consistência humana 85%/100% ±1, DINOv2 AUC ponderada 0,741), `PEDIDOS_PERMISSAO.md` descartado, DINOv2 mantido opcional fora do binário e plano do Paprika encerrado por hora
