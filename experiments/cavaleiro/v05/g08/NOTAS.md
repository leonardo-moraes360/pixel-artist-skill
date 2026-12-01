# g08: cavaleiro sob a árvore (skill pixel-artist 0.5.0)

## Parâmetros
`modo=realista · detalhe=alto · res=cena 320×180 (cavaleiro: cabeça 7 px, 52,5 px em pé, cerca de 35 px sentado) · tipo=cena (4 planos: primeiro plano florido, meio-campo com a árvore e o cavaleiro, campos, colina com vila e castelo) · paleta=mestre de 63 cores (62 usadas) · criatividade=alta · luz=contraluz de entardecer (variada) · composição, ponto de vista, clima de paleta, escala e detalhe narrativo variados pelo roteiro 4 (seed 208)`

Suposições: não há guia de estilo, então usei o padrão `realista`/`alto` e a cena de 320×180 (16:9). Ficou fixo o que o pedido define: grama esmeralda e flores coloridas na frente, árvore e cavaleiro no segundo plano, caminho até a vila no pé da colina e castelo no topo.

## Roteiro escolhido
Roteiro 4: horizonte alto, contraluz ao entardecer, paleta complementar laranja × azul, cavaleiro pequeno virado para a esquerda e olhando o castelo. Detalhes e motivo da escolha em `roteiros.md`, com as miniaturas em `miniaturas.png`. Resumo: o 1 não lê (cavaleiro de 11 px), o 2 é o pior em cinza (contraste 49), o 3 tira a árvore do segundo plano, e o 4 é o mais distante da composição padrão e põe o caminho apontando para o cavaleiro.

## Detalhe narrativo (marca do tempo)
O elmo do cavaleiro está largado no capim ao lado do quadril e virou vaso: capim e flores (vermelhas, rosa, amarela, branca e azul-clara) saem pela viseira e pela nuca. A mão de trás ainda está apoiada nele. Ele está ali há tempo suficiente para o campo crescer dentro do elmo; o cabelo e a barba grisalhos e a espada encostada no tronco reforçam a ideia de um veterano aposentado. O elmo fica abaixo e à direita da cabeça, de modo que não compete com o rosto.

## Padrões quebrados (§6)
1. **Personagem virado para a esquerda** (o padrão sorteado): cabeça em perfil para a esquerda, olhando o castelo.
2. **Luz do alto à esquerda** trocada por contraluz: sol baixo atrás da cena, um pouco à esquerda. O recorte fica nas bordas esquerda e de cima, e as sombras projetadas vêm para a frente e para a direita.
3. **Horizonte no meio** trocado por horizonte alto (34%).
4. **Árvore emoldurando a esquerda** trocada por árvore e massa principal à direita.
5. **Caminho entrando pela borda de baixo** evitado: o caminho nasce aos pés do cavaleiro, no meio-campo, e some no prado em dither.

## Paleta (63 cores; 62 aparecem na imagem)
| Grupo | Cores |
| --- | --- |
| Céu | 9 tons, de azul-violeta a ouro-pálido, mais o núcleo do sol |
| Colina e castelo | 5 tons violeta-acinzentados (dessaturados, puxados para o céu) |
| Vila | 2 tons de telhado |
| Campos distantes | 4 tons |
| Prado | 5 esmeraldas |
| Primeiro plano | 3 tons extras (2 escuros e 1 ponta de capim acesa) |
| Caminho | 4 tons |
| Tronco | 4 tons |
| Copa | 3 tons, mais as esmeraldas compartilhadas |
| Aço | 5 tons |
| Tabardo | 3 azuis |
| Pele | 3 tons |
| Cabelo e barba | 3 cinzas |
| Flores | 9 cores |
| Contorno | 1 cor (#161a2a) |

A lista exata está no dicionário `PAL` de `gerar_cena.py`. Toda a quantização usa as rampas por peça; a imagem não leva nenhuma cor calculada em float.

## Checks
**Paleta e alfa** (`checks.json`):
- 62 cores distintas, 0 fora da paleta.
- Alfa só 255: cena opaca, sem semitransparência.
- Cor mais usada: M2, com 16,4% da imagem.

**Silhueta do cavaleiro com o elmo:**
- Cantos em L: 2 de 152 pixels de borda (1,3%, limite 2%), depois da limpeza de doubles.
- 23 px cercados pela silhueta: é o espaço negativo intencional entre o braço de trás, o tronco e o elmo, onde aparecem o fundo e o tronco da árvore. Numa cena opaca isso não é buraco transparente.

**Valor (diferença de L\* entre as bases de materiais vizinhos), todas acima de 12:**

| Par | ΔL\* |
| --- | --- |
| Tabardo × aço | 18,3 |
| Aço × tronco | 26,4 |
| Aço × prado | 14,4 |
| Pele × cabelo | 23,6 |
| Caminho × prado | 16,2 |
| Tronco × copa (base medida C2) | 14,1 |
| Colina × céu | 21,4 |
| Elmo × prado | 26,0 |

Menor degrau usado na rampa do aço: 12,9.

**Pixels isolados:**
- 296 de textura intencional: flores de 1 px, pontas de capim acesas, brilhos.
- 169 acima de y = 88: dither do gradiente do céu, janelas acesas da vila e pontinhos de flor nos campos.
- 20 no restante.

Os órfãos em área plana fora dessas cores foram limpos por código.

**Sombra projetada:** 353 px de sombra do cavaleiro, do elmo, do tronco e da copa no chão, para a frente e à direita, em tons da rampa do chão. Há oclusão de contato na base do tronco e sob a pelve e o elmo.

### `planos.py --perfil`
Comando: `planos.py cena.png --fundo 30,34,110,62 --foco 200,98,248,136 --perfil` (saída em `planos.json`). A caixa do fundo pega só a colina e a vila.

| Razão fundo/frente | Valor | Faixa da skill | Resultado |
| --- | --- | --- | --- |
| Contraste | 0,47 | 0,3–0,5 | passa |
| Saturação | 0,51 | ≤ 0,6 | passa |
| Detalhe | 0,45 | 0,25–0,5 | passa |

- Foco × fundo: contraste 16,1 contra 8,1. Passa.
- Perfil: detalhe por faixa de 0,275 / 0,28 / 0,225 / 0,332 / 0,37 / 0,455 / 0,495 / 0,42 / 0,476 / 0,716 / 0,70 / 0,684.
- Maior salto: 0,59 em log2, entre as faixas 8 e 9 (limite 0,6). Passa, mas no limite. Esse salto é a entrada do primeiro plano, junto da borda da silhueta de baixo da árvore e do cavaleiro.
- Do horizonte (faixa 4) para a frente, o perfil cresce de forma quase monotônica. A queda na faixa 7 vem da faixa lisa de prado atrás do cavaleiro.
- **Com o castelo na caixa** (`--fundo 30,8,110,62`, em `planos_com_castelo.json`): contraste 0,56 e saturação 0,65 **falham**, e o detalhe dá 0,50. A caixa inclui o céu saturado entre as torres. Reduzi o castelo para F1–F3, e o que sobra do excesso é o céu.

**Continuidade entre planos:**
- O caminho estreita de cerca de 22 px, aos pés do cavaleiro, para 1 px na vila, e continua como trilha até o castelo.
- As flores se repetem cada vez menores: cruz de 3×3 na frente, 2×2, 1 px no prado e pontinhos nos campos.
- Os tufos de capim passam de 3 px para 2 px e 1 px com a distância.
- A névoa cresce de forma contínua na colina e nos campos.

### Pose pelos ossos (`ossos_x4.png`, `ossos.json`)
O overlay mostra a linha de ação em amarelo (pelve, fossa e cabeça, curvada contra o tronco, com coluna inclinada 11,9°), os ossos em magenta, as juntas em ciano e o chão e a borda do tronco em verde.

**Ângulos:**

| Articulação | Ângulo | Faixa |
| --- | --- | --- |
| Joelho da frente | 67,6° | 60–120° |
| Joelho de trás | 97,4° | 60–120° |
| Cotovelo da frente (antebraço apoiado no joelho) | 86,1° | – |
| Cotovelo de trás (mão no elmo) | 113,4° | – |
| Quadril | 63,2° | – |

Braços e pernas estão em posições diferentes, e nenhum membro fica paralelo a outro.

**Segmentos (gerado × cânone):**

| Segmento | Gerado | Cânone | Observação |
| --- | --- | --- | --- |
| Pelve–fossa | 19,4 | 18,7 | |
| Braço da frente | 10,4 | 10,5 | |
| Antebraço da frente | 8,5 | 8,8 | |
| Braço de trás | 10,0 | 10,5 | |
| Antebraço de trás | 8,1 | 8,8 | |
| Canela da frente | 11,8 | 11,9 | |
| Canela de trás | 11,0 | 11,9 | |
| Coxa da frente | 12,8 | 14 | escorço de 3/4 (≈ 0,9 × 14 = 12,6) |
| Coxa de trás | 13,0 | 14 | escorço de 3/4 (≈ 0,9 × 14 = 12,6) |
| Ombros aparentes | 8,1 | 14 | 3/4 (≈ 0,57 × 14) |

Todos ficam dentro de ±1 px, considerando o escorço.

**Contatos:**
- Pelve: chega a y = 133, com o chão em 134.
- Costas: encostam no tronco (folga −1 px, ou seja, tocam).
- Antebraço: apoiado no joelho (pulso a 2,2 px da junta do joelho).
- Mão de trás: sobre o elmo (−0,4 px).
- Pés: chegam a y = 136, 2 px abaixo da linha do chão, afundados no capim, que é desenhado na frente deles.

### pixely v0.2 (crítico, leitura relativa)
Saída em `pixely.json`.
- `reamostrado` = 0,015. Perto de 0, ou seja, a imagem "parece pixel art"; é a única classe válida para cena opaca.
- `chuvisco` = 0,39: não há versão anterior nem referência para comparar, então não serve como nota. A textura de capim e as flores de 1 px são a causa provável.

## O que não consegui ou ficou limitado
- Com a caixa que inclui o castelo e o céu entre as torres, contraste e saturação do fundo passam do teto. Só a caixa colina+vila passa.
- O salto do perfil (0,59) e as razões de contraste e detalhe (0,47 e 0,45) passam, mas perto do limite.
- O cavaleiro é pequeno (roteiro de "personagem pequeno"). No tamanho nativo, o joelho erguido e o antebraço apoiado nele se separam só pela linha interna escura; a leitura melhora a 4×.
- As flores do elmo são pequenas (cerca de 12 px). Leem como uma mancha colorida sobre o aço, e não como flores individuais.
- Não houve check com referência, porque não havia: nem discriminador, nem marcos medidos. Também não gerei camadas do Aseprite nem `.aseprite`, que estão fora do pedido de cena.
- Não registrei em `docs/arte/skill-feedback.jsonl`, porque as instruções eram escrever só nesta pasta.

## Arquivos
| Arquivo | Conteúdo |
| --- | --- |
| `gerar_cena.py` | gerador (numpy, scipy, Pillow; `python -I gerar_cena.py`) |
| `miniaturas.py` | gera as miniaturas |
| `checks.py` | gera `checks.json` e `painel.png` (cor, silhueta preta e escala de cinza) |
| `cena.png` | cena nativa 320×180 |
| `cena_x4.png` | cena ampliada 4× (nearest) |
| `miniaturas.png`, `mini_*.png` | miniaturas dos 4 roteiros |
| `roteiros.md`, `roteiros.json` | roteiros e prompts |
| `ossos_x4.png`, `ossos.json` | overlay e medidas da pose |
| `planos.json`, `planos_com_castelo.json` | saídas do `planos.py` |
| `pixely.json` | saída do pixely |
