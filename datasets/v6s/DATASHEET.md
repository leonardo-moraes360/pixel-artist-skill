# Datasheet: pixely dataset v6s (sintético, render 3D)

## Motivação

O bloco A do v6 (personagem em 2+ das 4 direções principais) tem pouco material acima de 62 células: a altura mediana
é 52. O estilo-alvo do gerador vai de 48 a 128. O v6s completa essa faixa com sprites **sintéticos**, feitos por render
3D de modelos com licença aberta e pixelizados, como o dono aprovou em 2026-12-01. Proposta, fontes recusadas e
decisões: [docs/propostas/2026-12-01-sintese-3d-96-128.md](../../docs/propostas/2026-12-01-sintese-3d-96-128.md).

## Composição

**53.264 sprites em 149 personagens** (`grupo`), todos multi-direção (costas, esquerda, frente, direita) e com altura
de pelo menos 96 em alguma variação. Todos os itens têm `sintetico=1`, `origem_sintetica=render3d` e `split=treino`.

| origem dos modelos | personagens | sprites | licença |
|---|---:|---:|---|
| Quaternius: Ultimate Animated Character Pack | 46 | 15.630 | CC0 |
| Quaternius: Base Characters 1 e 2, Zombies, Man, Woman, Alien, Robot | 39 | 14.088 | CC0 |
| Kenney: Mini Characters, Animated Characters (Protagonists, Retro, Survivors) | 26 | 12.467 | CC0 |
| OpenGameArt (licença por item) | 31 | 7.054 | CC0, CC-BY 3.0, CC-BY-SA 3.0 |
| KayKit Adventurers | 5 | 1.916 | CC0 |
| Quaternius: Universal Base Characters + Universal Animation Library + Modular Outfits | 2 | 2.109 | CC0 |

- **Por licença:** CC0 50.169 · CC-BY 3.0 2.309 · CC-BY-SA 3.0 786.
- **Por categoria:** personagem 47.308 · npc_monstro 5.956.
- **Por modo:** estilizado 38.199 · chibi 11.333 · realista 3.732.
- **Por detalhe:** alto 36.036 · médio 16.992 · baixo 236.
- **Por resolução:** alta 52.792 · média 472.
- **Altura em células:** mínimo 35, máximo 128; percentis 10/50/90 em 80/99/119. Cada quadro é recortado pela silhueta,
  e a altura-alvo do render (96, 112 ou 128) é a da caixa da animação inteira.
- **Animações:** 62 nomes distintos, até 4 por personagem (andar, correr, parado, ataque). Barbarian e Sinbad entram como
  pose fixa, com 1 quadro por direção.

## Como foi feito

Código em `treino/pixely/sintese3d/`; catálogo em `catalogo_v6s.json`. O render roda no Blender (módulo `bpy`) **só
em CPU**.

1. `render.py`: câmera ortográfica a 30°, luz de três pontos, 4 direções × 8 quadros por animação, nas alturas 96, 112
   e 128, com superamostragem 6×.
2. `pixelizar.py`: alfa binário, sombra em 4 níveis com rampa de matiz por material, contorno seletivo e paleta de 24
   cores por folha.
3. `montar.py`: recorte pela silhueta e aceite pelo crítico do pixely v0.5 (`pixely revisar`). Sai o quadro com
   `grade`, `reamostrado`, `alfa_parcial` ou `rgb_float`, ou com escala não nativa. Sai também a folha inteira com
   menos de 12 cores (modelo sem textura).
4. `lote.py`: 1.839 trabalhos (personagem × variação × animação × altura) em ~19 h de CPU somadas. Recusados: 4.904
   quadros e 16 folhas inteiras (o Skeleton do Quaternius, sem textura). Lista em `recusados.csv`.

**Grupo:** é por corpo. Altura, skin, roupa e animação são variações do mesmo `grupo`. Corpos diferentes do mesmo pack
são grupos diferentes.

## Uso no treino

- **Só treino:** validação e teste continuam com itens reais.
- **Teto no sampler:** no máximo 30% das amostras podem ser sintéticas (regra do dono). O v6s tem 53.264 itens contra
  164.892 do v6, ou 24% da soma; o teto é aplicado no sampler, não no arquivo.

## Licenças e atribuição

- **Herança:** cada sprite é derivado de um modelo 3D e herda a licença dele (coluna `licenca`). Créditos por autor em
  [ATRIBUICOES.md](ATRIBUICOES.md). Itens CC-BY-SA 3.0 mantêm a CC-BY-SA na redistribuição.
- **Download manual:** os sites do Kenney, do OpenGameArt e da Blender Studio barram agentes de IA no `robots.txt`.
  Esses modelos entraram só por download manual do dono, com a página do item salva junto; nenhum agente acessou os
  sites.
- **Fora:**
  - packs QAL do Quaternius ("Standard", que proíbe redistribuir mesmo modificado);
  - Mixamo, Sketchfab "Standard" e lojas de assets;
  - itens sem licença no pacote (Pirate kit, Man Pack 2, Women Pack 2, Zombie Pack);
  - fan art (um Wizard com textura de Gandalf) e duplicatas.
- **Cadeias verificadas:** Rock Golem (original CC-BY de hendori-sama no BlendSwap) e WarWolf (original CC0 de
  ThetankOmeter).

## Limitações

- **Estilo pesado em low-poly de cor chapada:** Quaternius, Kenney e KayKit são 83% dos itens. O detalhe de superfície
  do estilo-alvo (estampa, bordado, mechas) aparece pouco; os itens do OpenGameArt e do Universal + Outfits chegam mais
  perto.
- **Rosto preto do UACP:** 46 personagens (15.630 itens, 29%) seguem o estilo do autor, com rosto e pele pretos e olhos
  brancos. O render reproduz fielmente, mas o gerador pode aprender esse traço se o sampler não equilibrar.
- **Sem quadrúpedes:** raposa, cães e Cube Pets ficaram fora, por causa da escala única para as 4 direções.
- **Crítico menos seguro:** o `limpo` do crítico é mais baixo nos modelos com textura fotográfica (OpenGameArt). Vale
  voto cego antes de dar peso alto a eles.
