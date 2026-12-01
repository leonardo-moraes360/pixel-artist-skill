from __future__ import annotations

import json
from pathlib import Path

from skillopt.datasets.base import SplitDataLoader


class PixelArtDataLoader(SplitDataLoader):
    """Lê <split>/tarefas.json: lista de {id, pedido, task_type, restricoes}."""

    def load_split_items(self, split_path: str) -> list[dict]:
        arq = Path(split_path) / 'tarefas.json'
        if not arq.exists():
            raise FileNotFoundError(f'sem tarefas.json em {split_path}')
        itens = json.loads(arq.read_text(encoding='utf-8'))
        return [{**it, 'id': str(it['id']), 'task_type': it.get('task_type', 'pixelart')} for it in itens]
