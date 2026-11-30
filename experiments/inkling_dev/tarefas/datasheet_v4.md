Escreva `pixely/data_v4/DATASHEET.md`, o datasheet do dataset v4 do pixely, em português, no MESMO formato e tom do
datasheet do v3 (arquivo de contexto pixely/data_v3/DATASHEET.md): seções equivalentes (motivação, composição, coleta,
pré-processamento, uso, distribuição, limitações), tabelas em Markdown, frases curtas, sem marketing.

Fatos do v4 (use EXATAMENTE estes números; separador de milhar com ponto, decimal com vírgula):
- Total 248.542 itens (15.838 do v2 + 232.704 novos), 24.043 grupos, split por grupo: treino 188.954, validação 27.335, teste 32.253.
- Origem: pool do v3 sem os limites de mistura (141.215 itens) + add-ons do servidor oficial do Wesnoth (58.209 itens novos,
  475 add-ons, 2.629 grupos) + ContentDB do Luanti (49.118 itens novos, de 3.333 pacotes baixados).
- Funil da coleta do ContentDB: 219.391 PNGs extraídos; descartes: tamanho 23.026, poucas cores 18.220, vazio 1.407,
  não estrito 32.259, duplicata exata 23.776, duplicata dHash 5.297. Wesnoth v4: não estrito 47.420, dup dHash 55.278,
  dup exata 40.929, tamanho 412, poucas cores 617, fragmento 1.115.
- Os números por categoria, tipo, opacidade, resolução, modo e fonte estão em pixely/data_v4/summary.json (contexto):
  monte as tabelas a partir dele, sem inventar.
- Mistura: a regra do dono "animal + antropomórfico >= 25%" NÃO limita mais o dataset (no v4 eles são 37.709 = 15,2%);
  ela é aplicada no treino por peso de amostragem (`train.py --aa-min 0.25`), junto com `--fonte-pow 0.5` (peso 1/raiz do
  tamanho da fonte/pacote para nenhum pacote grande dominar os lotes).
- Licenças: ver pixely/data_v4/FONTES_V4.md (contexto) — política ampliada no v4; NC/ND fora; atribuições em ATRIBUICOES.md.
- O git versiona `metadata.csv.gz` (o CSV tem 79 MB); `train.py` lê o .gz direto. Imagens fora do git; reconstrução:
  crawlers `contentdb_fetch.py` e `wesnoth_addons_fetch.py`, depois
  `python3 -I build_v3.py coleta raw raw_extra raw_v3 raw_v4/pool --v2 data_v2 --raw-v4 raw_v4 --anexar --so wesnoth_addons_v4`
  (idem `--so contentdb`), partindo de uma cópia de `raw_v3/pool`, e `python3 -I build_v3.py seleciona raw_v4/pool data_v4 --v2 data_v2 --tudo`.
- Limitações a declarar: tile/prop dominam (ContentDB é sobretudo textura 16×16); cena opaca real continua com 678 itens;
  categorias do ContentDB vêm de heurística por nome de arquivo (ruído de rótulo, ex. prop × ui); split do v4 refeito para
  grupos novos, então itens do teste do v3 podem estar no treino do v4 (comparações v0.3 × v0.4 só no teste do v4, com essa
  ressalva); 95 pacotes do ContentDB com `ai_disclosure = ASSISTED` entraram (marcados na coluna `extra`), 176 GENERATED ficaram fora.
