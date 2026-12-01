# Estudos do pixely em Python (histórico)

Scripts de avaliação que usavam a inferência Python do crítico (`predict.py`), substituída pelo binário `pixely`
(Go, ONNX) em 2026-12. Ficam como registro dos estudos de higiene (`avaliar_higiene.py`) e de sinteticos
(`avaliar_sinteticos.py`), cujos números estão no `treino/MODEL_CARD.md`.

Para rodar de novo: `pip install -e "treino[treino]"` na raiz do repositório, baixe os pesos da Release
`pesos-historicos` para `treino/runs/` e execute daqui (`python3 avaliar_higiene.py ...`), sem `-I`.
