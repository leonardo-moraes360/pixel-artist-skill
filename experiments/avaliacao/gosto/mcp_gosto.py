#!/usr/bin/env python3
"""Servidor MCP mínimo por stdio (JSON-RPC 2.0, uma mensagem JSON por linha).

Logs só em stderr. Não lê votos do dono além do que banco.resultados() expõe.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import banco

PROTOCOL_VERSION = '2025-06-18'
SERVER_NAME = 'gosto'
SERVER_VERSION = '0.1.0'

TOOLS = [
    {
        'name': 'postar_item',
        'description': 'Copia os PNGs e registra um item de voto cego.',
        'inputSchema': {
            'type': 'object',
            'properties': {
                'asset': {'type': 'string', 'description': 'Caminho absoluto de PNG'},
                'referencia': {'type': 'string', 'description': 'Caminho absoluto do PNG de referência (opcional)'},
                'lote': {'type': 'string'},
                'descricao': {'type': 'string'},
                'origem': {'type': 'string'},
            },
            'required': ['asset'],
        },
    },
    {
        'name': 'listar_pendentes',
        'description': 'Lista itens sem voto do votante.',
        'inputSchema': {
            'type': 'object',
            'properties': {
                'votante': {'type': 'string', 'default': 'dono'},
            },
        },
    },
    {
        'name': 'resultados',
        'description': 'Estatísticas de concordância entre o dono e os classificadores.',
        'inputSchema': {
            'type': 'object',
            'properties': {},
        },
    },
]


def _tool_postar_item(args):
    asset = args.get('asset')
    if not asset:
        raise ValueError('asset é obrigatório')
    item_id = banco.postar_item(
        asset,
        ref_path=args.get('referencia') or None,
        lote=args.get('lote', ''),
        descricao=args.get('descricao', ''),
        origem=args.get('origem', ''),
    )
    return f'item criado: {item_id}'


def _tool_listar_pendentes(args):
    votante = args.get('votante') or 'dono'
    pend = banco.pendentes(votante)
    ids = [p['id'] for p in pend]
    if not ids:
        return f'0 pendente(s) para {votante}'
    return f'{len(ids)} pendente(s) para {votante}: {", ".join(ids)}'


def _tool_resultados(args):
    return json.dumps(banco.resultados(), ensure_ascii=False, indent=2)


def _chamar_tool(name, args):
    if name == 'postar_item':
        return _tool_postar_item(args)
    if name == 'listar_pendentes':
        return _tool_listar_pendentes(args)
    if name == 'resultados':
        return _tool_resultados(args)
    raise ValueError(f'ferramenta desconhecida: {name}')


def _responder(msg_id, result=None, error=None):
    out = {'jsonrpc': '2.0', 'id': msg_id}
    if error is not None:
        out['error'] = error
    else:
        out['result'] = result
    sys.stdout.write(json.dumps(out, ensure_ascii=False) + '\n')
    sys.stdout.flush()


def _processar(msg):
    method = msg.get('method')
    msg_id = msg.get('id')
    is_notification = 'id' not in msg

    if method == 'notifications/initialized' or (isinstance(method, str) and method.startswith('notifications/')):
        return  # notificação: sem resposta

    if method == 'initialize':
        result = {
            'protocolVersion': (msg.get('params') or {}).get('protocolVersion') or PROTOCOL_VERSION,
            'capabilities': {'tools': {}},
            'serverInfo': {'name': SERVER_NAME, 'version': SERVER_VERSION},
        }
    elif method == 'ping':
        result = {}
    elif method == 'tools/list':
        result = {'tools': TOOLS}
    elif method == 'tools/call':
        params = msg.get('params') or {}
        name = params.get('name')
        args = params.get('arguments') or {}
        try:
            text = _chamar_tool(name, args)
            result = {'content': [{'type': 'text', 'text': text}], 'isError': False}
        except Exception as e:
            result = {'content': [{'type': 'text', 'text': str(e)}], 'isError': True}
    else:
        if is_notification:
            return
        _responder(msg_id, error={'code': -32601, 'message': f'método desconhecido: {method}'})
        return

    if not is_notification:
        _responder(msg_id, result=result)


def main():
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except json.JSONDecodeError:
            _responder(None, error={'code': -32700, 'message': 'JSON inválido'})
            continue
        if not isinstance(msg, dict):
            _responder(None, error={'code': -32600, 'message': 'mensagem inválida'})
            continue
        try:
            _processar(msg)
        except Exception as e:
            sys.stderr.write(f'erro interno: {e}\n')
            if 'id' in msg:
                _responder(msg.get('id'), error={'code': -32603, 'message': 'erro interno'})


if __name__ == '__main__':
    main()
