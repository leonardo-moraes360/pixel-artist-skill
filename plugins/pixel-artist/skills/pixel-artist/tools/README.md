# Ferramentas opcionais da skill pixel-artist

Scripts em Python (numpy, scipy, Pillow) para medir uma referência em vez de estimá-la a olho. Não são necessários para a skill funcionar.

| Script | Uso |
| --- | --- |
| `extract.py` | `python3 extract.py sprite.png prefixo --anchors rampas.json [--crop x0,y0]`: segmenta por material (âncoras = rampas da ficha), mede histograma de níveis, direção da luz, transições suaves, largura de banda e contorno por material. Os **marcos** (olhos, nariz, boca, botas) usam caixas calibradas para o experimento da raposa: ajuste as coordenadas para outro personagem. |
| `disc.py` | discriminador de estilo (regressão logística em patches 8×8, pesos em JSON) — use junto com `extract.py`. |
| `overlay.py` | sobrepõe a borda de um material da referência (magenta) e da versão gerada (ciano), com IoU e chamfer. |
| `zoom.py` | amplia lado a lado a mesma região da referência e da versão gerada. |

O modelo de visão completo (pixely) fica em `pixely/` na raiz do repositório.
