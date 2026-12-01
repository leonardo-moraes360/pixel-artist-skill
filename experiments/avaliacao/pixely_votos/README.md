# Teste: o pixely separa as cenas que o dono aprovou?

Antes de usar o pixely como juiz num loop revisor + regenerador, o teste mede se alguma classe dele (ou do perfil de
profundidade) acompanha os votos do dono nas 30 cenas do cavaleiro: `experiments/cavaleiro/`, `cavaleiro_criativo/` e
`cavaleiro_v05/`, com 14 aprovadas e 16 não escolhidas.

```bash
pixely/.venv/bin/python -I experiments/avaliacao/pixely_votos/testar.py    # grava resultado.json
```

AUC = chance de uma cena aprovada ter valor maior que uma não escolhida (0,5 = acaso). O p vem de 2.000 permutações dos votos
**dentro de cada lote**, porque o dono vota comparando as 10 cenas de um lote.

| medida | aprovadas | outras | AUC | p | AUC por lote (0.2.0 / 0.4.0 / 0.5.0) |
|---|---|---|---|---|---|
| limpo | 0,096 | 0,099 | 0,50 | 0,97 | 0,70 / 0,12 / 0,52 |
| flat | 0,217 | 0,223 | 0,46 | 0,71 | 0,28 / 0,48 / 0,58 |
| pillow | 0,177 | 0,166 | 0,53 | 0,65 | 0,52 / 0,64 / 0,58 |
| bandas | 0,261 | 0,264 | 0,50 | 0,98 | 0,44 / 0,56 / 0,42 |
| chuvisco | 0,161 | 0,158 | 0,52 | 0,80 | 0,60 / 0,36 / 0,50 |
| contorno preto | 0,074 | 0,077 | 0,43 | 0,42 | 0,38 / 0,24 / 0,58 |
| reamostrado | 0,012 | 0,013 | 0,49 | 0,93 | 0,54 / 0,42 / 0,48 |
| salto entre planos (`perfil_planos.py`) | 1,14 | 1,01 | 0,60 | 0,22 | 0,40 / 0,76 / 0,69 |
| piso do fundo (`perfil_planos.py`) | 0,46 | 0,54 | 0,33 | 0,07 | 0,36 / 0,20 / 0,44 |

## Conclusão

- Nenhuma classe do pixely separa as aprovadas: todas ficam com AUC entre 0,43 e 0,53, e por lote o sinal troca de lado.
- As 30 cenas têm a mesma higiene (reamostrado ≈ 0,01 em todas). O pixely não tem defeito para separar; o voto do dono
  depende de outras coisas (vegetação, composição, pose, integração entre planos).
- As métricas de cena também não acompanham o voto dentro do lote. Elas medem bem a mudança **entre** versões da skill
  (salto ≤ 0,6 em 0/10 → 10/10), não a preferência entre cenas de uma mesma versão.
- Uso decidido: o pixely fica no loop como **guarda de higiene** (barra regressão de borrão, reamostragem, chuvisco), não como
  juiz de qualidade. O juiz de gosto continua sendo o voto do dono, com cada crítica virando um check medido. Um
  classificador de preferência só faz sentido com bem mais votos (~100).
