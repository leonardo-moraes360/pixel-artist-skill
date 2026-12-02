#!/bin/bash
# Mede um lote da síntese 3D num catálogo pequeno. Uso:
#   SINTESE=<pasta com sintese3d_local/ e bin/pixely> experiments/sintese3d_desempenho/medir.sh <scripts> <catalogo.json> <saida> [opções extras do lote.py]
# <scripts>: pasta com lote.py/render.py/... (treino/pixely/sintese3d, ou uma cópia da versão antiga via git show).
# Depois: python experiments/sintese3d_desempenho/cmp_lote.py <saida_antiga> <saida_nova>
set -e
scripts=$1; cat=$2; out=$3; shift 3; S=${SINTESE:?defina SINTESE}
rm -rf "$out"; export PIXELY_CACHE=off; t0=$(date +%s.%N)
"$S/sintese3d_local/.venv/bin/python" "$scripts/lote.py" "$cat" "$out" --raiz "$S/sintese3d_local" --alturas 48 56 62 --gpu \
  --clarear 1.8 --saturar 1.3 --cores-sorteio 20 36 --pixely "$S/bin/pixely" "$@" > "$out.stdout" 2>&1
echo "parede=$(echo "$(date +%s.%N)-$t0" | bc)s $(tail -1 "$out.stdout")"
