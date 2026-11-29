"""Gera <data>/ATRIBUICOES.md a partir do metadata.csv (licença, autoria e URL por grupo de origem).

Uso: python3 -I atribuicoes.py data_v2
"""
import os, sys, csv, collections

CABECALHO = """# Atribuições do dataset pixely v2

Cada item tem `licenca`, `autoria` e `url` em `metadata.csv`. Este arquivo agrupa os créditos por fonte e por grupo.
Ao redistribuir, mantenha estas atribuições. Itens CC-BY-SA exigem compartilhamento pela mesma licença; itens GPL
seguem a GPL (Wesnoth: GPL v2 ou posterior, ou CC BY-SA 4.0 quando o arquivo/repositório declara).

## Resumo por fonte

| fonte | itens | licença(s) | origem |
|---|---|---|---|
"""

NOTAS = {
    'crawl': 'Dungeon Crawl Stone Soup tiles (release Nov-2015). Excluídos os tiles de `TILES_UNDER_UNKNOWN_LICENSE.md`. Artistas: https://github.com/crawl/tiles/blob/master/ARTISTS.md',
    'crawl_main': 'Repositório principal do Crawl (`crawl-ref/source/rltiles`), CC0. Mesma exclusão de licença desconhecida.',
    'superpowers': 'Superpowers Asset Packs (Sparklin Labs; personagens de Pixel-boy), CC0.',
    'lpc': 'Universal LPC Spritesheet Character Generator: personagens compostos de camadas (humanos e antropomórficos com cabeça de animal). Cada camada tem licença própria (CREDITS.csv); o composto herda todas.',
    'wesnoth': 'Battle for Wesnoth (core + campanhas oficiais). README do projeto: arte GPL v2+; contribuições novas CC BY-SA 4.0. Créditos de artistas em `data/core/about.cfg` e https://wiki.wesnoth.org/Wesnoth:Copyrights. A faixa magenta (cor de time) foi recolorida com uma das cores de time do jogo (coluna `extra`).',
    'wesnoth_addons': 'Add-ons do Wesnoth em repositórios GitHub com licença própria (ver tabela abaixo e `FONTES_EXTRA.md`). Arquivos CC BY-NC-ND listados em ART_LICENSE foram excluídos.',
    'cdda': 'Cataclysm: DDA, tileset UltimateCataclysm (I-am-Erk/CDDA-Tilesets), CC BY-SA 3.0.',
    'cdda_extra': 'Cataclysm: DDA, tilesets MShockXotto+ e BrownLikeBears (I-am-Erk/CDDA-Tilesets), CC BY-SA 3.0.',
    'tuxemon': 'Tuxemon: só monstros com entrada em ATTRIBUTIONS.md (atribuição por monstro, abaixo). Demais excluídos.',
}

def main(data):
    rows = list(csv.DictReader(open(os.path.join(data, 'metadata.csv'))))
    por_fonte = collections.defaultdict(list)
    for r in rows: por_fonte[r['fonte']].append(r)
    out = [CABECALHO]
    for f in sorted(por_fonte):
        lics = sorted({l for r in por_fonte[f] for l in r['licenca'].split(';')})
        urls = sorted({r['url'] for r in por_fonte[f]})
        out.append(f"| {f} | {len(por_fonte[f])} | {'; '.join(lics)[:200]} | {', '.join(urls) if len(urls) <= 2 else str(len(urls)) + ' repositórios'} |\n")
    out.append('\n')
    for f in sorted(por_fonte):
        out.append(f'## {f}\n\n{NOTAS.get(f, "")}\n\n')
        if f in ('lpc', 'tuxemon', 'wesnoth_addons', 'cdda_extra'):
            g = collections.OrderedDict()
            for r in sorted(por_fonte[f], key=lambda r: r['grupo']):
                key = r['url'] if f == 'wesnoth_addons' else r['grupo']
                g.setdefault(key, (r['licenca'], r['autoria'], r['extra'] if f == 'lpc' else '', 0))
                lic, au, ex, n = g[key]; g[key] = (lic, au, ex, n + 1)
            col = 'repositório' if f == 'wesnoth_addons' else 'grupo'
            out.append(f'| {col} | itens | licença | autoria |' + (' camadas |' if f == 'lpc' else '') + '\n')
            out.append('|---|---|---|---|' + ('---|' if f == 'lpc' else '') + '\n')
            for k, (lic, au, ex, n) in g.items():
                cam = ' | ' + ex.replace('|', '<br>') if f == 'lpc' else ''
                out.append(f'| {k} | {n} | {lic} | {au}{cam} |\n')
            out.append('\n')
    open(os.path.join(data, 'ATRIBUICOES.md'), 'w').write(''.join(out))
    print(os.path.join(data, 'ATRIBUICOES.md'), sum(len(v) for v in por_fonte.values()))

if __name__ == '__main__':
    main(sys.argv[1])
