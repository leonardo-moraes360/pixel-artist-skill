"""Crítico persistente: um processo `pixely mcp` (stdio, JSON-RPC) que revisa vários sprites sem recarregar os modelos.

`pixely revisar <png>` carrega os modelos ONNX a cada chamada; num trabalho de 32 sprites isso era a maior parte do
tempo do `montar.py`. A ferramenta `revisar_sprite` do MCP devolve o mesmo relatório JSON que o CLI imprime.

    with Critico('bin/pixely') as c:
        rel = c.revisar('sprite.png')          # mesmo dict que json.loads(`pixely revisar sprite.png`)

Um `Critico` atende uma chamada por vez (o servidor MCP é sequencial); para paralelismo, um por processo ou thread.
"""
import os, json, threading, subprocess

class Critico:
    def __init__(self, pixely='bin/pixely', env=None):
        self.p = subprocess.Popen([pixely, 'mcp'], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                  text=True, bufsize=1, env=env)
        self.n = 0; self.trava = threading.Lock()
        self._rpc('initialize', {'protocolVersion': '2024-11-05', 'capabilities': {}, 'clientInfo': {'name': 'sintese3d', 'version': '1'}})
        self.p.stdin.write(json.dumps({'jsonrpc': '2.0', 'method': 'notifications/initialized'}) + '\n'); self.p.stdin.flush()

    def _rpc(self, metodo, params):
        with self.trava:
            self.n += 1
            self.p.stdin.write(json.dumps({'jsonrpc': '2.0', 'id': self.n, 'method': metodo, 'params': params}) + '\n'); self.p.stdin.flush()
            linha = self.p.stdout.readline()
            if not linha: raise RuntimeError('pixely mcp encerrou')
            r = json.loads(linha)
            if r.get('error'): raise RuntimeError(f"pixely mcp: {r['error']}")
            return r['result']

    def revisar(self, png):
        r = self._rpc('tools/call', {'name': 'revisar_sprite', 'arguments': {'png': os.path.abspath(png)}})
        txt = r['content'][0]['text']
        if r.get('isError'): raise RuntimeError(txt)
        return json.loads(txt)

    def fechar(self):
        if self.p.poll() is None:
            self.p.stdin.close()
            try: self.p.wait(10)
            except subprocess.TimeoutExpired: self.p.kill()

    def __enter__(self): return self
    def __exit__(self, *_): self.fechar()
