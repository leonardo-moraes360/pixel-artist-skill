"""Gera <data>/ATRIBUICOES.md a partir do metadata.csv (licença, autoria e URL por grupo de origem).

Uso: python3 -I atribuicoes.py data_v2 | data_v3
"""
import os, sys, csv, collections

CABECALHO = """# Atribuições do dataset pixely {versao}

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
    # ---- v3
    'cdda_v3': 'Cataclysm: DDA, I-am-Erk/CDDA-Tilesets @ eab55f0e (tilesets UltimateCataclysm, MShockXotto+, Altica, BrownLikeBears, HitButton_iso, Ultica_iso, IsoMSX+, MShockXotto+_Portraits: CC BY-SA 3.0, LICENSE.txt do repositório; Mushroom-Dream: CC BY-SA 4.0, license.txt do tileset). Créditos por sprite nos credits.txt de cada pasta; pastas cujos credits.txt indicam render 3D/foto foram excluídas.',
    'wesnoth_v3': 'Battle for Wesnoth @ 1f8b69bd: terreno, cenário e itens (core + campanhas). GPL v2+ / CC BY-SA 4.0 (README e copyrights.csv do projeto).',
    'tuxemon_v3': 'Tuxemon @ 4e63c45b: recortes de mapas Tiled renderizados e tiles, só de tilesets cuja cadeia de origem em ATTRIBUTIONS.md é CC0/CC BY/CC BY-SA (core_outdoor, core_outdoor_nature, core_outdoor_water, core_city_and_country, core_indoor_stairs: CC BY-SA 4.0; Superpowers_Tilesheet: CC0). Tilesets com XYG Open Source License ou LimeZu ficaram de fora.',
    'pixel_dungeon': 'Shattered Pixel Dungeon (00-Evan/shattered-pixel-dungeon @ 0fbf411d) e Pixel Dungeon (watabou/pixel-dungeon @ ca458a28): GPL-3.0 (LICENSE.txt dos repositórios; a arte está no repositório sob a mesma licença).',
    'mindustry': 'Mindustry (Anuken/Mindustry @ 19a0f40d), core/assets-raw/sprites: GPL-3.0 (LICENSE do repositório).',
    'opengfx': 'OpenGFX, gráficos base do OpenTTD (OpenTTD/OpenGFX @ bdea5513): GPL-2.0 (README.md, seção License; créditos na seção Credits).',
    'freeciv': 'Freeciv (freeciv/freeciv @ 92270a75), tilesets trident, isotrident, hex2t, isophex e misc: GPL-2.0-or-later (COPYING); artistas no campo [info] artists de cada .spec.',
    'lpc_v3': 'Universal LPC @ 86a3719e: novos personagens compostos nas animações slash/spellcast/thrust. Licenças por camada (CREDITS.csv); o composto herda todas.',
    'oga': 'OpenGameArt.org: pacotes com licença declarada na página (lista e sha256 dos arquivos em raw_v3/oga/manifest.json; resumo em FONTES_V3.md). Autor e texto de atribuição pedido pelo autor na coluna `autoria`.',
}

def main(data):
    rows = list(csv.DictReader(open(os.path.join(data, 'metadata.csv'))))
    por_fonte = collections.defaultdict(list)
    for r in rows: por_fonte[r['fonte']].append(r)
    versao = 'v3' if 'v3' in os.path.basename(os.path.normpath(data)) else 'v2'
    out = [CABECALHO.replace('{versao}', versao)]
    for f in sorted(por_fonte):
        lics = sorted({l for r in por_fonte[f] for l in r['licenca'].split(';')})
        urls = sorted({r['url'] for r in por_fonte[f]})
        out.append(f"| {f} | {len(por_fonte[f])} | {'; '.join(lics)[:200]} | {', '.join(urls) if len(urls) <= 2 else str(len(urls)) + ' repositórios'} |\n")
    out.append('\n')
    for f in sorted(por_fonte):
        out.append(f'## {f}\n\n{NOTAS.get(f, "")}\n\n')
        if f in ('lpc', 'tuxemon', 'wesnoth_addons', 'cdda_extra', 'oga', 'tuxemon_v3', 'lpc_v3', 'cdda_v3'):
            g = collections.OrderedDict()
            for r in sorted(por_fonte[f], key=lambda r: r['grupo']):
                key = r['url'] if f in ('wesnoth_addons', 'oga') else (r['autoria'][:120] if f == 'cdda_v3' else r['grupo'])
                g.setdefault(key, (r['licenca'], r['autoria'], r['extra'] if f in ('lpc', 'lpc_v3') else '', 0))
                lic, au, ex, n = g[key]; g[key] = (lic, au, ex, n + 1)
            col = {'wesnoth_addons': 'repositório', 'oga': 'página', 'cdda_v3': 'tileset'}.get(f, 'grupo')
            L = f in ('lpc', 'lpc_v3')
            out.append(f'| {col} | itens | licença | autoria |' + (' camadas |' if L else '') + '\n')
            out.append('|---|---|---|---|' + ('---|' if L else '') + '\n')
            for k, (lic, au, ex, n) in g.items():
                cam = ' | ' + ex.replace('|', '<br>') if L else ''
                out.append(f'| {k} | {n} | {lic} | {au}{cam} |\n')
            out.append('\n')
    open(os.path.join(data, 'ATRIBUICOES.md'), 'w').write(''.join(out))
    print(os.path.join(data, 'ATRIBUICOES.md'), sum(len(v) for v in por_fonte.values()))

if __name__ == '__main__':
    main(sys.argv[1])
