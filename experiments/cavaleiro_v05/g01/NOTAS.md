# Notas: cavaleiro_v05 / g01

## Parâmetros
`modo=realista (7,5 cab; cabeça 15 px) · detalhe=alto · res=cena 320×180 · tipo=cena (4 planos: campo florido / cavaleiro e árvore / meio-campo com caminho / colina, vila e castelo) · paleta=mestre própria, 64 cores · luz=sol baixo atrás da cena em (160,76), contraluz · criatividade=alta (variados: enquadramento, ponto de vista, momento e luz, clima de paleta, escala, padrão quebrado e detalhe narrativo; roteiro 1 de roteiro.py --seed 201)`

Suposições: não há guia de estilo nem referência, então a paleta, a resolução e a luz são da própria cena. O modo realista sai do padrão (*) da skill.

## Roteiro escolhido
Variante 1: diagonal forte da frente para o fundo, cavaleiro de frente olhando para fora da cena, entardecer em contraluz, complementar vermelho × verde com verde dominante, personagem grande (77 px sentado, 43% da altura) e árvore à direita.

Por que essa: as razões estão em `roteiros.md`. Em resumo, ela tem a silhueta mais forte (massas escuras contra o céu claro), o foco claro (cavaleiro grande com acento vermelho), boa leitura em cinza e a maior distância da solução óbvia. Também é a única variante cuja paleta reforça a grama esmeralda e o campo colorido do pedido, em vez de brigar com eles.

## Padrões quebrados (§6)
1. **Árvore e massa principal do lado direito**: era o padrão sorteado.
2. **Luz que não vem do alto à esquerda**: a luz é de contraluz, com o sol baixo atrás da cena. As frentes ficam em meio-tom, há recorte quente nas bordas voltadas para o ponto do sol e as sombras projetadas vêm na direção do observador. Como a luz é direcional, cada objeto se ilumina pelo lado voltado para o sol na tela: a colina e o castelo pela direita, o cavaleiro e a árvore pela esquerda.
3. **Caminho entrando pela lateral esquerda**, e não pela borda de baixo.
4. Cavaleiro de frente, e não de perfil para a direita.

## Detalhe narrativo
Uma flecha de penas vermelhas cravada no tronco, um palmo acima da cabeça (de x 258 a 267, y 86 a 91). A haste clara contrasta com a casca escura e a pena usa o vermelho da sobreveste. Ela conta que a luta acabou de acontecer e errou por pouco. O elmo largado na grama ao lado da bota apoia a leitura, mas é um adereço, não um segundo detalhe.

## Paleta (64 cores, quantizada por construção e conferida no PNG)
- Céu: S0 #2b2d5c, S1 #4a3f73, S2 #7a4f7f, S3 #b8607a, S4 #e3825f, S5 #f2a85a, S6 #f9d27a; sol SUN #fff0c0.
- Serras: R0 #9a6a86, R1 #b98490.
- Grama esmeralda (frente): G0 #0f3b33, G1 #14574a, G2 #1b7a5a, G3 #2a9a68, G4 #4dbb72, G5 #9fd36a.
- Grama com névoa crescente: D0–D2 #315f53 #377d61 #61b375 (16%); E0–E2 #556a5f #639572 #aeb973 (36%); F0–F1 #7f8472 #94a07c (58%). Cor da névoa: #c88c84.
- Colina e castelo: H0 #6a6370, H1 #727b7b, H2 #e8a164 (recorte); C0 #735e7a, C1 #8f7b96.
- Vila: V0 #7e4a52, V1 #b86a5c, V2 #9a8088, V3 #dcae8a.
- Caminho: P0 #5a3e3a, P1 #8a6248, P2 #b08458, P3 #d8a868.
- Casca e cabelo: B0 #2a1c24, B1 #4a2e2c, B2 #6e4634, B3 #b0663e.
- Copa contra a luz: O1 #6f9a48, O2 #c8b85a.
- Aço: M0 #232838, M1 #44506c, M2 #8290aa, M3 #aab6c6, M4 #d2d8de, M5 #ffe2b0 (brilho especular quente).
- Sobreveste: X0 #3e1424, X1 #6a1e2e, X2 #9a2834, X3 #cc4a40.
- Pele: K0 #5a3434, K1 #8a5040, K2 #c07a5a, K3 #eab088.
- Flores: FP #f2a0b8, FW #f4ecd8, FV0 #8a5ad0, FV1 #b48af0, FB0 #4a7ae0, FB1 #8ab8f8, mais as cores reaproveitadas X2/X3, S3–S6.
- Contorno: OUT #1a1420.

## Construção
- `gerar_cena.py` desenha, em ordem: céu (gradiente com dithering só na faixa entre tons, nuvens iluminadas por baixo), serras, chão (campo de valor com tufos de célula decrescente, 4/3/2/1 px, e névoa em 4 níveis com transição pontilhada), colina com sebes e bosques em 1 tom, castelo (muralha com ameias, 3 torres, torre de menagem, portão, janelas acesas, bandeira), vila (casas com a água do telhado voltada ao sol mais clara, igreja), meio-campo (sebes em perspectiva, árvores diminuindo ao longo do caminho), caminho, sombras projetadas e oclusão de contato, árvore (tronco com estrias, galhos e copa em aglomerados com buracos de céu), flecha, espada e cavaleiro.
- O cavaleiro sai da camada `bones` (juntas em `_dados.json`). Cada peça é uma cápsula ou elipse com campo de normal, sombreada por recorte do sol, preenchimento do céu e especular no aço, e quantizada por peça na rampa do material, com cotas de tom (massa de sombra de ~22–25%; peças com menos de 6 px usam no máximo 2 tons). Os detalhes (rosto, cruz, fivela, lâminas das ombreiras, viseira) são recortados pela máscara da peça. Há contorno interno aço sobre aço e contorno seletivo: do lado do sol, o tom mais escuro do material; do resto, OUT; limpeza pixel-perfect.
- Primeiro plano por cima: folhas altas na borda de baixo, tufos afundando o contato do cavaleiro e flores de 2, 4 e 5 px (cruz com miolo), multicoloridas, em espaçamento aleatório. Na sombra da árvore, as flores usam só o tom escuro.
- Continuidade entre planos: o caminho afina de 28 para 2 px até a vila; as árvores diminuem de raio 7 para 2,5 ao longo dele; as flores vão de 5 px a 2 e depois 1 px, com densidade decrescente; e as sebes afinam em perspectiva.

## Checks
Os números vêm de `checks.json` e das saídas abaixo.
- **Paleta**: PNG RGB opaco, 64 cores distintas, 0 fora da paleta mestre, 0 pixels semitransparentes.
- **`planos.py cena.png --fundo 60,30,130,95 --foco 212,99,292,173 --perfil`**: a caixa do fundo pega castelo e colina, e a do foco pega o cavaleiro.
  - fundo/frente: contraste 0,47× (alvo 0,3–0,5), saturação 0,52× (≤ 0,6) e detalhe 0,45× (0,25–0,5). Todos passam.
  - Contraste do foco (19,7) ≥ contraste do fundo (8,3): passa.
  - Perfil por faixa de 15 px: 0,271, 0,305, 0,424, 0,357, 0,263, 0,300, 0,447, 0,455, 0,560, 0,605, 0,697, 0,795. O salto máximo é 0,58 log2, entre as faixas 5 e 6 (alvo ≤ 0,6): passa. Do horizonte (faixa 4) para a frente, o perfil sobe de forma monotônica. As faixas 0–3 ficam acima do horizonte (céu, copa e castelo); a faixa 2 sobe por causa das ameias e da copa.
- **Pose pelos ossos** (overlay em `cena_ossos_x4.png`: ossos em ciano, linha de ação em magenta, juntas em amarelo, apoios em laranja):
  - Linha de ação: a coluna curva 3 px contra o apoio no tronco, e a cabeça inclina 4°.
  - Ângulos: joelho direito 71,6°, joelho esquerdo 90,4° (os dois na faixa de 60–120°), cotovelo direito 95,4°, cotovelo esquerdo 119,9°.
  - Segmentos: todos ficam a ±1 px do cânone já com o escorco declarado. Cabeça 15/15, ombros 30/30, fossa do pescoço 20/20, topo–pelve 56/55,8 (tronco recostado, ×0,93), coxa direita 19,8/20,4 (vem para a câmera, ×0,68), canela direita 26,8/26,2, coxa esquerda 21,6/21,3 (×0,71), canela esquerda 13,3/13,1 (volta para a câmera, ×0,5), braço direito 12,2/12 (×0,5), antebraço direito 14/14, braço esquerdo 20,6/20,6, antebraço esquerdo 13,9/13,9.
  - Apoios encostando: costas no tronco (30 px de contato), pelve no chão, cotovelo direito sobre o joelho (10 px), mão esquerda sobre a coxa (26 px), pés no chão, oclusão de contato sob o corpo e as raízes.
  - Assimetria: um joelho erguido e o outro caído; um braço no joelho e o outro na coxa.
- **Contorno**: 397 px, 0 cantos em L (limite de 2%).
- **Silhueta**:
  - Maior cor dentro da silhueta é M1, com 19% (limite de 40%).
  - Há 237 px "cercados" em 2 regiões. São os espaços negativos entre os braços e o tronco e entre a perna erguida e a sobreveste, por onde aparecem a casca e a grama. São intencionais, porque numa cena opaca não há transparência.
- **Valor (ΔL\* entre bases adjacentes)**: aço × sobreveste 24,2; pele × cabelo 35,6; aço × casca 37,2; sobreveste × casca 13,0; aço × grama 14,0; pele × gorjal 23,8; tronco × céu 42. Todos ≥ 12.
- **Pixels soltos em área plana**:
  - Acima do horizonte sobram 8, todos de 1 px intencionais: janelas acesas do castelo e luzes da vila. O chuvisco de dithering do céu e da copa foi limpo.
  - No meio-campo há 156 e na frente 22. São flores de 1 px e pontas de tufo, a textura intencional que carrega o motivo decrescente.
- **Sombra projetada**: árvore e cavaleiro projetam 2.593 px de sombra para a frente e para a direita. A oclusão de contato sob o cavaleiro está presente, e as árvores médias também projetam sombra.
- **pixely v0.2 (`runs/v02`)**: só a classe `reamostrado` vale em cena opaca, e deu 0,014 (perto de 0, ou seja, "parece pixel art"). As demais classes saem da distribuição numa cena e não foram usadas como juiz.

## Arquivos
- `cena.png`: nativa, 320×180.
- `cena_x4.png`: 4×, nearest.
- `cena_ossos_x4.png`: recorte do cavaleiro com os ossos.
- `painel_x2.png`: cor, silhueta preta e cinza.
- `miniaturas.png` e `miniatura_[1-4].png`.
- `roteiros.md`, mais `roteiro_saida.txt` e `roteiros.json` (saída do `roteiro.py`).
- Scripts: `gerar_cena.py` (gerador), `miniaturas.py` e `checks.py`. Gerado com `pixely/.venv/bin/python -I`.
- Intermediários dos checks: `_dados.json`, `_dist_tons.json` e `_*.npy`.

## Limitações
- Não há `.aseprite`, camadas em PNG nem `build.lua`. Os ossos existem como juntas no código e no overlay, mas não como camada exportada.
- Não há referência, então não houve ficha, discriminador nem comparação por região. O pixely foi o único verificador automático, e só pela classe `reamostrado`.
- O sombreamento por cotas garante volume e massa de sombra em todas as peças, mas o rosto (13 px de largura) ficou simples: olhos fechados de 2 px, nariz e boca de 1 a 3 px.
- O elmo no chão lê como elmo com pluma a 4×. No tamanho nativo ele é pequeno.
- O registro no log de aprimoramento (§9, `skill-feedback.jsonl`) não foi feito, porque a instrução era não alterar arquivos fora desta pasta e o usuário não deu feedback nesta geração.
