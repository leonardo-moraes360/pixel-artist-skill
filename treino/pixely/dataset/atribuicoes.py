"""Gera <data>/ATRIBUICOES.md a partir do metadata.csv (licença, autoria e URL por grupo de origem).

Uso: python -m pixely.dataset.atribuicoes data_v2 | data_v3
"""
import gzip, os, sys, csv, collections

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
    # ---- v4
    'contentdb': 'ContentDB do Luanti (content.luanti.org): `media_license` declarada por pacote na API; versão = release e sha256 do zip. Autores do pacote na coluna `autoria`.',
    # ---- v5 (licença por arquivo quando o projeto a publica; commits fixados antes de 2023-01-01)
    'stendhal': 'Stendhal (arianne/stendhal @ 008c251d): licença e autoria POR ARQUIVO em doc/sources/graphics-*.txt; arquivos com "???" ficam de fora. Recortes de mapa (tipo `cena`) são obras compostas: valem TODAS as licenças listadas no item.',
    'mana_tmwa': 'The Mana World (themanaworld/tmwa-client-data @ 85390d33): licença por arquivo em license.md; os arquivos de license-missing ficam de fora. Cenas: valem todas as licenças listadas.',
    'mana_evol': 'Evol Online (gitlab.com/evol/clientdata @ 00c57198): licença por arquivo em LICENSE (arquivo não listado fica de fora). O LICENSE pede link para http://evolonline.org nos créditos.',
    'mana_tmw2': 'Moubootaur Legends / TMW2 (gitlab.com/TMW2/clientdata @ 9e151abe): licença por arquivo em LICENSE; não listado = GPL-3 (regra do próprio LICENSE). O LICENSE pede link para https://tmw2.org nos créditos.',
    'mana_sourceoftales': 'Source of Tales (gitlab.com/tales/sourceoftales @ 516b33a3): arte CC BY-SA 3.0 + GPL-3 (COPYING.txt); autoria por arquivo em AUTHORS.txt.',
    'browserquest': 'BrowserQuest (mozilla/BrowserQuest @ af32d247): conteúdo CC BY-SA 3.0 (README). Arte de Little Workshop para a Mozilla.',
    'remixed': 'Remixed Dungeon (NYRDS/remixed-dungeon @ df68a8ab): GPL-3.0 (LICENSE.txt do repositório); base de Pixel Dungeon (Watabou).',
    'crossfire': 'Crossfire (crossfire-projects/crossfire-arch @ a2e1728f): o repositório não tem arquivo de licença; só entra arte com sidecar `<nome>.LICENSE` (licença e autoria por arquivo).',
    'solarus': 'Children of Solarus (solarus-games/children-of-solarus @ 4d495304): dados CC BY-SA 4.0 (license.txt); créditos por arquivo no mesmo license.txt e no da Solarus Free Resource Pack.',
    'commons': 'Wikimedia Commons: licença por arquivo (modelos de licença da página do arquivo); só arquivos com primeiro upload antes de 2023-01-01. Página do arquivo na coluna `url`.',
    'v6_eliza_compose': 'Personagens compostos a partir de camadas ElizaWy/LPC @ 386731c5 (OGA-BY-3.0). Autoria = união dos Credits.txt das camadas usadas.',
    'v6_lpc_compose': 'Personagens compostos via `gerador/pares_lpc.py` + CREDITS.csv do Universal LPC (raw_v3). Autoria e licença = união das camadas.',
    'v6_render3d': (
        'Sprites gerados por render 3D e pixelização (`treino/pixely/sintese3d/`) de modelos de personagem com licença aberta.\n'
        'Cada sprite é derivado do modelo e herda a licença dele (coluna `licenca`): CC0 (KayKit, Kenney, Quaternius e parte do\n'
        'OpenGameArt), CC-BY 3.0 e CC-BY-SA 3.0 (OpenGameArt, com autoria por item) e, na raposa do Khronos, CC0 no modelo com CC-BY 4.0 no rig e na animação. Os itens CC-BY-SA mantêm a CC-BY-SA na\n'
        'redistribuição. Kenney e OpenGameArt entraram só por download manual do dono (o robots.txt desses sites barra agentes de\n'
        'IA); o agente não acessou esses sites.'
    ),
    'v7_render3d': (
        'Sprites gerados por render 3D e pixelização — Fase 2 (`treino/pixely/sintese3d/`: 8 direções, normal maps OpenGL `_n.png`,\n'
        'paleta adaptativa e variantes modulares) a partir dos mesmos modelos de personagem com licença aberta do `v6s`.\n'
        'Cada sprite herda a licença do modelo original (coluna `licenca`); itens CC-BY-SA mantêm a CC-BY-SA na redistribuição.'
    ),
}
POR_ARQUIVO = ('stendhal', 'mana_tmwa', 'mana_evol', 'mana_tmw2', 'mana_sourceoftales', 'crossfire', 'solarus', 'commons')
POR_GRUPO = (
    'lpc', 'tuxemon', 'wesnoth_addons', 'cdda_extra', 'oga', 'tuxemon_v3', 'lpc_v3', 'cdda_v3',
    'v6_eliza_compose', 'v6_lpc_compose',
)

def _tabela_por_autoria(rows, exemplo='grupo'):
    g = collections.OrderedDict()
    for r in sorted(rows, key=lambda r: (r['autoria'], r['licenca'])):
        k = (r['licenca'], r['autoria'])
        n, ex = g.get(k, (0, r['url'] if exemplo == 'url' else r['grupo']))
        g[k] = (n + 1, ex)
    lines = ['| autoria | licença | itens | exemplo |\n', '|---|---|---|---|\n']
    for (lic, au), (n, ex) in g.items():
        lines.append(f"| {au.replace('|', '/')} | {lic} | {n} | {ex} |\n")
    lines.append('\n')
    return lines

def _tabela_por_grupo(rows, col='grupo', com_extra=False):
    g = collections.OrderedDict()
    for r in sorted(rows, key=lambda r: r['grupo']):
        key = r['url'] if col in ('repositório', 'página') else (r['autoria'][:120] if col == 'tileset' else r['grupo'])
        g.setdefault(key, (r['licenca'], r['autoria'], r['extra'] if com_extra else '', 0))
        lic, au, ex, n = g[key]
        g[key] = (lic, au, ex, n + 1)
    lines = [f'| {col} | itens | licença | autoria |' + (' camadas |' if com_extra else '') + '\n']
    lines.append('|---|---|---|---|' + ('---|' if com_extra else '') + '\n')
    for k, (lic, au, ex, n) in g.items():
        cam = ' | ' + ex.replace('|', '<br>') if com_extra else ''
        lines.append(f'| {k} | {n} | {lic} | {au}{cam} |\n')
    lines.append('\n')
    return lines

def main(data):
    mp = os.path.join(data, 'metadata.csv')
    mpgz = mp + '.gz'
    f_in = gzip.open(mpgz, 'rt', encoding='utf-8', newline='') if os.path.exists(mpgz) else open(mp, newline='', encoding='utf-8')
    with f_in:
        rows = list(csv.DictReader(f_in))
    por_fonte = collections.defaultdict(list)
    for r in rows: por_fonte[r['fonte']].append(r)
    import re
    nome = os.path.basename(os.path.normpath(data))
    m = re.search(r'(v\d+(?:[a-z0-9_]+)?)', nome)
    versao = m.group(1) if m else 'v2'
    if versao.endswith('s'):
        versao = f'{versao} (sintético, render 3D)'
    out = [CABECALHO.replace('{versao}', versao)]
    for f in sorted(por_fonte):
        lics = sorted({l for r in por_fonte[f] for l in r['licenca'].split(';')})
        urls = sorted({r['url'] for r in por_fonte[f]})
        out.append(f"| {f} | {len(por_fonte[f])} | {'; '.join(lics)[:200]} | {', '.join(urls) if len(urls) <= 2 else str(len(urls)) + ' repositórios'} |\n")
    out.append('\n')
    for f in sorted(por_fonte):
        out.append(f'## {f}\n\n{NOTAS.get(f, "")}\n\n')
        if f in POR_ARQUIVO:
            out.extend(_tabela_por_autoria(por_fonte[f], 'url' if f == 'commons' else 'grupo'))
            continue
        if f in POR_GRUPO:
            col = {'wesnoth_addons': 'repositório', 'oga': 'página', 'cdda_v3': 'tileset'}.get(f, 'grupo')
            out.extend(_tabela_por_grupo(por_fonte[f], col=col, com_extra=f in ('lpc', 'lpc_v3')))
            continue
        if f.startswith(('v6_', 'v7_')) or f not in NOTAS:
            out.extend(_tabela_por_autoria(por_fonte[f]))
            continue
        out.extend(_tabela_por_grupo(por_fonte[f]))
    open(os.path.join(data, 'ATRIBUICOES.md'), 'w').write(''.join(out))
    print(os.path.join(data, 'ATRIBUICOES.md'), sum(len(v) for v in por_fonte.values()))

if __name__ == '__main__':
    main(sys.argv[1])
