# Proposta (aprovada e aplicada): regras para ilustração de cena

**Status:** aprovada e aplicada ao `SKILL.md` (plugin 0.3.0) em 2026-11-29; ferramenta do item 24 em `tools/planos.py`.
**Origem:** lote de 10 gerações independentes do mesmo pedido (cavaleiro sentado sob uma árvore, campo florido, vila e
castelo ao fundo) com a skill 0.2.0 — `experiments/cavaleiro/`. Avaliação do dono: aprovou g01, g06, g08, g09, g10;
**vegetação muito boa; detalhamento, volume, sombra, desfoque e cenário fracos** no conjunto.
**Decisão de método:** reforçar a skill e o loop de verificação antes de buscar dados de treino. As cenas são desenhadas por
código seguindo a skill; o pixely é só verificador e foi treinado em sprites isolados, então mais dados para ele não
melhorariam o desenho. Dados novos entram como **referências medidas** (calibração dos números abaixo), não como treino.

## Diagnóstico

| Crítica | Causa na skill | Evidência |
|---|---|---|
| Detalhamento | §1: o padrão `médio` vale para sprite; as 10 gerações resolveram cena como `detalhe=médio` | `parametros` em `experiments/cavaleiro/skill-feedback.jsonl` |
| Desfoque | §6 Tiles só diz "background com parallax, menos saturado"; nada sobre contraste e detalhe caindo com a distância | contraste fundo/frente 0,48–1,08 nas gerações × 0,21 na referência CC0 (abaixo) |
| Volume e sombra | §6 trata volume e sombra de **peças de personagem**; não cobre sombra projetada no chão, oclusão de contato, volume de objetos de cenário | inspeção da folha `experiments/cavaleiro/comparativo.png` |
| Cenário | sem orçamento de detalhe por plano nem regra de ponto focal na cena | idem |

Medidas (`experiments/cavaleiro/medir_planos.py` → `medidas_planos.json`):
- gerações (fundo = faixa 20–45% da altura na metade direita; frente = 20% de baixo): razão fundo/frente de contraste
  0,48–1,08, saturação 0,25–0,67, detalhe 0,23–0,37. As razões **não separam** as aprovadas das rejeitadas: a crítica vale
  para o conjunto.
- referência CC0 (Superpowers Backgrounds, floresta, camada do meio × camada da frente): contraste 0,21, saturação 0,39,
  detalhe 0,17. **Uma referência só**: os números abaixo são provisórios até medir mais cenas com licença aberta.

## Itens propostos

### 20. Tipo de pedido: sprite × ilustração de cena (§1)
Quando o pedido é uma cena composta (vários planos, cenário, personagem como parte da composição), trate como **ilustração
de cena**: padrão `detalhe=alto`, resolução pela cena (ex.: 320×180 ou 256×144) e não pela altura do personagem, e declare
na linha de parâmetros `tipo=cena (N planos)`.

### 21. Perspectiva atmosférica = o "desfoque" do pixel art (§6, nova subseção Cena)
Pixel art não usa blur: a distância se mostra por **valor, contraste, saturação e quantidade de detalhe**.
- Cada plano mais distante: menos contraste, menos saturação, valores puxados para a cor do céu/névoa, menos tons por
  material (1–2 no plano mais distante), silhuetas simplificadas e sem textura de pixel a pixel.
- Contorno: só no primeiro e no segundo plano; planos distantes sem contorno ou com contorno na cor de sombra do próprio plano.
- Alvo inicial (a calibrar): no plano mais distante, contraste (desvio de L*) **≤ 0,5×** o do primeiro plano e densidade
  de detalhe (mudanças de cor por pixel) **≤ 0,5×**; saturação **≤ 0,6×**.

### 22. Orçamento de detalhe e ponto focal (§6 Cena)
- O detalhe mais fino e o contraste mais alto ficam no ponto focal (personagem) e no primeiro plano; o fundo recebe massas.
- O ponto focal tem o maior contraste de valor local da cena; nada no fundo compete com ele (ex.: castelo com contraste
  maior que o cavaleiro reprova).
- Vegetação (o que funcionou no lote): textura em aglomerados de 3–5 tons, variação de tamanho, flores multicoloridas
  espalhadas sem padrão regular — manter como referência para os outros materiais da cena.

### 23. Volume e sombra de cenário (§6 Cena)
- Toda forma de cenário com volume (copa, tronco, colina, torres, casas) tem lado de luz e lado de sombra coerentes com
  a luz da cena, com a mesma regra de massa de sombra das peças (§6).
- **Sombra projetada** no chão por personagem, árvore e objetos, na direção oposta à luz, em tom da rampa do chão.
- **Oclusão de contato:** escurecer onde objetos se tocam (costas no tronco, corpo na grama, base das casas e torres).
- Luz de recorte (rim light) opcional no ponto focal para separá-lo do fundo.

### 24. Checks de cena (§8)
Acrescentar ao painel: razões de contraste, saturação e detalhe por plano (alvos do item 21), contraste local do ponto
focal × maior contraste do fundo (item 22) e presença de sombra projetada (máscara de sombra sob personagem e árvore > 0).
Proposta de ferramenta: promover `experiments/cavaleiro/medir_planos.py` a `tools/planos.py`, com os planos dados por
máscara ou faixa e o resultado impresso como razão.

## Próximos passos
1. Calibrar os alvos do item 21 com mais cenas de licença aberta (camadas de parallax separadas: mais pacotes da
   Superpowers, OpenGameArt CC0/CC-BY), medindo com o mesmo script.
2. Novo lote com as regras aplicadas, mesmo pedido, para comparar com este.
3. SkillOpt: o log agora tem 23 casos (13 da raposa + 10 do cavaleiro), acima do mínimo de 20 da §9; rodar só com
   autorização e com uma parte separada para validação.
