# Datasheet: pixely dataset v6s (sintético, render 3D)

## Motivação

O bloco A do v6 (personagem em 2+ das 4 direções principais) tem pouco material acima de 62 células: a altura mediana
é 52. O estilo-alvo do gerador vai de 48 a 128. O v6s completa essa faixa com sprites **sintéticos**, feitos por render
3D de modelos com licença aberta e pixelizados, como o dono aprovou em 2026-12-01. Proposta, fontes recusadas e
decisões: [docs/propostas/2026-12-01-sintese-3d-96-128.md](../../docs/propostas/2026-12-01-sintese-3d-96-128.md).

A segunda rodada (2026-12-02) somou alturas baixas (48, 56 e 62), para que todo personagem também caiba no canvas 64
do gerador g03+, além de quadrúpedes e dos packs cuja licença o dono confirmou pela página salva.

## Composição

**120.518 sprites em 189 personagens** (`grupo`), todos multi-direção (costas, esquerda, frente, direita). 186 deles têm
altura de pelo menos 96 em alguma variação. Todos os itens têm `sintetico=1`, `origem_sintetica=render3d` e
`split=treino`.

| origem dos modelos | personagens | sprites | licença |
|---|---:|---:|---|
| Quaternius: Ultimate Animated Character Pack | 48 | 32.220 | CC0 |
| Quaternius: Base Characters 1 e 2, Zombies, Man/Woman (packs 1 e 2), Zombie Pack, Alien, Robot, Monster, Pirate Kit | 53 | 35.581 | CC0 |
| Quaternius: Universal Base Characters + Universal Animation Library + Modular Outfits | 2 | 3.661 | CC0 |
| Kenney: Mini Characters, Animated Characters (Protagonists, Retro, Survivors), Cube Pets | 49 | 32.091 | CC0 |
| OpenGameArt (licença por item) | 31 | 12.962 | CC0, CC-BY 3.0, CC-BY-SA 3.0 |
| KayKit Adventurers | 5 | 3.461 | CC0 |
| Khronos glTF Sample Models: Fox | 1 | 542 | CC0 (modelo) + CC-BY 4.0 (rig, animação) |

- **Por licença:** CC0 114.319 · CC-BY 3.0 4.294 · CC-BY-SA 3.0 1.363 · CC0 + CC-BY 4.0 542.
- **Por categoria:** personagem 93.243 · npc_monstro 14.912 · animal 12.363 (28 quadrúpedes e bichos).
- **Por modo:** estilizado 82.723 · chibi 30.492 · realista 7.303.
- **Por detalhe:** alto 59.650 · médio 58.756 · baixo 2.112.
- **Por resolução:** alta 60.746 · média 58.284 · baixa 1.488.
- **Altura em células:** mínimo 12, máximo 128; percentis 10/50/90 em 42/67/112. Cada quadro é recortado pela silhueta,
  e a altura-alvo do render (48, 56, 62, 96, 112 ou 128) é a da caixa da animação inteira. Quadrúpedes usam a escala
  pelo lado maior, então ficam mais baixos que a altura-alvo.
- **Canvas 64:** 58.791 sprites (49%) cabem em 62 × 64, e os 189 personagens aparecem nessa faixa.
- **Animações:** 75 nomes distintos, até 4 por personagem (andar, correr, parado, ataque; voar nos bichos alados).
  Barbarian e Sinbad entram como pose fixa, com 1 quadro por direção.

## Como foi feito

Código em `treino/pixely/sintese3d/`; catálogo em `catalogo_v6s.json`. O render roda no Blender (módulo `bpy`), em CPU
na primeira rodada e em GPU (Cycles com OptiX) na segunda.

1. `render.py`: câmera ortográfica a 30°, luz de três pontos, 4 direções × 8 quadros por animação, nas seis alturas,
   com superamostragem 6×. Uma sessão do Blender atende vários trabalhos do mesmo modelo.
2. `pixelizar.py`: alfa binário, sombra em 4 níveis com rampa de matiz por material, contorno seletivo e paleta por
   folha. A paleta sorteia de 20 a 36 cores por trabalho (24 na primeira rodada). Correção de cor em todas as folhas:
   curva de valor V' = 1 − (1 − V)^1,8 e saturação × 1,3.
3. `montar.py`: recorte pela silhueta e aceite pelo crítico do pixely v0.5 (`pixely revisar`). Sai o quadro com
   `grade`, `reamostrado`, `alfa_parcial` ou `rgb_float`, ou com escala não nativa. Sai também a folha inteira com
   menos de 12 cores (modelo sem textura).
4. `lote.py`: 4.446 trabalhos (personagem × variação × animação × altura), ~36 h de render somadas. Na junção, imagens
   idênticas do mesmo personagem saem (6.208, quase todas de "parado" sem movimento). Recusados: 14.282 quadros e 29
   folhas inteiras. Lista em `recusados.csv`.

**Grupo:** é por corpo. Altura, skin, roupa e animação são variações do mesmo `grupo`. Corpos diferentes do mesmo pack
são grupos diferentes.

### Medidas contra o v6 real

Amostra de 4.000 sprites de cada lado; no v6, só itens multi-direção com altura ≥ 48. Luminância e saturação medidas no
interior da silhueta (sem a borda).

| medida | v6 real | v6s | v6s até 62 células |
|---|---:|---:|---:|
| luminância média (0–255) | 106 | 103 | 103 |
| saturação média | 0,48 | 0,44 | 0,45 |
| cores por sprite, percentis 10/50/90 | 21/28/56 | 21/24/30 | 20/26/32 |

Antes da correção de cor, o v6s tinha luminância 71 e saturação 0,34. A paleta segue mais curta que a do real no topo
(30 contra 56 cores no percentil 90): acima de 36 cores, o crítico passa a recusar por `rgb_float`.

## Uso no treino

- **Só treino:** validação e teste continuam com itens reais.
- **Teto no sampler:** no máximo 30% das amostras podem ser sintéticas (regra do dono). O v6s tem 120.518 itens contra
  164.892 do v6, ou 42% da soma; o teto é aplicado no sampler, não no arquivo.
- **Equilíbrio por grupo:** o UACP é 27% do v6s (ver Limitações). Vale amostrar por grupo, não por item.

## Licenças e atribuição

- **Herança:** cada sprite é derivado de um modelo 3D e herda a licença dele (coluna `licenca`). Créditos por autor em
  [ATRIBUICOES.md](ATRIBUICOES.md). Itens CC-BY-SA 3.0 mantêm a CC-BY-SA na redistribuição. A raposa do Khronos pede
  crédito do rig e da animação (CC-BY 4.0).
- **Download manual:** os sites do Kenney, do OpenGameArt e da Blender Studio barram agentes de IA no `robots.txt`.
  Esses modelos entraram só por download manual do dono, com a página do item salva junto; nenhum agente acessou os
  sites.
- **Packs sem `License.txt`:** Pirate Kit, Man Pack 2, Women Pack 2 e Zombie Pack entraram na segunda rodada, com a
  licença CC0 tirada da página do pack que o dono salvou.
- **Fora:**
  - packs QAL do Quaternius ("Standard", que proíbe redistribuir mesmo modificado);
  - Mixamo, Sketchfab "Standard" e lojas de assets;
  - fan art (um Wizard com textura de Gandalf) e duplicatas;
  - o tubarão do Pirate Kit, que não tem animação.
- **Cadeias verificadas:** Rock Golem (original CC-BY de hendori-sama no BlendSwap) e WarWolf (original CC0 de
  ThetankOmeter).

## Limitações

- **Estilo pesado em low-poly de cor chapada:** Quaternius, Kenney e KayKit são 89% dos itens. O detalhe de superfície
  do estilo-alvo (estampa, bordado, mechas) aparece pouco; os itens do OpenGameArt e do Universal + Outfits chegam mais
  perto.
- **Rosto preto do UACP:** 48 personagens (32.220 itens, 27%) seguem o estilo do autor, com rosto e pele pretos e olhos
  brancos. O render reproduz fielmente, mas o gerador pode aprender esse traço se o sampler não equilibrar.
- **Esquerda e direita menos espelhadas que no real:** IoU de silhueta espelhada de 0,66 contra 0,88. O artista
  costuma espelhar a folha; o render 3D não, porque a luz e o modelo são assimétricos. Não é defeito, mas o gerador vê
  menos pares espelhados aqui.
- **Crítico menos seguro:** o `limpo` do crítico é mais baixo nos modelos com textura fotográfica (OpenGameArt). Vale
  voto cego antes de dar peso alto a eles.
