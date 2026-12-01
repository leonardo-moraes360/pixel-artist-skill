#!/usr/bin/env python3
"""Banco de dados do sistema de VOTO CEGO do 'gosto aprendido'.

Tabelas: itens (id, lote, descricao, asset, ref, origem, criado_em) e
votos (item_id, votante, nota 0..3, criado_em). Imagens copiadas para
<dados>/imagens/<item_id>_<asset|ref>.png.

A pasta de dados vem da variável de ambiente GOSTO_DADOS (lida em tempo de
chamada) ou de experiments/avaliacao/gosto/dados por padrão.
"""
import json
import math
import os
import shutil
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path

NOMES = ['ruim', 'razoável', 'bom', 'excelente']
_BASE = Path(__file__).resolve().parent
_PNG_SIG = b'\x89PNG'


def _dados():
    """Pasta de dados (GOSTO_DADOS ou padrão), lida a cada chamada."""
    env = os.environ.get('GOSTO_DADOS')
    if env:
        return Path(env)
    return _BASE / 'dados'


def _db_path():
    return _dados() / 'votos.db'


def _imagens_dir():
    d = _dados() / 'imagens'
    d.mkdir(parents=True, exist_ok=True)
    return d


def _agora():
    return datetime.now(timezone.utc).isoformat()


def conectar():
    """Abre (criando se necessário) o banco e devolve a conexão."""
    dados = _dados()
    dados.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(_db_path())
    conn.row_factory = sqlite3.Row
    conn.executescript('''
        CREATE TABLE IF NOT EXISTS itens (
            id TEXT PRIMARY KEY,
            lote TEXT,
            descricao TEXT,
            asset TEXT,
            ref TEXT NULL,
            origem TEXT,
            criado_em TEXT
        );
        CREATE TABLE IF NOT EXISTS votos (
            item_id TEXT,
            votante TEXT,
            nota INTEGER CHECK(nota BETWEEN 0 AND 3),
            criado_em TEXT,
            PRIMARY KEY(item_id, votante)
        );
    ''')
    return conn


def _validar_png(caminho):
    p = Path(caminho)
    if not p.is_file():
        raise FileNotFoundError(f'arquivo não encontrado: {caminho}')
    with open(p, 'rb') as f:
        if f.read(4) != _PNG_SIG:
            raise ValueError(f'não é um PNG válido: {caminho}')
    return p


def postar_item(asset_path, ref_path=None, lote='', descricao='', origem=''):
    """Copia os PNGs para a pasta de dados e registra o item. Devolve o id."""
    asset_path = _validar_png(asset_path)
    ref_path = _validar_png(ref_path) if ref_path else None

    item_id = uuid.uuid4().hex[:12]
    imagens = _imagens_dir()

    asset_dest = imagens / f'{item_id}_asset.png'
    shutil.copyfile(asset_path, asset_dest)
    ref_dest = None
    if ref_path is not None:
        ref_dest = imagens / f'{item_id}_ref.png'
        shutil.copyfile(ref_path, ref_dest)

    conn = conectar()
    conn.execute(
        'INSERT INTO itens(id, lote, descricao, asset, ref, origem, criado_em) VALUES (?,?,?,?,?,?,?)',
        (item_id, lote, descricao, asset_dest.name,
         ref_dest.name if ref_dest else None, origem, _agora())
    )
    conn.commit()
    conn.close()
    return item_id


def votar(item_id, votante, nota):
    """Insere ou atualiza o voto (upsert). Nota deve ser inteiro 0..3."""
    if isinstance(nota, bool) or not isinstance(nota, int) or not (0 <= nota <= 3):
        raise ValueError('nota deve ser um inteiro entre 0 e 3')
    conn = conectar()
    row = conn.execute('SELECT id FROM itens WHERE id=?', (item_id,)).fetchone()
    if row is None:
        conn.close()
        raise ValueError(f'item inexistente: {item_id}')
    conn.execute('''
        INSERT INTO votos(item_id, votante, nota, criado_em) VALUES (?,?,?,?)
        ON CONFLICT(item_id, votante) DO UPDATE SET nota=excluded.nota, criado_em=excluded.criado_em
    ''', (item_id, votante, nota, _agora()))
    conn.commit()
    conn.close()


def pendentes(votante):
    """Itens sem voto do votante (lista de dicts)."""
    conn = conectar()
    rows = conn.execute('''
        SELECT i.* FROM itens i
        WHERE NOT EXISTS (SELECT 1 FROM votos v WHERE v.item_id=i.id AND v.votante=?)
        ORDER BY i.criado_em
    ''', (votante,)).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def item(item_id):
    """Retorna o item como dict, ou None."""
    conn = conectar()
    row = conn.execute('SELECT * FROM itens WHERE id=?', (item_id,)).fetchone()
    conn.close()
    return dict(row) if row else None


def _ranks(vals):
    """Ranks com média em empates (1..n)."""
    order = sorted(range(len(vals)), key=lambda i: vals[i])
    r = [0.0] * len(vals)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and vals[order[j + 1]] == vals[order[i]]:
            j += 1
        avg = (i + j) / 2.0 + 1.0
        for k in range(i, j + 1):
            r[order[k]] = avg
        i = j + 1
    return r


def _spearman(a, b):
    n = len(a)
    if n < 2:
        return 0.0
    ra, rb = _ranks(a), _ranks(b)
    ma, mb = sum(ra) / n, sum(rb) / n
    num = sum((ra[i] - ma) * (rb[i] - mb) for i in range(n))
    da = math.sqrt(sum((x - ma) ** 2 for x in ra))
    db = math.sqrt(sum((x - mb) ** 2 for x in rb))
    if da == 0.0 or db == 0.0:
        return 0.0
    return num / (da * db)


def _estatisticas(pares):
    """pares: lista de (nota_dono, nota_classificador)."""
    K = 4
    n = len(pares)
    matriz = [[0] * K for _ in range(K)]
    for a, b in pares:
        matriz[a][b] += 1
    if n == 0:
        return {
            'n': 0,
            'concordancia_exata': 0.0,
            'concordancia_pm1': 0.0,
            'kappa_ponderado': 0.0,
            'spearman': 0.0,
            'matriz': matriz,
        }
    exata = sum(1 for a, b in pares if a == b) / n
    pm1 = sum(1 for a, b in pares if abs(a - b) <= 1) / n

    # Kappa de Cohen ponderado quadrático
    w = [[(i - j) ** 2 / (K - 1) ** 2 for j in range(K)] for i in range(K)]
    po = sum(w[i][j] * matriz[i][j] / n for i in range(K) for j in range(K))
    row = [sum(matriz[i]) / n for i in range(K)]
    col = [sum(matriz[i][j] for i in range(K)) / n for j in range(K)]
    pe = sum(w[i][j] * row[i] * col[j] for i in range(K) for j in range(K))
    kappa = 1.0 - po / pe if pe > 0 else 0.0     # pesos de DISCORDÂNCIA: kappa = 1 - sum(w*O) / sum(w*E)

    spearman = _spearman([a for a, _ in pares], [b for _, b in pares])

    return {
        'n': n,
        'concordancia_exata': exata,
        'concordancia_pm1': pm1,
        'kappa_ponderado': kappa,
        'spearman': spearman,
        'matriz': matriz,
    }


def resultados(votante_a='dono', votante_b_prefixo='classificador:'):
    """Estatísticas de concordância entre o dono e os classificadores.

    Só considera itens com voto do dono E de um classificador. Devolve
    estatísticas agregadas (sobre todos os pares item×classificador) e um
    detalhe por classificador.
    """
    conn = conectar()
    rows = conn.execute('''
        SELECT item_id, votante, nota FROM votos
        WHERE votante=? OR votante LIKE ?
    ''', (votante_a, votante_b_prefixo + '%')).fetchall()
    conn.close()

    dono = {}
    classificadores = {}
    for r in rows:
        if r['votante'] == votante_a:
            dono[r['item_id']] = r['nota']
        else:
            classificadores.setdefault(r['votante'], {})[r['item_id']] = r['nota']

    por = {}
    pares_todos = []
    for votante, votos in classificadores.items():
        pares = [(dono[iid], nota) for iid, nota in votos.items() if iid in dono]
        por[votante] = _estatisticas(pares)
        pares_todos.extend(pares)

    top = _estatisticas(pares_todos)
    return {
        'n': top['n'],
        'concordancia_exata': top['concordancia_exata'],
        'concordancia_pm1': top['concordancia_pm1'],
        'kappa_ponderado': top['kappa_ponderado'],
        'spearman': top['spearman'],
        'matriz': top['matriz'],
        'por_classificador': por,
    }


def exportar_json(caminho):
    """Grava itens + votos em JSON."""
    conn = conectar()
    itens = [dict(r) for r in conn.execute('SELECT * FROM itens ORDER BY criado_em')]
    votos = [dict(r) for r in conn.execute('SELECT * FROM votos ORDER BY criado_em')]
    conn.close()
    caminho = Path(caminho)
    caminho.parent.mkdir(parents=True, exist_ok=True)
    caminho.write_text(
        json.dumps({'itens': itens, 'votos': votos}, ensure_ascii=False, indent=2),
        encoding='utf-8'
    )
