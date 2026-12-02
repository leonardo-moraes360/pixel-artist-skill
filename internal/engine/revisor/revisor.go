package revisor

import (
	"fmt"
	"math"
	"sort"
	"strconv"

	"github.com/leonardo-moraes360/pixel-artist-skill/internal/engine/imagem"
)

const (
	LimiarHipotese = 0.35 // probabilidade mínima para virar hipótese
	LimiarRegiao   = 0.5  // pixel entra na região do defeito
	Confirma       = 0.15 // queda mínima após a correção para confirmar
	Invalida       = 0.05 // queda abaixo disso invalida
	MaxMudanca     = 0.35 // correção que muda mais que isso da imagem não é teste justo
	MaxVoltas      = 4
	MaxRetornos    = 2
)

// Regra é o que a skill manda fazer com cada defeito (§6 do SKILL.md).
var Regra = map[string]string{
	"flat":           "Sombra em volume: cada peça com 2-3 tons, massa de sombra oposta à luz (preenchimento chapado é defeito).",
	"pillow":         "Proibido pillow shading: valor pela forma (seções transversais), nunca pela distância à borda.",
	"bandas":         "Planos de valor com meio-tom; no hiper-realista, cor quebrada em aglomerados de 2-5 px.",
	"chuvisco":       "Pixel solto em área plana nunca é aceito: limpe órfãos (exceto AA, textura e detalhe intencionais).",
	"contorno_preto": "Contorno conforme o realismo: seletivo a partir de estilizado, com o tom escuro do próprio material.",
	"reamostrado":    "Decida no tamanho real; nada de reamostrar, borrar ou JPEG: refaça na grade de pixel.",
	"doubles":        "Linhas de 1 px sem doubles (pixels redundantes em L); espessura constante.",
	"degraus":        "Diagonais e curvas com degraus regulares e monotônicos (1-1-2-3-2-1-1), nunca erráticos.",
	"alfa_parcial":   "Alfa binário em tudo: glow, sombra e AA usam cor opaca da paleta, nunca transparência parcial.",
	"rgb_float":      "Nunca ajuste RGB em float na imagem toda: ande na rampa do material ordenada por luminância.",
	"preto_puro":     "Sombras com tons da paleta, nunca preto puro.",
	"grade":          "Grade de pixel íntegra: sem linhas ou colunas duplicadas e sem cores misturadas na fronteira dos blocos.",
}

// Regiao do relatório.
type Regiao struct {
	CaixaXYXY []int `json:"caixa_xyxy"`
	Pixels    int   `json:"pixels"`
	DoMapa    bool  `json:"do_mapa"`
}

// Defeito do relatório.
type Defeito struct {
	Defeito          string   `json:"defeito"`
	Estado           string   `json:"estado"`
	Prob             float64  `json:"prob"`
	ProbAposCorrecao *float64 `json:"prob_apos_correcao"`
	Regiao           Regiao   `json:"regiao"`
	Evidencia        []string `json:"evidencia"`
	Regra            string   `json:"regra"`
}

// Relatorio é o JSON do revisor (mesmas chaves do revisor.py).
type Relatorio struct {
	Realismo       string    `json:"realismo"`
	Categoria      string    `json:"categoria"`
	Modo           string    `json:"modo,omitempty"`
	EscalaDesfeita int       `json:"escala_desfeita"`
	Tamanho        [2]int    `json:"tamanho"`
	LimpoAntes     float64   `json:"limpo_antes"`
	LimpoDepois    float64   `json:"limpo_depois"`
	Voltas         int       `json:"voltas"`
	Retornos       int       `json:"retornos"`
	Defeitos       []Defeito `json:"defeitos"`
	// Campos acrescentados na v0.2.1 (fora do revisor.py): só informativos, não mudam a revisão.
	Probabilidades map[string]float64 `json:"probabilidades,omitempty"`
	AbaixoLimiar   []Sinal            `json:"abaixo_do_limiar,omitempty"`
	Confianca      *Confianca         `json:"confianca,omitempty"`
}

// Sinal é um defeito abaixo do limiar de hipótese: não foi testado nem confirmado, só indica onde o crítico mais
// desconfia. A região é a do mapa >= LimiarRegiao ou, se vazia, o pico do mapa (>= 0,8 do máximo nos pixels opacos).
type Sinal struct {
	Defeito  string  `json:"defeito"`
	Prob     float64 `json:"prob"`
	MapaMax  float64 `json:"mapa_max"`
	Criterio string  `json:"criterio"`
	Regiao   Regiao  `json:"regiao"`
}

// Confianca traz as 3 classes mais prováveis da categoria e do modo detectados (o modo tem só chibi, realista e
// hiper_realista, e não é o realismo pedido).
type Confianca struct {
	Categoria []Classe `json:"categoria"`
	Modo      []Classe `json:"modo,omitempty"`
}

// MaxSinais é quantos defeitos abaixo do limiar entram no relatório.
const MaxSinais = 3

// Resultado traz o relatório e as imagens (preparada e corrigida) e o mapa inicial, para o painel.
type Resultado struct {
	Relatorio *Relatorio
	Preparada *imagem.RGBA
	Corrigida *imagem.RGBA
	Mapa      []float64
}

type hipotese struct {
	defeito       string
	prob          float64
	regiao        []bool
	doMapa        bool
	estado        string
	voltas        int
	evidencia     []string
	probCorrigida *float64
	correcao      *imagem.RGBA
	aplicada      bool
}

// Preparar: zera RGB de pixels com alfa 0 (alfa parcial fica), recorta pela caixa do alfa e desfaz a escala inteira.
func Preparar(a *imagem.RGBA) (*imagem.RGBA, int, error) {
	a = a.Copia()
	for p := 0; p < a.H*a.W; p++ {
		if a.Pix[p*4+3] == 0 {
			a.Pix[p*4], a.Pix[p*4+1], a.Pix[p*4+2] = 0, 0, 0
		}
	}
	y0, x0, y1, x1, ok := a.CaixaAlfa()
	if !ok {
		return nil, 0, imagem.ErrVazia
	}
	a = a.Recorte(y0, x0, y1, x1)
	k := imagem.NativeScale(a)
	return a.Passo(k), k, nil
}

// arred é o round(x, n) do Python (arredondamento correto do valor binário, empate para par).
func arred(x float64, n int) float64 {
	v, _ := strconv.ParseFloat(strconv.FormatFloat(x, 'f', n, 64), 64)
	return v
}

// pct formata como o `:.0%` / `:.1%` do Python.
func pct(x float64, casas int) string { return strconv.FormatFloat(x*100, 'f', casas, 64) + "%" }

func f2(x float64) string { return strconv.FormatFloat(x, 'f', 2, 64) }

func (p *Pixely) camada1(a *imagem.RGBA, realismo string) (*Avaliacao, map[string]*hipotese, error) {
	av, err := p.Avaliar(a, realismo)
	if err != nil {
		return nil, nil, err
	}
	hip := map[string]*hipotese{}
	K := len(p.Defeitos)
	op := opacos(a)
	for i, d := range p.Defeitos {
		prob := av.P[d]
		if prob < LimiarHipotese {
			continue
		}
		reg := make([]bool, a.H*a.W)
		tem := false
		if av.Mapa != nil {
			for q := range reg {
				reg[q] = av.Mapa[q*K+i] >= LimiarRegiao
				tem = tem || reg[q]
			}
		}
		h := &hipotese{defeito: d, prob: prob, regiao: reg, doMapa: tem, estado: "aberta"}
		if !tem {
			h.regiao = append([]bool(nil), op...)
		}
		hip[d] = h
	}
	return av, hip, nil
}

func (p *Pixely) camada2(a *imagem.RGBA, realismo string, hip map[string]*hipotese, ordem []string) error {
	for _, d := range ordem {
		h := hip[d]
		if h.estado != "aberta" && h.estado != "instavel" && h.estado != "inconclusiva" {
			continue
		}
		h.voltas++
		fn, ok := corrige[d]
		if !ok {
			h.estado = "apenas_modelo"
			h.evidencia = append(h.evidencia, "sem teste contrafactual para este defeito; vale a probabilidade do modelo")
			continue
		}
		reg := h.regiao
		if h.estado != "aberta" {
			reg = opacos(a)
		}
		b := fn(a, reg)
		mud := imagem.FracaoMudada(a, b)
		if mud == 0 {
			h.estado = "invalidada"
			h.evidencia = append(h.evidencia, "a correção não encontrou nada a mudar na região")
			continue
		}
		if mud > MaxMudanca {
			h.estado = "apenas_modelo"
			h.evidencia = append(h.evidencia, fmt.Sprintf("correção mudaria %s da imagem: teste injusto", pct(mud, 0)))
			continue
		}
		av, err := p.Avaliar(b, realismo)
		if err != nil {
			return err
		}
		pb := av.P[d]
		queda := h.prob - pb
		pc := arred(pb, 4)
		h.probCorrigida = &pc
		switch {
		case queda >= Confirma && pb < 0.7*h.prob:
			h.estado, h.correcao = "confirmada", b
			h.evidencia = append(h.evidencia, fmt.Sprintf("corrigir %s dos pixels derrubou P(%s) de %s para %s", pct(mud, 1), d, f2(h.prob), f2(pb)))
		case queda < Invalida:
			h.estado = "invalidada"
			h.evidencia = append(h.evidencia, fmt.Sprintf("corrigir a região não mudou P(%s) (%s -> %s)", d, f2(h.prob), f2(pb)))
		default:
			if h.voltas < MaxVoltas {
				h.estado = "inconclusiva"
			} else {
				h.estado = "apenas_modelo"
			}
			h.evidencia = append(h.evidencia, fmt.Sprintf("queda parcial de P(%s): %s -> %s", d, f2(h.prob), f2(pb)))
		}
	}
	return nil
}

func (p *Pixely) camada3(a *imagem.RGBA, realismo string, hip map[string]*hipotese, ordem []string) ([]string, error) {
	var vivas []*hipotese
	for _, d := range ordem {
		if h := hip[d]; h.estado == "confirmada" || h.estado == "apenas_modelo" {
			vivas = append(vivas, h)
		}
	}
	if len(vivas) == 0 {
		return nil, nil
	}
	af, err := p.Avaliar(a.Espelho(), realismo)
	if err != nil {
		return nil, err
	}
	ah, err := p.Avaliar(imagem.HueRotate(a, 0.06), realismo)
	if err != nil {
		return nil, err
	}
	var voltar []string
	for _, h := range vivas {
		d := h.defeito
		pf, ph := af.P[d], ah.P[d]
		if math.Min(pf, ph) < 0.6*LimiarHipotese {
			h.evidencia = append(h.evidencia, fmt.Sprintf("instável: espelhada %s, matiz girado %s", f2(pf), f2(ph)))
			h.estado = "instavel"
			voltar = append(voltar, d)
		} else {
			h.evidencia = append(h.evidencia, fmt.Sprintf("estável a espelho (%s) e matiz (%s)", f2(pf), f2(ph)))
		}
	}
	if h, ok := hip["contorno_preto"]; realismo == "chibi" && ok && (h.estado == "confirmada" || h.estado == "apenas_modelo") {
		h.estado = "invalidada"
		h.evidencia = append(h.evidencia, "contorno completo é correto em chibi (§6)")
	}
	viva := func(k string) bool {
		h, ok := hip[k]
		return ok && (h.estado == "confirmada" || h.estado == "apenas_modelo")
	}
	if viva("flat") && viva("rgb_float") {
		hip["rgb_float"].evidencia = append(hip["rgb_float"].evidencia,
			"conflito com flat: gradiente em float e preenchimento chapado na mesma imagem; conferir peça a peça")
	}
	return voltar, nil
}

// Revisar roda as 3 camadas sobre a imagem bruta.
func (p *Pixely) Revisar(bruta *imagem.RGBA, realismo string) (*Resultado, error) {
	if realismo == "" {
		realismo = "desconhecido"
	}
	a, k, err := Preparar(bruta)
	if err != nil {
		return nil, err
	}
	av0, hip, err := p.camada1(a, realismo)
	if err != nil {
		return nil, err
	}
	// ordem de inserção das hipóteses (o dict do Python preserva a ordem)
	var ordem []string
	for _, d := range p.Defeitos {
		if _, ok := hip[d]; ok {
			ordem = append(ordem, d)
		}
	}
	atual := a
	retornos, voltas := 0, 0
	estados := func() map[string]string {
		m := map[string]string{}
		for d, h := range hip {
			m[d] = h.estado
		}
		return m
	}
	for voltas < MaxVoltas {
		voltas++
		antes := estados()
		if err := p.camada2(atual, realismo, hip, ordem); err != nil {
			return nil, err
		}
		var confirmadas []*hipotese
		for _, d := range ordem {
			if h := hip[d]; h.estado == "confirmada" && h.correcao != nil && !h.aplicada {
				confirmadas = append(confirmadas, h)
			}
		}
		for _, h := range confirmadas {
			reg := h.regiao
			if !h.doMapa {
				reg = opacos(atual)
			}
			atual = corrige[h.defeito](atual, reg)
			h.aplicada = true
		}
		if len(confirmadas) > 0 {
			_, novas, err := p.camada1(atual, realismo)
			if err != nil {
				return nil, err
			}
			for _, d := range p.Defeitos {
				if h, ok := novas[d]; ok {
					if _, existe := hip[d]; !existe {
						h.evidencia = append(h.evidencia, "surgiu depois das correções")
						hip[d] = h
						ordem = append(ordem, d)
					}
				}
			}
		}
		depois := estados()
		iguais := len(antes) == len(depois)
		for d, e := range depois {
			if antes[d] != e {
				iguais = false
			}
		}
		pendente := false
		for _, h := range hip {
			if h.estado == "aberta" || h.estado == "inconclusiva" {
				pendente = true
			}
		}
		if iguais && !pendente {
			voltar, err := p.camada3(atual, realismo, hip, ordem)
			if err != nil {
				return nil, err
			}
			if len(voltar) > 0 && retornos < MaxRetornos {
				retornos++
				continue
			}
			break
		}
	}
	avf, err := p.Avaliar(atual, realismo)
	if err != nil {
		return nil, err
	}
	cat, err := p.Categoria(a)
	if err != nil {
		return nil, err
	}
	rank := map[string]int{"confirmada": 0, "apenas_modelo": 1, "instavel": 2, "inconclusiva": 3, "invalidada": 4}
	hs := make([]*hipotese, 0, len(ordem))
	for _, d := range ordem {
		hs = append(hs, hip[d])
	}
	sort.SliceStable(hs, func(i, j int) bool {
		if rank[hs[i].estado] != rank[hs[j].estado] {
			return rank[hs[i].estado] < rank[hs[j].estado]
		}
		return hs[i].prob > hs[j].prob
	})
	rel := &Relatorio{Realismo: realismo, Categoria: cat.Categoria, Modo: cat.Modo, EscalaDesfeita: k,
		Tamanho: [2]int{a.W, a.H}, LimpoAntes: arred(av0.Limpo, 3), LimpoDepois: arred(avf.Limpo, 3), Voltas: voltas,
		Retornos: retornos, Defeitos: []Defeito{}}
	for _, h := range hs {
		x0, y0, x1, y1, n := a.W, a.H, -1, -1, 0
		for q, v := range h.regiao {
			if v {
				y, x := q/a.W, q%a.W
				x0, y0, x1, y1 = min(x0, x), min(y0, y), max(x1, x), max(y1, y)
				n++
			}
		}
		reg := Regiao{Pixels: n, DoMapa: h.doMapa}
		if n > 0 {
			reg.CaixaXYXY = []int{x0, y0, x1 + 1, y1 + 1}
		}
		ev := h.evidencia
		if ev == nil {
			ev = []string{}
		}
		rel.Defeitos = append(rel.Defeitos, Defeito{Defeito: h.defeito, Estado: h.estado, Prob: arred(h.prob, 3),
			ProbAposCorrecao: h.probCorrigida, Regiao: reg, Evidencia: ev, Regra: Regra[h.defeito]})
	}
	rel.Probabilidades = map[string]float64{}
	for _, d := range p.Defeitos {
		rel.Probabilidades[d] = arred(av0.P[d], 3)
	}
	rel.AbaixoLimiar = sinais(a, av0, p.Defeitos)
	rel.Confianca = &Confianca{Categoria: cat.Categorias, Modo: cat.Modos}
	return &Resultado{Relatorio: rel, Preparada: a, Corrigida: atual, Mapa: av0.Mapa}, nil
}

// caixa devolve a caixa [x0, y0, x1, y1) e a contagem dos pixels marcados.
func caixa(m []bool, w int) Regiao {
	x0, y0, x1, y1, n := w, len(m), -1, -1, 0
	for q, v := range m {
		if v {
			y, x := q/w, q%w
			x0, y0, x1, y1 = min(x0, x), min(y0, y), max(x1, x), max(y1, y)
			n++
		}
	}
	r := Regiao{Pixels: n, DoMapa: true}
	if n > 0 {
		r.CaixaXYXY = []int{x0, y0, x1 + 1, y1 + 1}
	}
	return r
}

// sinais: os MaxSinais defeitos mais prováveis abaixo de LimiarHipotese (com P > 0), com a região do mapa.
func sinais(a *imagem.RGBA, av *Avaliacao, defeitos []string) []Sinal {
	K := len(defeitos)
	op := opacos(a)
	var out []Sinal
	for i, d := range defeitos {
		prob := av.P[d]
		if prob >= LimiarHipotese || prob <= 0 {
			continue
		}
		s := Sinal{Defeito: d, Prob: arred(prob, 3)}
		if av.Mapa != nil && len(av.Mapa) == a.H*a.W*K {
			mx := 0.0
			for q := range op {
				if op[q] {
					mx = math.Max(mx, av.Mapa[q*K+i])
				}
			}
			s.MapaMax = arred(mx, 3)
			lim, crit := LimiarRegiao, "mapa>=0.5"
			if mx < LimiarRegiao {
				lim, crit = 0.8*mx, "pico do mapa (>=0.8 do máximo)"
			}
			m := make([]bool, len(op))
			for q := range m {
				m[q] = op[q] && mx > 0 && av.Mapa[q*K+i] >= lim
			}
			s.Criterio, s.Regiao = crit, caixa(m, a.W)
		} else {
			s.Criterio, s.Regiao = "sem mapa", Regiao{}
		}
		out = append(out, s)
	}
	sort.SliceStable(out, func(i, j int) bool { return out[i].Prob > out[j].Prob })
	if len(out) > MaxSinais {
		out = out[:MaxSinais]
	}
	return out
}
