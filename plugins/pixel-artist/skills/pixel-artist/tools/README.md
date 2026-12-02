# Ferramentas opcionais da skill pixel-artist

Scripts em Python (numpy, scipy, Pillow) para medir uma referência em vez de estimá-la a olho. A skill funciona sem eles;
quando não puder rodá-los, faça as mesmas verificações a olho e declare isso.

Coordenadas: todas as caixas são relativas ao **recorte**, que por padrão é a caixa da silhueta (pixels opacos) da
imagem — da **referência**, quando o script recebe referência e versão gerada. Cada script imprime a origem que usou
(`recorte_origem`). Use `--crop` só para fixar uma origem diferente.

| Script | Uso |
| --- | --- |
| `extract.py` | `python3 -I extract.py sprite.png prefixo --anchors rampas.json [--marcos marcos.json] [--crop x0,y0]`: segmenta por material (âncoras = rampas da ficha), mede histograma de níveis, direção da luz, transições suaves, largura de banda e contorno por material. Sem `--anchors`, avisa e usa as rampas do experimento da raposa. Marcos (olhos, nariz, boca, botas) só com `--marcos`. |
| `disc.py` | biblioteca: features de estilo em patches 8×8 (`image_patches`) e regressão logística (`train`, `prob_real`) para medir a distância até uma referência. Materiais = ordem das âncoras (até 8). |
| `overlay.py` | `python3 -I overlay.py ref.png gen.png rampas.json material x0,y0,x1,y1 escala saida.png`: sobrepõe a borda de um material da referência (magenta) e da versão gerada (ciano), com IoU e chamfer. |
| `planos.py` | `python3 -I planos.py cena.png [--frente y0,y1] [--fundo x0,y0,x1,y1] [--foco x0,y0,x1,y1] [--realismo nível] [--perfil]`: contraste, saturação e detalhe por plano, razões fundo/frente contra as faixas da seção Cena (com piso e teto; a faixa de detalhe depende de `--realismo`), ponto focal × fundo e, com `--perfil`, o detalhe por faixa horizontal e o maior salto entre faixas vizinhas. Sem `--fundo`, a caixa é 25% da altura a partir de onde o terreno começa (pelas cores do céu), na largura toda, e sai em `caixa_fundo`; passe a caixa certa (só o plano distante) quando a faixa pegar copa ou tronco. |
| `volume.py` | `python3 -I volume.py cena.png --npz pecas.npz` (ou `--rotulos pecas.png --nomes a,b`) `[--sobre frente>tras ...] [--metal nome ...] [--luz -1,-1]`: volume por peça a partir da máscara de peças — oclusão na faixa de 2–4 px de cada junção, sombra na faixa de 1–4 px de cada sobreposição (lado da sombra × lado da luz) e extremos de valor do metal polido; coerência de orientação só informativa. Limites da §8, iniciais. |
| `regioes.py` | `python3 -I regioes.py cena.png --caixa nome=x0,y0,x1,y1 [...] [--mascara rotulos.png --nomes a,b] [--hiper] [--ampliar saida.png]`: superfície por região do personagem — tons, maior cor, planos de valor pelos tercis de L* (manchas por faixa) e cor quebrada (tons por janela 4×4, desvio de L* na janela, vizinhança 3×3 uniforme), com a ampliação ×4 das regiões. Limites da §8. |
| `textura.py` | `python3 textura.py base.png --mascara peca.png --elemento escama.png [--elemento-diagonal d.png \| --folha 3x3.png] [--fluxo traços.json \| --fluxo-auto contorno\|eixo\|horizontal\|vertical] [--posicao aleatoria\|empacotada] [--cor escuro\|diferenca\|borda] [--densidade 0.8] [--margem 1,0] --saida s.png [--camada camada.png]`: textura procedural (casca, escama, pelo, telha, folhagem). Espalha um elemento pela peça, orientado pelas linhas de fluxo (difusão de Laplace a partir dos traços, ou automático pelo contorno ou pelo eixo), e o colore só com cores da paleta (`escuro` = próximo tom mais escuro da rampa). Não cria cor nova. Baseado em F. Cunha, TU Delft 2025 (código MIT: github.com/franciscunha/pixel-art-texturing). |
| `normalizar.py` | `python3 -I normalizar.py entrada.png saida.png [--paleta pal.png\|hex,hex,...] [--cores N] [--limiar 6] [--periodo px[,py]] [--previa previa.png] [--json]`: recupera a grade de uma imagem com pixels falsos (difusão, upscale suave, JPEG, print ampliado). Estima o período de cada eixo (pode ser não inteiro) e a fase pela energia de borda, escolhendo o período mais grosso que ainda explica a imagem; reduz cada célula à mediana do miolo (sem 25% de cada lado), deixa o alfa binário e quantiza a cor para `--paleta` (mais próxima em L\*a\*b\*) ou, sem paleta, agrupa cores a menos de `--limiar` ΔE. Imprime período, fase, tamanho nativo, `confianca_grade` (abaixo de ~0,18 não há grade) e erro de reconstrução. Só numpy e Pillow. |
| `roteiro.py` | `python3 -I roteiro.py "<pedido>" [--tipo cena|sprite|prop|efeito] [--n 4] [--seed N] [--fixar eixo=valor ...] [--json]`: sorteia N roteiros de cena afastados entre si (cada par difere em ≥ 3 eixos livres: enquadramento, ponto de vista, luz, paleta, escala, lado da massa principal, olhar, padrão quebrado, detalhe narrativo; massa e detalhe não se repetem entre as variantes) e monta o prompt de arte de cada variante. Não inventa o detalhe: sorteia a categoria. |
| `zoom.py` | `python3 -I zoom.py ref.png gen.png x0,y0,x1,y1 saida.png [escala]`: amplia lado a lado a mesma região das duas imagens. |

## `--marcos`

Caixas de busca de cada marco, em coordenadas do recorte (`[x0, y0, x1, y1]`, fim exclusivo), e a linha a partir da qual o
material `leather` conta como bota. Marco sem caixa não é medido. Exemplo (raposa, recorte 57,30):

```json
{"olhos": [40, 52, 106, 76], "nariz": [66, 72, 94, 88], "boca": [62, 80, 100, 92], "botas_y": 178}
```

## pixely v0.5 (crítico de 12 defeitos com mapa por pixel + revisor em 3 camadas)

Fica fora do plugin, no binário `pixely` (MCP), que embute os modelos e não precisa de Python. Instalação e
verificação do SHA256: README do repositório. Com o MCP registrado, use a ferramenta `revisar_sprite`; na linha de
comando:

```bash
pixely revisar sprite.png --realismo realista --painel painel.png
```

O JSON lista cada defeito com estado (`confirmada`, `apenas_modelo`, `instavel`, `inconclusiva`, `invalidada`), região,
evidência e a regra da skill. Corrija os confirmados; P(`limpo`) não é nota de qualidade (ver §8 da skill).
