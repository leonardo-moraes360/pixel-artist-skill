# Fontes do pixely v4: o que entrou, o que ficou de fora e por quê

O v4 parte do pool do v3 (141.215 itens, `raw_v3/pool`) **sem os limites de mistura**. A regra do dono,
animal + antropomórfico ≥ 25%, sai da seleção do dataset e vai para o sampler do treino (`train.py --aa-min 0.25`).
A essas fontes somam-se as duas fontes abertas novas abaixo. A meta é de pelo menos 200 mil itens, e o treino não começa abaixo disso.

Política de licenças: a do v3 (CC0, CC BY, CC BY-SA, OGA-BY, GPL 2/3), ampliada no v4 com aprovação do dono
(2026-11-30) para as permissivas MIT, Unlicense, 0BSD, WTFPL, Apache-2.0, BSD, Zlib e ISC e para as copyleft LGPL, AGPL, EUPL e MPL
(e "Other (Free/Open)" do ContentDB, que só aceita licença livre). NC e ND seguem fora: os pesos são usados em jogos
comerciais por quem usa a skill. Todas as aceitas permitem uso,
modificação e redistribuição. A licença fica registrada por item no `metadata.csv`, e a atribuição vai para `ATRIBUICOES.md`.

## Fontes novas

| fonte (`fonte`) | onde | licença | como foi coletada |
|---|---|---|---|
| `contentdb` | ContentDB do Luanti (content.luanti.org): mods, jogos e pacotes de textura | `media_license` declarada por pacote na API; entram as licenças da política acima | `contentdb_fetch.py`: API pública e zip da release, 3 conexões com ≥ 1 s entre requisições, sha256 do zip na coluna `versao`. Pacotes com `ai_disclosure = GENERATED` ficam de fora; `ASSISTED` fica marcado na coluna `extra`. Só PNGs de `textures/` (ou do pacote de textura inteiro); peles de personagem/mob (UV de modelo 3D), fundos de menu e capturas de tela são descartados |
| `wesnoth_addons` (v4) | servidor oficial de add-ons do Wesnoth (add-ons.wesnoth.org, séries 1.14–1.20) | GPL-2.0-or-later, pela política do servidor; arquivos que algum ART_LICENSE/`*.license` marca como NC/ND são removidos | `wesnoth_addons_fetch.py`: índice HTML de cada série e o `.tar.bz2` de cada add-on (vence a série mais nova), 1 req/s. Só PNGs de `units/` e os arquivos de licença |

Os termos, a API e o robots.txt do ContentDB, além da falta de robots.txt no servidor de add-ons, foram lidos em 2026-11-30.
Nenhum desses textos restringe acesso automatizado.

## Fontes pedidas e não usadas (lidas em 2026-11-30)

| site | motivo |
|---|---|
| pixabay.com | Termos, seção 8: scraping proibido "including … for machine learning purposes"; o robots.txt bloqueia ClaudeBot, GPTBot e CCBot |
| vecteezy.com | Licença Free sem treino; treino só pela "Data Training License", vendida junto do plano Enterprise; proíbe redistribuir |
| pixelrepo.com | Licença própria: "Cannot use for AI training"; termos, seção 6, proíbem robôs |
| freepixel.art | Termos, seção 6: proíbem "scrape or bulk-download". O robots.txt libera bots de IA, mas não é licença |
| otomusu.com | Termos próprios: não tratam de IA nem de scraping, proíbem redistribuir e parte do material deixou de ser gratuita em 2026-11-23. Exige autorização escrita |
| magnific.com (Freepik) | HTTP 403 na leitura dos termos; não verificado |
| itch.io | 1.303 pacotes CC0 com a tag pixel-art, mas o robots.txt de cada página de autor bloqueia `/*/download/`, o caminho dos arquivos. Muitos pacotes sem linha de licença trazem textos próprios proibindo uso em IA |
| opengameart.org (ampliação) | O robots.txt bloqueia ~200 bots, entre eles os de IA, com `Disallow: /`. Os 87 pacotes do v3 continuam, mas a coleta não foi ampliada |

Caminho para incluir essas fontes: autorização escrita do site ou do autor (otomusu, freepixel, autores do itch.io) ou
licença comercial de treino (Vecteezy).

## Conjunto sintético (só avaliação, fora do dataset e do git)

Amostras de `Angais/pixel-art-atlas-1.4m` (CC0 declarado, mas gerado com Krea 2 + LoRA; o card diz que o CC0 não se
sobrepõe à licença do Krea) e de `azygod/pixelart-172k` (MIT declarado, também gerado com Krea). São pseudo pixel art
já encaixada na grade e servem só para medir se o crítico distingue gerado × feito à mão. Não entram no treino, porque a
cadeia de licenças é incerta. Ficam em `raw_v4/sinteticos/`.
