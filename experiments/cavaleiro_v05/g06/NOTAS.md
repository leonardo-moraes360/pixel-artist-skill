# Cavaleiro sob a árvore: g06 (skill pixel-artist 0.5.0)

## Parâmetros
`modo=realista (7,5 cab, cabeça 8 px) · detalhe=alto · res=cena 320×180 · tipo=cena (4 planos: campo florido / prado com árvore e cavaleiro / campos e vila / colina com castelo) · paleta=mestre própria, 64 cores · luz=sol baixo vindo da DIREITA, por baixo das nuvens de tempestade · criatividade=alta (variados: enquadramento, ponto de vista, momento/luz, clima de paleta, escala, detalhe narrativo)`

Suposições declaradas: não há guia de estilo no repositório, então paleta, luz e resolução são desta cena. O pedido
fixa a grama esmeralda, o campo florido colorido, a árvore no 2º plano, o caminho até a vila no último plano e o castelo no topo.

## Roteiro escolhido
V2 de `roteiro.py --seed 206`: horizonte alto com chão dominante (horizonte em y=62, 34% da altura); cavaleiro de frente,
olhando para fora da cena; o instante pouco antes da chuva, com céu escuro e chão iluminado; complementar laranja × azul;
personagem médio. Por que este: leitura em cinza mais forte das quatro miniaturas, castelo recortado contra o rasgo de luz,
chão de sobra para o que o pedido pede e a maior distância da solução óbvia. Detalhes em `roteiros.md`.

## Detalhe narrativo
Uma **flecha de penas vermelhas cravada no tronco, a um palmo da cabeça** dele (x 104–113, y 95–100), com a casca rachada
onde ela entrou. Veio pela direita, do lado do caminho. Ele tirou o elmo (largado na grama sob a mão), fincou a espada ao
lado e só agora se sentou: escapou por pouco. Lê no tamanho nativo e fica fora da silhueta do cavaleiro.

## Padrões quebrados (§6)
1. **Horizonte fora do meio** (sorteado pelo roteiro): está em 34% da altura, e o chão ocupa dois terços da cena.
2. **Luz vinda da direita**, e não do alto à esquerda: é o sol baixo do rasgo de nuvens atrás do castelo. Lado de luz à
   direita em todas as peças, sombras projetadas para a esquerda (cavaleiro, árvore, arvoretas) e bordas de nuvem acesas.
3. **Caminho entrando pela lateral direita** (y 105–135), e não pela borda de baixo; ele serpenteia e estreita até a vila.
- Não quebrado: a árvore continua na metade esquerda (tronco em x≈97, copa de x 15 a 180). Não chega a emoldurar a borda,
  mas também não troca de lado.

## Paleta mestre (64 cores, conferidas no PNG)
- Céu de tempestade S0–S5 (1c2036 → 8a8c9e) e bordas de nuvem acesas C1 b49f86, C2 e6c48e.
- Colina H0–H2, castelo K0–K2, vila V0/V1 (paredes) e R0/R1 (telhados): enevoados, puxados para a cor do céu.
- Campos enevoados G0–G2. Esmeralda E0–E5 (0a3328 → 86de8c; base E2 18744a e E3 22955a).
- Caminho P0–P3 e PF (o PF é o caminho ao longe). Casca B0–B3. Copa T0–T4.
- Aço A0–A5 (sombra fria 1b2034 → brilho especular quente f6e8c8). Sobreveste laranja O0–O3 (o acento saturado do foco). Pele K_s0–K_s2.
- Flores: Fr0/Fr1, Fy0/Fy1, Fv0/Fv1, Fw1, Fp1, Fb1 (mais O1/O3). Contorno OL 110d18.

## Checks
| Check | Resultado |
| --- | --- |
| Cores distintas / fora da paleta | 64 / 0 |
| Semitransparência | 0 px (PNG RGB, opaco) |
| Maior cobertura de uma cor | 18,8% (≤ 40%) |
| Silhueta do cavaleiro: buracos | 0 (3 frestas entre peças fechadas como sombra interna A0) |
| Cantos em L na borda do cavaleiro | 0,0% (≤ 2%) |
| Chuvisco em área plana | 5 px, todos dentro da caixa protegida do castelo (janelas de 1 px e flâmula, detalhe intencional). Fora dela: 0 (limpeza automática no fim do script) |
| Valor entre materiais adjacentes (L* da base) | aço 60,4 × sobreveste 37,2 (Δ23) × tronco 20,5 (Δ40) × grama 43,0 (Δ17); pele 69,6 × gorjal A2 41 (Δ29); sobreveste × tronco Δ17 |
| `planos.py --fundo 228,12,288,60` (colina + castelo) | contraste 0,48× ✔ (0,3–0,5), detalhe 0,47× ✔ (0,25–0,5), saturação 0,34× ✔ (≤ 0,6) |
| Ponto focal × fundo | contraste 19,3 × 7,6 ✔ |
| `planos.py --perfil` (12 faixas) | salto máximo 0,54 log2 (faixas 3→4: céu/copa → serra/vila) ✔ ≤ 0,6; perfil 0,32 · 0,37 · 0,31 · 0,36 · 0,52 · 0,51 · 0,58 · 0,49 · 0,69 · 0,76 · 0,77 · 0,83, crescendo do horizonte para a frente, com duas quedas pequenas (faixa 2: céu sob a copa; faixa 7: prado logo atrás do cavaleiro) |
| `planos.py` com a caixa padrão (20–45% da altura) | contraste 0,78× e detalhe 0,54× **não passam**: a faixa padrão pega a copa da árvore do 2º plano e o céu, o caso que o próprio script manda evitar passando a caixa certa. Registro como ressalva |
| Continuidade entre planos | caminho que estreita de ~25 px a 1 px até o portão da vila; fileira de arvoretas ao longo dele, de r=4 a r=1,3; flores que vão de cruz de 5 px a 2 px, depois a 1 px e por fim viram textura G2; tufos de 3 → 2 → 1 px |
| Transição entre planos | limites das bandas de chão ondulados (ruído), com dithering só na faixa de encontro; névoa contínua `14/(y−60)` |
| Sombra projetada | cavaleiro (no chão e no tronco à esquerda dele), copa e tronco (mancha longa à esquerda), arvoretas do meio-fundo; oclusão de contato sob a pelve, os pés, o elmo e as casas |
| pixely v0.2 (`runs/v02`) | reamostrado 0,013 (parece pixel art ✔). As outras classes ficam fora da distribuição em cena opaca (§8) e não há versão anterior para leitura relativa |

### Pose pelos ossos (`ossos_x8.png`, `checks.json`)
- Cânone: cabeça 8 px; ombros 16 px (= 2 cab ✔); topo até a pelve 32 px (= 4 cab ✔); fossa do pescoço a 11 px (alvo 10,7 ✔).
- Linha de ação: pelve → peito → pescoço → cabeça, uma curva suave (desvio de 1,5 e 0,7 px da reta), com a cabeça
  inclinada para trás contra o tronco.
- Ângulos: joelho dobrado 62° ✔ (faixa 60–120); cotovelo direito 67° (antebraço largado sobre o joelho); cotovelo esquerdo
  137° (mão apoiada no elmo); perna estendida com joelho a 154° (levemente dobrado, apontando para a câmera); quadril aberto.
  Nenhum membro reto e paralelo a outro.
- Escorço: coxa e canela estendidas com 9,2 e 7,6 px (cânone em pé: 16); braço direito com 5,4 px, porque aponta para a
  frente até o joelho. A perna dobrada fica perto do cânone (17,2 e 15,7).
- Contatos: pelve no chão (y 136) na base do tronco (y 138); costas no tronco (pescoço em x 97, dentro do tronco x 84–110);
  pés abaixo da pelve; mão a 4 px do centro do elmo, ou seja, sobre a calota. Oclusão de contato E0 em volta do corpo.
- Assimetria e sobreposição: um joelho erguido e uma perna estendida; um braço sobre o joelho e o outro descendo até o elmo.
  Contorno interno A0 na borda de sombra da peça da frente. Espaço negativo entre a canela erguida e o corpo.

## Arquivos
- `cena.png` (320×180, nativa) · `cena_x4.png` (4× nearest) · `miniaturas.png` · `roteiros.md`
- `gerar_cena.py` (gerador; pinta direto em índices da paleta) · `gerar_miniaturas.py` · `checks.py` (+ `checks.json`, `planos.json`, `pixely.json`)
- Auxiliares: `ossos_x8.png` (camada de ossos sobre o cavaleiro), `painel_x4.png` (cor / silhueta preta / cinza do foco), `cena_cinza_x2.png`, `_uniao.npy` (máscara do cavaleiro, usada pelo `checks.py`)

## Limitações
- Não há `.aseprite` nem camadas exportadas: a camada `bones` existe só como overlay em PNG.
- O rosto tem 7×8 px. Olhos, sobrancelhas, nariz e boca são pixels únicos e leem como rosto, mas sem expressão.
- O meio-fundo (campos) ainda sai um pouco listrado, em faixas horizontais de parcelas.
- O prado do 2º plano é denso: 14% de pixels isolados (textura de tufos e flores), sem chuvisco em área plana.
- Rodada única: não há versão anterior, então a leitura relativa do crítico e o log de feedback (§9) ficam por fazer, porque esta pasta não pode tocar `docs/`.
