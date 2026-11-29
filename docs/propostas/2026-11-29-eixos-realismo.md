# Proposta (aprovada e aplicada): eixos separados (realismo, resolução, enquadramento, complexidade) e furos

**Status:** aprovada e aplicada em 2026-11-29 (plugin 0.8.0): 49–53 na §1, 50 também na §2, §3 e §6; 54 na §6 Cena;
55 no §8; 56 em `tools/planos.py --realismo`.
**Origem:** cena do cavaleiro hiper-realista com criatividade baixa (skill 0.7.1, `geracoes/cavaleiro_hiper/`). O dono
achou a cena excelente, salvo furos no cavaleiro e na copa. Ele também mandou uma referência do que entende por
hiper-realista: um esqueleto de armadura sentado, em pixel art, com vegetação, espada e armadura que representam bem a
realidade. Disse ainda que `realidade`, `resolução`, `composição` e `complexidade` estão ambíguos na skill, e que os níveis
inferiores de realismo devem escalar para baixo a partir dessa referência.

## Evidência

**Referência do esqueleto, medida** (a imagem não entra no repositório):

| medida | esqueleto | cavaleiro hiper (0.7.1) |
|---|---|---|
| cabeça em pixels nativos | ~17 px | 15 px |
| altura do quadro ocupada pelo personagem | ~80% (plano médio) | ~25% (plano geral) |
| detalhe do terço de cima ÷ terço de baixo | 0,68 / 0,82 ≈ 0,8× | 0,29× (regra da §6: 0,25–0,5×) |
| contorno | nenhum, só massas de valor | seletivo |
| superfícies | aglomerados irregulares com desgaste (musgo, ferrugem, osso gasto, gume) | sombreamento liso por peça |
| cores (erro de quantização: 64 → 4,5; 128 → 3,4) | 64–128 | 64 |

- A resolução do rosto é quase a mesma. O realismo do esqueleto vem do **enquadramento**, dos **materiais** (cada superfície
  com textura e marcas de uso) e do **fundo detalhado**, que mostra a distância por valor e cor, sem simplificar a forma.
- A regra da §6 (fundo com 0,25–0,5× o detalhe da frente) vale para cenas estilizadas e contradiz o hiper-realista.
- A imagem parece gerada por IA: grade irregular (blocos de 5 a 9 px, resolução nativa entre ~85×170 e ~150×300), JPEG e
  marca d'água. Serve de alvo de estilo, não de pixel art limpa nem de dado (§4: referência não é dado). O hiper-realista
  da skill continua com grade fixa, paleta quantizada e alfa binário.

**Ambiguidade na skill hoje:**
- `modo` mistura proporção (2–3 ou 7,5–8 cabeças) com nível de realismo.
- `detalhamento` mistura número de tons por material com técnicas (dithering, AA) e com quantidade de detalhes.
- `resolução` é a altura do personagem em pé, mas em `tipo=cena` vira o tamanho do quadro. O tamanho do personagem na cena
  (o enquadramento) não é decidido por ninguém: o lote inteiro saiu em plano geral, e no hiper o personagem ficou pequeno
  demais para o modo.
- Complexidade de personagem (acessórios, camadas, desgaste) e de cenário (elementos, planos) não têm parâmetro.

**Furos medidos na cena:**
- Copa: 48 manchas de céu cercadas de folhagem, 27 delas com até 4 px (mediana de 3 px). Elas leem como buracos porque são
  menores que um aglomerado de folhas.
- Cavaleiro: 4 furos (8 px no total) entre peças da armadura, achados por fechamento morfológico de raio 2. O check atual
  de buracos (pixel transparente cercado pela silhueta) não pega isso, porque em cena opaca o furo mostra o fundo.

## 49. Parâmetros: quatro eixos independentes (§1)
Trocar `Modo` e `Detalhamento` por:

| Parâmetro | Valores | Decide |
| --- | --- | --- |
| Realismo | `chibi`, `estilizado`, `realista`*, `hiper-realista` | proporção, tratamento de superfície, contorno, tons por material, perspectiva atmosférica |
| Resolução | pixels da cabeça do assunto (ou `baixa`/`média`/`alta`) e tamanho do quadro | orçamento de pixels |
| Enquadramento | `retrato`, `plano médio`, `plano geral` | quanto do quadro o assunto ocupa |
| Complexidade | `simples`, `média`*, `alta`, separada para personagem e cenário | quantos elementos e camadas |
| Tipo, Criatividade, Ferramenta | como hoje | |

Linha de parâmetros, exemplo:
`realismo=hiper-realista · res=cabeça 17 px, quadro 160×300 · enquadramento=plano médio · complexidade=personagem alta, cenário média · tipo=cena · criatividade=baixa`.
Compatibilidade com pedidos antigos: `modo` vira `realismo`; `detalhamento` baixo/médio/alto/complexo vira complexidade
simples/média/alta/alta, e os tons por material passam a vir do realismo.

## 50. Escala de realismo, de cima para baixo (§1, substitui as tabelas de Modo e Detalhamento)
O nível de cima é calibrado pela referência do dono; os de baixo são ponto de partida, a calibrar com votos.

| nível | proporção | superfícies | contorno | tons por material | fundo ÷ frente (detalhe) |
|---|---|---|---|---|---|
| hiper-realista | 7,5–8 cabeças, anatomia sob a roupa | aglomerados irregulares de 2–5 px, microtextura e marcas de uso por material (ferrugem, musgo, amassado, gume, fibra, desgaste) | nenhum: bordas por contraste de valor | 6–10 | 0,6–0,9× |
| realista | 7–7,5 cabeças | textura regular por material, sombra em volume | seletivo | 4–6 | 0,4–0,6× |
| estilizado | 5–6 cabeças | sombreamento limpo, textura só em material áspero | seletivo ou completo | 3–4 | 0,25–0,5× |
| chibi | 2–3 cabeças | chapado com sombra e brilho | completo | 2–3 | não se aplica |

- Hiper-realista: cada material tem uma **assinatura de superfície** declarada antes de desenhar (ex.: aço = faixa escura de
  reflexo do horizonte + brilho especular + borda dobrada + rebites; osso = poros e lascas; vegetação = folhas em grupos de
  tamanhos diferentes, com luz filtrada). Paleta da cena até 128 cores, com justificativa (exceção ao limite de 64 da §2).
- A perspectiva atmosférica muda por nível: no hiper, a distância aparece por valor, saturação e mistura com a cor do céu,
  e o fundo mantém a forma detalhada. A faixa de detalhe da §6 Cena passa a depender do nível (coluna "fundo ÷ frente").
  O contraste continua com teto de 0,5× em todos os níveis.

## 51. Enquadramento (§1 e §6 Cena)
- `retrato`: cabeça e ombros, ou busto (assunto ≥ 90% da altura).
- `plano médio`: corpo inteiro ou até os joelhos, assunto com 60–85% da altura do quadro (como o esqueleto). Cenário
  presente, mas recortado.
- `plano geral`: paisagem com o personagem como parte da composição (assunto com 15–40% da altura; como os lotes do cavaleiro).
- Padrão: `plano médio` para hiper-realista; `plano geral` para pedidos que descrevem vários planos de paisagem.
- Compatibilidade: hiper-realista em plano geral só se a cabeça do assunto tiver ≥ 14 px. Se o pedido levar a menos que
  isso, avise e proponha plano médio ou realista.

## 52. Resolução como orçamento (§1)
- A resolução declara os pixels da cabeça do assunto e o tamanho do quadro. O quadro sai do enquadramento: cabeça × número
  de cabeças ÷ fração do quadro ocupada.
- Faixas atuais (baixa/média/alta pela altura em pé) continuam como atalho para sprites.
- Compatibilidade: hiper-realista exige cabeça ≥ 14 px; realista ≥ 7 px (equivale ao ≥ 48 px de hoje); estilizado e chibi
  em qualquer resolução.

## 53. Complexidade separada (§1)
- Personagem: `simples` (silhueta e 1–2 acessórios), `média` (roupa em camadas, 3–5 acessórios), `alta` (camadas, desgaste,
  detalhe narrativo na própria figura).
- Cenário: `simples` (1–2 planos, poucos elementos), `média` (3–4 planos), `alta` (4+ planos, elementos de continuidade e
  detalhe narrativo no cenário).
- Complexidade não muda o tratamento de superfície (isso é do realismo) nem os pixels disponíveis (isso é da resolução).
  Complexidade alta em resolução baixa vira ruído: avise e reduza.

## 54. Aberturas na folhagem (§6 Cena, vegetação)
Abertura na copa, em arbusto ou em grama alta mostra o céu ou o fundo e tem pelo menos o tamanho de um aglomerado de folhas
(≥ 6 px de área no tamanho nativo; maior em realismo alto), com borda de folhas recortada. Fica perto da borda da copa ou
entre grandes massas, nunca como ponto solto no meio. Check: componentes de céu/fundo cercados de folhagem com menos de
~6 px = furo; corrigir fechando com folhas ou alargando a abertura.

## 55. Furos em silhueta sobre fundo opaco (§8, check de silhueta)
O check de buracos vale também em cena opaca: aplicar fechamento morfológico de raio 2 na máscara do personagem e de cada
objeto principal; pixel de fundo que o fechamento preenche é furo, salvo espaço negativo intencional (entre braço e corpo,
entre pernas), que tem de ter ≥ 3 px de largura.

## 56. Nota de calibração
A referência do esqueleto calibra o topo da escala. Os níveis de baixo começam com os números acima e são revistos com os
votos dos próximos lotes. As faixas de detalhe do fundo por nível também entram em `tools/planos.py` (flag `--realismo`)
quando aprovadas.

## Próximo teste
1. Refazer o cavaleiro com `realismo=hiper-realista · enquadramento=plano médio · complexidade=personagem alta, cenário
   média · criatividade=baixa`, comparando lado a lado com a referência do esqueleto.
2. Refazer a cena de plano geral como `realismo=realista` com os furos corrigidos (54, 55), para conferir que o plano geral
   continua bom.
