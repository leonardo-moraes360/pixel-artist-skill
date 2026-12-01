# Cavaleiro sob a árvore (g01)

`modo=realista · detalhe=médio · res=média (cavaleiro 56 px em pé = 7 cab × 8 px; sentado ≈ 37 px) · tipo=2D side-view (cena ilustrada, 320×180) · paleta=mestre própria (63 cores) · luz=alta à esquerda`

## Pedido
Cavaleiro de armadura sentado, escorado numa árvore (segundo plano); campo florido colorido com grama esmeralda (primeiro plano); caminho até uma vila no pé de uma colina (último plano); castelo medieval fortificado no topo da colina.

## Suposições (o usuário não respondeu perguntas)
- Não há guia de estilo de projeto: usei os padrões da skill (realista, médio, média, 2D) e luz alta à esquerda.
- É uma cena estática, não um sprite de jogo: sem direções, animações, spritesheet, `.aseprite` com camadas, nem normal map.
- Tamanho da cena 320×180 (16:9, múltiplo inteiro de 1280×720/1920×1080).
- Cavaleiro de perfil virado para a direita (olhando para o caminho e o castelo), costas no tronco, joelho da frente dobrado com o braço apoiado nele e a perna de trás estendida.
- Acrescentei acessórios coerentes: tabardo e pluma vermelhos (ponto focal quente), escudo azul com cruz dourada e espada encostados no tronco.
- "Segundo plano" = faixa média (y 100–150) onde estão árvore e cavaleiro; primeiro plano = y ≥ 150 com flores densas; último plano = colina, vila e castelo, mais frios e menos saturados.

## Paleta (63 cores, todas usadas)
| Grupo | Cores |
| --- | --- |
| contorno | #1A1625 |
| céu / nuvem | #5C94D6 #78B0E6 #A0CCEE #CCE4F4 · #F0F4FA #B8CEE6 |
| morros distantes | #7C9CB8 #6888A8 |
| colina | #78A476 #568464 #4A7662 #385E58 |
| pedra do castelo / telhado | #AAA8B6 #8C8A9E #64627C #484660 · #545C88 #3E446C |
| vila | #B45E46 #8A463E (telha) · #D6C8A2 #AA987C (parede) |
| caminho | #DCC68E #C4A870 #A48658 #826646 |
| grama esmeralda | #40C876 #1EA060 #107A4C #0A583E #083C32 |
| casca | #805C3C #62422E #483026 #302220 |
| folhagem | #66B252 #3A8E4A #246C42 #164C3A |
| aço | #3C425C #606E8A #92A4BA #CCD6E2 · brilho #FFFFFF |
| tabardo / pluma | #68182C #962432 #C6383C #E86054 |
| escudo | #24326C #324A92 #4668BA #6E92D8 |
| ouro / couro | #B07C2E #E8BA4A · #704830 |
| flores | #E83A48 #FAD648 #A85CCC #F2F0E6 #F284AC #F68E34 #5484E8 |

## Construção
Script `gerar_cena.py` (Python + numpy/scipy/Pillow, semente fixa = 7, reproduzível). Ordem: céu em faixas com transição em xadrez → morros distantes → colina e castelo → chão em 3 planos → caminho (largura cresce com a perspectiva) → vila → árvore (tronco + aglomerados de copa, cada um com massa de sombra própria) → cavaleiro por peças em ordem de profundidade (escudo, espada, perna de trás, pluma, tronco, tabardo, perna da frente, aba, braço, ombreira, elmo) → grama com lâminas e flores.

Cada peça: sombra em volume por raycast contra a luz (~25–30 % do lado oposto), highlight no lado da luz só em peças ≥ 6 px, contorno seletivo (lado da luz = tom mais escuro da rampa; lado da sombra/baixo = cor de contorno). Brilho branco só em 3 pontos especulares do aço (elmo, ombreira, joelheira). Texturas (casca, folhas, grama, terra) deslocam para o próximo tom distinto da rampa. Limpeza final: buracos da silhueta preenchidos com sombra interna e doubles da borda removidos.

## Checks (saída em `checks.json`)
| Check | Resultado |
| --- | --- |
| Paleta | 63 cores usadas, 0 fora da paleta mestre; PNG RGB sem canal alfa (0 px semitransparentes) |
| Silhueta (cavaleiro + escudo + espada) | 1011 px, 0 buracos; legível toda preta em `painel.png` |
| Linhas | 266 px de borda, 0 cantos em L redundantes (0 %). Cantos convexos de 90° (cantos do escudo, bota) não são contados como double |
| Valor (Δ luminância das bases) | aço/tabardo 62 · aço/casca 88 · aço/grama 47 · tabardo/grama 15 · tabardo/casca 26 · escudo/casca 30 · folha/céu 56 · terra/grama 56 · pedra/céu 25 · pedra/colina 26 · telha/parede 83 → mínimo 15 (≥ 12 ✔) |
| Degrau mínimo por rampa | aço 42 · tabardo 22 · grama 18 · casca 16 · folha 24 · terra 28 · escudo 23 · pedra 28 (sem referência para comparar) |
| Proporção (camada de ossos, `ossos_x6.png`) | cabeça 8 px ✔ · topo→base da pelve 32 px = 4 cab ✔ · coxa 16,1 / 16,0 (alvo 16) ✔ · canela 12,5 (alvo ~13) ✔ · braço 11,7 (alvo ~12) ✔ · antebraço 10,8 (alvo ~10) ✔ · viseira na metade da cabeça ✔ |
| Planos | saturação média: fundo 107 < segundo plano 179 < primeiro plano 187 ✔ |
| Escala de cinza | `painel.png`: cavaleiro, árvore, caminho e castelo se separam em cinza |

## Arquivos
- `cena.png` — 320×180, resolução nativa
- `cena_x4.png` — 1280×720, nearest
- `painel.png` — cor / silhueta preta / escala de cinza (2×)
- `ossos_x6.png` — recorte do cavaleiro com ossos, juntas e marcas de cabeça (8 px)
- `checks.json` — saída numérica dos checks
- `gerar_cena.py` — gerador

## Não feito / limites
- Sem `.aseprite` com camadas `bones`/`body_*` (cena estática; o overlay de ossos foi gerado em PNG).
- Rosto fechado no elmo: a anatomia facial não aparece; marcos de ombro/tronco em perfil são aproximados (largura de ombros de 2 cab não se mede de perfil).
- Detalhe do cavaleiro é limitado pela resolução média (≈ 37 px sentado); mão e braço sobre o joelho se leem como massa, não como dedos.
- Registro no `skill-feedback.jsonl` (seção 9) não foi feito, porque a geração só pode escrever nesta pasta; sem feedback do usuário ainda.
