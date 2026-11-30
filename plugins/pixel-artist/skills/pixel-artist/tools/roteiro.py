"""Roteiro de cena: monta e descreve a cena a partir do pedido, em N variantes deliberadamente diferentes.

Cada variante é um roteiro curto (enquadramento, ponto de vista, momento e luz, clima de paleta, escala do personagem,
lado da massa principal, direção do olhar, padrão quebrado e um DETALHE NARRATIVO) mais um prompt de arte pronto para o passo de miniaturas. O roteiro não inventa o
conteúdo do detalhe: ele sorteia a CATEGORIA e pede ao artista (agente) um detalhe concreto, específico do pedido, que conte
o que aconteceu antes ou depois do instante desenhado.

Uso:
  python3 -I roteiro.py "um cavaleiro sentado sob uma árvore..." [--n 4] [--seed 7] [--fixar luz=entardecer ...] [--json]
--fixar eixo=valor trava um eixo que o pedido ou o guia de estilo já definiu (valor livre). Eixos: enquadramento,
ponto_de_vista, luz, paleta, escala, massa, olhar, padrao_quebrado, detalhe.
--tipo sprite|prop|efeito usa eixos próprios (pose/estado/forma, ângulo, proporção, silhueta, acabamento, ritmo...) no lugar dos de cena.

As variantes são escolhidas para ficarem longe umas das outras (cada par difere em pelo menos MIN_DIF eixos livres).
"""
import sys, json, random, argparse, itertools

EIXOS = {
    'enquadramento': ['diagonal forte da frente para o fundo', 'primeiro plano emoldurando a cena (galhos, flores ou rochas na borda)',
                      'horizonte baixo e céu dominante', 'horizonte alto e chão dominante', 'personagem descentrado no terço da imagem',
                      'composição em camadas bem separadas, quase de parallax'],
    'ponto_de_vista': ['nível do olhar', 'câmera baixa, quase rente ao chão', 'câmera alta, olhando de cima', 'vista de 3/4 por trás do personagem',
                       'perfil puro', 'personagem de frente, olhando para fora da cena'],
    'luz': ['amanhecer frio com neblina baixa', 'meio-dia de sol duro e sombras curtas', 'entardecer quente em contraluz',
            'céu nublado de luz difusa', 'luz filtrada entre as folhas, em manchas', 'pouco antes da chuva, céu escuro e chão iluminado'],
    'paleta': ['análoga quente (âmbar, ocre, vermelho)', 'análoga fria (azul, verde-azulado, violeta)', 'complementar laranja × azul',
               'complementar vermelho × verde, com verde dominante', 'dessaturada com um único acento saturado no ponto focal',
               'tons pastel de manhã'],
    'escala': ['personagem grande, ocupando boa parte da altura', 'personagem médio, equilibrado com o cenário',
               'personagem pequeno numa paisagem enorme'],
    'massa': ['massa principal (árvore, rocha, construção) do lado esquerdo', 'massa principal no centro, com o ponto focal junto dela',
              'massa principal do lado direito', 'sem massa dominante: a paisagem aberta ou o céu ocupa o peso da cena'],
    'olhar': ['personagem olhando para dentro da cena (para o fundo ou para o elemento principal)',
              'personagem olhando para fora da cena, para a borda mais próxima', 'personagem olhando para o observador'],
    'padrao_quebrado': ['luz vindo da direita, e não do alto à esquerda', 'horizonte fora do meio da imagem',
                        'ponto focal fora do centro, com espaço negativo amplo', 'caminho entrando pela lateral, e não pela borda de baixo'],
    'detalhe': ['marca do tempo — algo parado há tanto tempo que a natureza ou os bichos se apropriaram (ex.: o elmo virando ninho de pássaro)',
                'natureza tomando conta — plantas crescendo em algo feito pelo homem (ex.: flores enroscadas na espada)',
                'companheiro inesperado — um animal ou criatura pequena interagindo com o personagem (ex.: um corvo no ombro)',
                'rastro de ação recente — sinais do que acabou de acontecer (ex.: escudo amassado, flecha cravada no tronco)',
                'objeto pessoal — algo que revela quem é o personagem (ex.: uma carta aberta, um medalhão, um brinquedo de criança)',
                'contraste de escala — algo minúsculo e vivo junto ao grande e pesado (ex.: uma joaninha na manopla de aço)',
                'elemento em movimento — vento, água ou luz contando o instante (ex.: pétalas levadas pelo vento em direção ao castelo)'],
}
# eixos para sprite, prop, ícone e efeito (SKILL.md §2, item 7)
EIXOS_SPRITE = {
    'pose': ['em repouso, peso numa perna', 'em ação, no meio do movimento', 'reagindo a algo fora do quadro', 'em guarda, pronto para agir'],
    'angulo': ['3/4 de frente', 'perfil', '3/4 de costas olhando por cima do ombro', 'frontal'],
    'proporcao': ['no limite baixo do cânone do realismo', 'no meio do cânone', 'no limite alto do cânone'],
    'silhueta': ['dominante vertical', 'dominante horizontal', 'dominante diagonal', 'compacta e redonda'],
    'acabamento': ['novo e limpo', 'gasto pelo uso', 'remendado ou improvisado', 'ornamentado'],
    'detalhe': None,
}
EIXOS_PROP = {
    'estado': ['intacto', 'em uso', 'danificado', 'abandonado e tomado pela natureza'],
    'angulo': ['3/4 de cima', 'frontal', 'perfil', 'isométrico 2:1'],
    'silhueta': ['dominante vertical', 'dominante horizontal', 'compacta'],
    'acabamento': ['novo e limpo', 'gasto pelo uso', 'remendado ou improvisado', 'ornamentado'],
    'detalhe': None,
}
EIXOS_EFEITO = {
    'forma': ['explosão radial', 'coluna vertical', 'onda que se espalha no chão', 'espiral'],
    'ritmo': ['antecipação longa e estouro curto', 'estouro imediato e dissipação longa', 'pulsar em loop'],
    'origem': ['de um objeto que se parte', 'do chão', 'de uma mão ou arma', 'do ar'],
    'residuo': ['fumaça', 'faíscas', 'partículas de luz', 'nada: some limpo'],
    'detalhe': None,
}
for _e in (EIXOS_SPRITE, EIXOS_PROP, EIXOS_EFEITO): _e['detalhe'] = EIXOS['detalhe']
POR_TIPO = {'cena': EIXOS, 'sprite': EIXOS_SPRITE, 'prop': EIXOS_PROP, 'efeito': EIXOS_EFEITO}
MIN_DIF = 3

def distancia(a, b, livres):
    return sum(a[e] != b[e] for e in livres)

def escolher(n, fixos, rng, tentativas=4000, eixos=EIXOS):
    livres = [e for e in eixos if e not in fixos]
    def sortear():
        v = {e: rng.choice(eixos[e]) for e in livres}; v.update(fixos); return v
    cands = [sortear() for _ in range(tentativas)]
    escolhidas = [cands[0]]
    while len(escolhidas) < n:   # ponto mais distante: maximiza a menor distância até as já escolhidas
        melhor = max(cands, key=lambda c: min(distancia(c, e, livres) for e in escolhidas))
        if min(distancia(melhor, e, livres) for e in escolhidas) < min(MIN_DIF, len(livres)):
            break
        escolhidas.append(melhor)
    # detalhe narrativo e lado da massa sem repetir entre as variantes, quando o eixo está livre
    for eixo in ('detalhe', 'massa'):
        if eixo in livres:
            cats = rng.sample(eixos[eixo], k=min(len(escolhidas), len(eixos[eixo])))
            for v, c in zip(escolhidas, cats): v[eixo] = c
    return escolhidas, livres

def prompt_de_arte_generico(pedido, v):
    linhas = ''.join(f"- {e.replace('_', ' ').capitalize()}: {v[e]}.\n" for e in v if e != 'detalhe')
    return (f"{pedido.strip()}\n\nRoteiro desta variante:\n{linhas}"
            f"- Detalhe narrativo ({v['detalhe']}): invente UM detalhe concreto desta categoria, específico deste pedido, "
            f"que leia no tamanho nativo e não compita com a silhueta.\n"
            "Desenhe primeiro a miniatura de silhueta (3 miniaturas no total, uma por roteiro) e escolha antes de detalhar; "
            "o que estiver no pedido original prevalece sobre o roteiro.")

def prompt_de_arte(pedido, v):
    if 'enquadramento' not in v: return prompt_de_arte_generico(pedido, v)
    return (f"{pedido.strip()}\n\nRoteiro desta variante:\n"
            f"- Enquadramento: {v['enquadramento']}.\n- Ponto de vista: {v['ponto_de_vista']}.\n"
            f"- Momento e luz: {v['luz']}.\n- Clima de paleta: {v['paleta']}.\n- Escala do personagem: {v['escala']}.\n"
            f"- Lado da massa principal: {v['massa']}.\n- Olhar: {v['olhar']}.\n"
            f"- Padrão a quebrar: {v['padrao_quebrado']}.\n"
            f"- Detalhe narrativo ({v['detalhe']}): invente UM detalhe concreto desta categoria, específico deste pedido, "
            f"que conte o que aconteceu antes ou depois do instante desenhado; ele deve ler no tamanho nativo e não pode competir "
            f"com o ponto focal.\n"
            "Faça primeiro a miniatura de silhueta e valor; o que estiver no pedido original prevalece sobre o roteiro.")

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('pedido'); ap.add_argument('--n', type=int, default=4)
    ap.add_argument('--seed', type=int, default=None); ap.add_argument('--fixar', nargs='*', default=[]); ap.add_argument('--json', action='store_true')
    ap.add_argument('--tipo', choices=sorted(POR_TIPO), default='cena', help='cena (padrão), sprite, prop ou efeito')
    a = ap.parse_args(); eixos = POR_TIPO[a.tipo]
    fixos = dict(f.split('=', 1) for f in a.fixar)
    desconhecidos = set(fixos) - set(eixos)
    if desconhecidos: sys.exit(f'eixos desconhecidos: {sorted(desconhecidos)}; válidos: {sorted(eixos)}')
    rng = random.Random(a.seed)
    vs, livres = escolher(a.n, fixos, rng, eixos=eixos)
    saida = [{'variante': i + 1, **v, 'prompt': prompt_de_arte(a.pedido, v)} for i, v in enumerate(vs)]
    difs = [distancia(x, y, livres) for x, y in itertools.combinations(vs, 2)]
    if a.json:
        print(json.dumps({'variantes': saida, 'menor_diferenca_entre_pares': min(difs) if difs else None}, ensure_ascii=False, indent=1)); return
    for s in saida:
        print(f"## Variante {s['variante']}")
        for e in eixos: print(f"- {e}: {s[e]}{'  (fixo)' if e in fixos else ''}")
        print()
    print(f'Menor diferença entre pares: {min(difs) if difs else "-"} eixos livres (mínimo {MIN_DIF}).')

if __name__ == '__main__':
    main()
