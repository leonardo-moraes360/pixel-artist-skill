# g05: cavaleiro sob a árvore, antes da chuva

## Parâmetros resolvidos

`modo=realista · detalhe=alto · res=320×180 (cavaleiro sentado ~46 px, cabeça 10 px) · tipo=cena (4 planos: flores / cavaleiro+árvore / prado+caminho / vila+colina+castelo) · paleta=mestre própria (69 cores) · criatividade=alta · variado: enquadramento, ponto de vista, luz, clima de paleta, escala, detalhe narrativo`

Não há guia de estilo de projeto, então a paleta e a luz foram definidas nesta cena. Cena opaca, alfa 255 em todos os pixels.

## Fluxo

1. `roteiro.py --seed 105 --n 4` sorteou 4 roteiros (ver `roteiros.md`).
2. Fiz miniaturas de silhueta e valor (`miniaturas.py` → `miniaturas.png`).
3. Escolhi pelos critérios da skill, sem esperar o usuário (ele não responde nesta geração).
4. `gerar_cena.py` gera `cena.png`, `cena_x4.png` e `mascaras.npz`. `checks.py` gera `checks.json` e `painel.png` (cor / silhueta preta / cinza). `pixely_v02.json` traz a saída do crítico.

Para reproduzir: `pixely/.venv/bin/python -I gerar_cena.py && pixely/.venv/bin/python -I checks.py`.

## Roteiro escolhido: V2, "Antes da chuva"

Critérios da §2.7:
- **Silhueta legível:** o perfil sentado com o joelho erguido lê contra o prado claro. O elmo e a pluma se destacam do tronco escuro.
- **Ponto focal claro:** o maior contraste local está no cavaleiro (aço com brilho especular e contorno), e o tabardo vermelho é o acento complementar ao verde. O céu escuro empurra o olhar para o chão iluminado.
- **Leitura em cinza:** céu escuro, chão claro, castelo em valor médio e cavaleiro com o extremo de claro e escuro.
- **Distância da solução óbvia:** a luz não vem do alto à esquerda, o personagem olha para a esquerda e há tempestade em vez de dia limpo.
- **Fidelidade ao pedido:** é o único roteiro que mantém o esmeralda dominante e o campo florido grande no primeiro plano.

Por que não as outras: V1 com paleta âmbar brigava com a grama esmeralda. Em V3 o cavaleiro ficava ilegível (cerca de 15 px). V4 usava o detalhe que é o próprio exemplo da skill.

## Detalhe narrativo

O escudo amassado está encostado no tronco, à direita do cavaleiro. A hera sobe pela borda e uma papoula vermelha brota da rachadura que sai do amassado. O escudo foi largado depois da batalha e ficou ali tempo suficiente para a planta crescer. O cavaleiro olha para o castelo, para casa, enquanto a chuva chega. O detalhe ocupa cerca de 20×28 px, lê no tamanho nativo (vermelho sobre a casca escura) e fica fora do ponto focal.

## Padrões quebrados (§6)

1. **Luz vinda da direita** (direita, um pouco de cima e da frente), em vez do alto à esquerda. As sombras projetadas vão para a esquerda.
2. **Personagem virado para a esquerda**, olhando para o castelo.
3. **Árvore e massa principal do lado direito**, em vez de emoldurar a esquerda.
4. **Caminho entrando pela lateral esquerda**, e não pela borda de baixo. Ele serpenteia até a vila e sobe em zigue-zague até o portão.

## Paleta (69 cores, todas usadas, nenhuma fora da mestre)

| Rampa | Tons | Uso |
| --- | --- | --- |
| contorno | 1 | (24,22,34): contorno do lado da sombra e fresta da viseira |
| céu | 5 | ardósia de tempestade, mais a fresta clara no horizonte direito |
| colina | 3 | colina e mata distante (frios, pouco saturados) |
| pedra | 3 | castelo, puxado para a cor do céu (perspectiva atmosférica) |
| telhado / casa | 2 / 2 | vila e telhados cônicos das torres |
| campo longe / prado | 3 / 4 | retalhos de lavoura e prado médio |
| esmeralda | 5 | chão perto e primeiro plano (o mais saturado dos verdes) |
| caminho | 3 | terra (2 tons no trecho distante) |
| casca / folha | 4 / 5 | tronco e copa em aglomerados |
| aço + brilho | 5 + 1 | armadura (brilho especular pontual) |
| tabardo | 4 | tabardo, pluma e bandeira do castelo |
| couro / escudo / ouro | 2 / 3 / 2 | bainha, cinto, campo do escudo e banda heráldica |
| flores | 6 × 2 | amarela, branca, violeta, azul, rosa e vermelha (a papoula usa a vermelha) |

O sombreamento é calculado em float por peça e quantizado na rampa da própria peça. A imagem final é montada direto em índices da paleta.

## Checks (`checks.json`)

| Check | Resultado |
| --- | --- |
| Paleta | 69 cores distintas, 0 px fora da paleta mestre |
| Alfa | só 255 (cena opaca, sem semitransparência) |
| Área chapada | a cor mais frequente cobre 11,3% da cena e 19,1% do cavaleiro (limite ~40%) |
| Valor entre materiais adjacentes (ΔL*, mínimo 12) | aço×tabardo 15,0 · aço×casca 28,6 · aço×esmeralda 14,1 · tabardo×casca 13,6 · escudo×casca 18,3 · escudo×ouro 27,2 · folha×casca 13,6: todos passam |
| Linhas | cantos em L na linha de contorno do cavaleiro: 1/126 = 0,8% (limite 2%) |
| Sombra projetada | presente sob o cavaleiro (124 px no tom esmeralda mais escuro), sob o tronco, sob a copa (no prado) e no contato escudo/chão e costas/tronco |
| Pixels isolados | céu 0 · fundo 12 (janelas do castelo, intencionais) · árvore 11 · cavaleiro 22 (brilhos e respiros do elmo) · escudo 36 (hera) · campos 163 e frente 794 (flores e lâminas de grama, textura intencional). Rodei limpeza de chuvisco no céu, na colina e na copa. |
| Buracos na silhueta do cavaleiro | 63 px. Não são defeito: é o espaço negativo entre a perna erguida, a perna estendida e o tronco, onde aparece a grama. O check foi feito para sprites isolados. |
| pixely v0.2 (`runs_v2/final/w64_d4`) | `reamostrado` = 0,006, ou seja, parece pixel art (é a única classe que vale para cena opaca, §8.4). A categoria lida foi "cenario" (0,75). As demais classes ficam fora da distribuição em cena e não foram usadas como juiz. Não há versão anterior para comparação relativa. |

### `planos.py` (perspectiva atmosférica e ponto focal)

Caixa certa do fundo: o plano mais distante é colina + castelo + vila (`--fundo 66,12,160,100`). Primeiro plano: `--frente 152,180`. Foco: a caixa do cavaleiro, `--foco 214,102,257,148`.

```
planos.py cena.png --frente 152,180 --fundo 66,12,160,100 --foco 214,102,257,148
frente: contraste 18.50  saturação 39.66  detalhe 0.853
fundo:  contraste  9.20  saturação 10.60  detalhe 0.195
razões fundo/frente: contraste 0.50 (≤0.5 ok) · saturação 0.27 (≤0.6 ok) · detalhe 0.23 (≤0.5 ok)
foco: contraste 19.84 ≥ fundo 9.20 (ok)
```

- Caixa mais justa (`--fundo 70,20,156,100`, com menos céu entre as torres): contraste 0,48, saturação 0,25, detalhe 0,25. Tudo passa.
- O contraste está **no limite** (0,497 antes do arredondamento). Para chegar lá, o castelo foi puxado para a cor do céu e os escuros do céu foram clareados.
- A faixa padrão larga (`0,40,320,100`) dá contraste 0,61 e falha. Ela inclui tronco e copa, que estão no segundo plano e não no fundo, por isso não é a caixa certa para esta composição.

## O que não foi feito ou fica pendente

- O registro em `docs/arte/skill-feedback.jsonl` (§9) não foi feito: a regra é escrever só nesta pasta, e ainda não há feedback do usuário.
- Sem camadas `.aseprite` nem a camada `bones`: é uma ilustração gerada por código, não um sprite animável.
- A manopla direita quase se funde com a joelheira, e a mão não lê como mão a 1×.
- O contraste fundo/frente passa só no limite (0,50).
- As miniaturas não foram mostradas ao usuário antes de escolher, porque ele não responde nesta geração. A escolha seguiu os critérios declarados acima.
