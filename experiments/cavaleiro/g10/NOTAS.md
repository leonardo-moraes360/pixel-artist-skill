# Cavaleiro sob a árvore (g10)

## Parâmetros resolvidos

`modo=realista · detalhe=médio · res=média (cavaleiro 64 px em pé, cabeça 8 px; sentado ≈ 36 px) · tipo=2D side-view (cena) · paleta=mestre própria (57 cores, 55 usadas) · luz=alto à esquerda · cena 256×160`

## Suposições (o pedido não definia, sem guia de estilo no repositório)

- Modo, detalhamento e resolução: padrões da skill (`realista`, `médio`, `média`). Cena estática, então não há animação nem spritesheet.
- Formato da cena: 256×160 (16:10), vista lateral, com três planos: primeiro plano (campo florido de grama esmeralda, y ≥ ~130), plano do personagem (cavaleiro escorado no tronco, à esquerda) e fundo (caminho sinuoso até a vila no pé da colina, com o castelo no topo).
- "Segundo plano" foi lido como o plano do meio: o cavaleiro e a árvore ficam atrás do campo florido.
- Cavaleiro olha para a direita, na direção do castelo: costas no tronco, perna da frente com o joelho levantado e o braço apoiado nele, perna de trás estendida. Usa bacinete com viseira levantada (rosto visível), penacho vermelho, tabardo vermelho com cruz dourada, espada fincada no chão ao lado e escudo encostado no tronco. Esses acessórios foram adições minhas.
- Perspectiva atmosférica: fundo mais frio e menos saturado (colina azul-esverdeada, pedra lavanda), primeiro plano esmeralda saturado e flores quentes.
- Grade de tile não se aplica (ilustração única); não gerei normal map nem `.aseprite` com camada `bones`.

## Paleta mestre (57 cores)

ol=#1b1626 (contorno) · céu s0=#3f6fb6 s1=#5c8fd0 s2=#86b2e2 s3=#b6d4ee · nuvem c0=#dfeaf6 c1=#f4f8fc ·
colina hd=#345b60 h0=#4d7d78 h1=#6a9a86 h2=#8db69a · castelo kd=#3a3d55 k0=#5b6079 k1=#7f86a0 k2=#a9b0c6 ·
telhado r0=#8a4a4e r1=#b0665c · parede w0=#b9a88f w1=#d9ccb0 · campo m0=#3f8a55 m1=#5aa860 m2=#86c46a ·
esmeralda e0=#0c3f34 e1=#116b4c e2=#1a9563 e3=#35c07f e4=#7fe3a8 · caminho p0=#7a5a3e p1=#a37d55 p2=#c8a477 ·
casca/couro b0=#2e1e1f b1=#4b3027 b2=#6e4a33 b3=#96693f · folhas l0=#143a2e l1=#1f5a36 l2=#2f7d3a l3=#57a043 l4=#93c75a ·
aço a0=#2a2f45 a1=#4a536f a2=#74809c a3=#a8b5cb a4=#e6edf5 (especular) · tabardo t0=#5a1a2a t1=#8f2632 t2=#c23a3a t3=#e0644a ·
pele k_s0=#8a5040 k_s1=#c8845e k_s2=#eab38a · ouro g0=#9a6a1e g1=#d9a83a g2=#f5dc7a · flores v0=#6a4aa8 v1=#9a7ad8 fp=#f08ab0

A lista também está em `paleta.hex`. Não há preto nem branco puro.

## Técnica

- Sombreamento direcional por peça (luz no alto à esquerda): massa de sombra no lado inferior direito, com largura de cerca de 25% da peça, e highlight de 1 px no lado da luz. Contorno seletivo: a borda voltada para a luz usa o tom mais escuro do material e as demais usam `ol`.
- Dithering xadrez só na transição das faixas do céu e da colina. A casca, as folhas e a grama recebem textura que desloca o pixel para o próximo tom *distinto* da rampa.
- Limpeza automática da silhueta do cavaleiro: o vão sob o joelho levantado foi preenchido como a perna de trás na sombra (`a0`), e os pixels em L redundantes da borda foram removidos.

## Checks rodados (`checks.py` → `checks_saida.txt`)

| Check | Resultado |
| --- | --- |
| Paleta | 55 cores usadas, 0 fora da paleta mestre |
| Semitransparência | 0 px (PNG RGB, sem alfa) |
| Silhueta: buracos | 0 (antes da limpeza: 17 px sob o joelho) |
| Linhas: cantos em L na borda da silhueta | 2/223 = 0,9% (limite 2%; antes da limpeza: 5,9%) |
| Valor entre materiais adjacentes (ΔL da base ≥ 12) | 12/12 pares ok; o menor é malha × pele, com ΔL = 12,0, no limite |
| Proporção | cabeça (elmo) ≈ 8 px, como no cânone 64/7,5. Do topo ao assento: 35 px ≈ 4,4 cabeças, contra ~4 no cânone até a pelve; a diferença vem do domo do elmo |
| Painel cor / silhueta preta / cinza | `painel_cavaleiro_x6.png`; cena inteira em cinza: `cena_cinza_x3.png` |

Leitura do painel: a silhueta preta se lê como figura sentada com espada. Em cinza, o aço tem valor parecido com o do campo verde médio atrás, e o que separa as duas áreas é o contorno escuro.

## Limitações / não feito

- O cavaleiro é pequeno na cena (cerca de 36 px sentado), então o rosto fica em poucos pixels. Em resolução `alta`, ele exigiria uma cena maior ou um enquadramento mais fechado.
- Não gerei `.aseprite` com camadas e `bones`, normal map nem prévias GIF (cena estática).
- A proporção foi conferida por medida numérica, sem overlay dos marcos do cânone.
- Feedback do usuário ainda não registrado em `skill-feedback.jsonl` (pedido sem retorno nesta rodada).

## Arquivos

`cena.png` (256×160 nativo) · `cena_x4.png` (1024×640, nearest) · `gerar_cena.py` (gerador; `python -I gerar_cena.py`) · `checks.py` · `checks_saida.txt` · `painel_cavaleiro_x6.png` · `cena_cinza_x3.png` · `paleta.hex` · `_knight_mask.npy`, `_material.npy` e `_materiais.txt` (máscaras usadas pelos checks)
