Adapte `pixely/pixely/report.py` ao crítico multirrótulo do pixely v0.4, sem quebrar runs antigos (v0.1-v0.3).

Contexto: no v0.4 o result.json de um run tem `res['val_critic']` (e `test_critic`, se houver) SEM a chave 'cm'; em vez disso traz
'f1' (lista, um valor por defeito na ordem de meta['defeitos'][1:], ou seja SEM 'limpo'), 'f1_limpo', 'acc_limpo', 'suporte'.
A lista de defeitos e se o run é multirrótulo vêm do checkpoint: `meta, _ = load_checkpoint(os.path.join(run, 'best_critic.pt'))`
(função em pixely/train.py), campos meta['defeitos'] e meta.get('multirrotulo'). Em runs antigos meta['defeitos'] pode faltar:
use `DEFEITOS` de pixely.corrupt como hoje.

Mudanças:
1. `val_f1_critic_por_classe`: para multirrótulo, zip(meta['defeitos'][1:], f1) e acrescente 'limpo': f1_limpo. Para antigos, como hoje mas
   com a lista de defeitos do meta quando existir.
2. No painel do crítico: se a avaliação tiver 'cm', mantenha a matriz de confusão como hoje; se não tiver (multirrótulo), desenhe um
   gráfico de barras horizontais do F1 por defeito (incluindo 'limpo'), com o valor escrito em cada barra, xlim 0-1.
3. Mantenha todo o resto igual. Não use bibliotecas novas.
Devolva o arquivo completo pixely/pixely/report.py.
