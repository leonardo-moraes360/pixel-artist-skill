# Literatura: detalhe fino em pixel art gerada por IA (2026-12-03)

Levantamento feito depois do g06 ([gerador.md](../resultados/gerador.md), seção g06), em que o gerador ficou preso em
~0,40 de acerto nos personagens detalhados do v6. Boa parte dos artigos é de 2026 e ainda não foi revisada por pares.
Dois foram lidos por inteiro (2610.27253 e 2409.10721); os outros, pelo resumo.

## O que se aplica ao gerador

| ideia | fonte | no pixely |
|---|---|---|
| Copiar pixels da origem com deslocamento (fluxo), em vez de sintetizar; fluxo em várias escalas para partes de 1 a 3 px | [Neural Controlled Directional Frame Generation for Sprite Animation](https://arxiv.org/abs/2610.27253) (U-Net com fluxo em 3 estágios e mistura por alfa; 280 tripletos, 128×128; FLIP 0,27 no próximo quadro) | `--desloc r` (g06f): classes "copiar a origem deslocada" numa janela (2r+1)², generalizando o `--copia` do g06e |
| Gerar a direção ausente a partir de todas as outras; a qualidade cai muito com uma entrada só | [A Missing Data Imputation GAN for Character Sprite Generation](https://arxiv.org/abs/2409.10721) (CollaGAN, 64×64, 14 mil sprites em 4 direções; FID 1,5 com 3 entradas contra 8,4 com 1) e a [extensão com quantização de paleta diferenciável](https://www.sciencedirect.com/science/article/abs/pii/S1875952125001016) | `--vistas` (g06g): as 4 direções do quadro na entrada (a pedida fica transparente) e na paleta |
| Amostrar a paleta de forma discreta no treino (Gumbel-softmax), para o treino ver a saída que a inferência produz | [SD-πXL](https://arxiv.org/abs/2410.06236) (SIGGRAPH Asia 2024) | `--st` (g06h): argmax straight-through no x0 do treino |
| Restringir bloco e paleta durante a amostragem de um modelo de difusão genérico, não só depois | [Image Diffusion Models Are Training-Free Pixel Art Generators If Constrained](https://arxiv.org/abs/2611.40102) (PAPify) | Não testado: usar modelo genérico treinado em imagens de terceiros conflita com a regra do projeto de deixar IA fora dos dados; decisão do dono |
| Condicionar em mapa de índices de paleta e luminância | [PixDiff-PIG](https://www.researchgate.net/publication/398825200_PixDiff-PIG_Palette-Informed_Diffusion_for_Pixel_Art_Generation) | O g04 já sai em índice da paleta; luminância separada fica como ideia |

## Menos diretos

- [Pixel VQ-VAE](https://arxiv.org/abs/2203.12130): representação discreta para pixel art.
- [Interpolação de quadros de sprite de baixo custo](https://arxiv.org/abs/2610.16423): U-Net em tripletos; para o próximo quadro, sugere usar dois quadros anteriores como contexto.
- [SketchBetween](https://arxiv.org/abs/2209.00185): intermediários guiados por esboço.
- [Warping sensível ao conteúdo](https://arxiv.org/abs/2201.09023): pesos por pixel numa vizinhança, próximo do `--desloc`.

## Observação dos nossos números

No g06, com tolerância de 1 px, copiar a origem ganha de todos os modelos no próximo quadro dos detalhados (0,795 contra
0,757 a 0,775). Isso apoia a linha "copiar e mover" do primeiro artigo. O sintético `v6s` tem a distribuição de cores dos
compostos (mediana de 27 por quadro, p90 de 32), não a dos detalhados (33, p90 de 85).

Resultados de g06f/g/h: [gerador.md](../resultados/gerador.md).
