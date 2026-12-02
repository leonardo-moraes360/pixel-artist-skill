// Package revisor é o port do revisor em 3 camadas do pixely (pixely/revisor.py): decodifica as hipóteses de defeito
// do crítico com mapa por pixel, tenta invalidá-las por correção contrafactual na região e confere invariância a
// espelho e a matiz. Especificação: docs/desenvolvimento/binario.md.
package revisor

import (
	"fmt"
	"math"
	"sort"

	"github.com/leonardo-moraes360/pixel-artist-skill/internal/engine/imagem"
	"github.com/leonardo-moraes360/pixel-artist-skill/internal/engine/ort"
	"github.com/leonardo-moraes360/pixel-artist-skill/internal/models"
)

// loteJanelas limita quantas janelas vão ao crítico por chamada.
const loteJanelas = 8

// Pixely roda o crítico (probabilidade por defeito + mapa) e a categoria.
type Pixely struct {
	critico   *ort.Sessao
	categoria *ort.Sessao
	Defeitos  []string // sem 'limpo'
	condicoes []string
	cats      []string
	modos     []string
	S         int
	Versao    map[string]string
}

// Novo carrega os modelos embutidos.
func Novo() (*Pixely, error) {
	meta, err := models.Metadados()
	if err != nil {
		return nil, err
	}
	bc, err := models.ONNX(models.Critico)
	if err != nil {
		return nil, err
	}
	bk, err := models.ONNX(models.Categoria)
	if err != nil {
		return nil, err
	}
	sc, err := ort.NovaSessao(bc, []string{"x", "c"}, []string{"logits", "mapa"})
	if err != nil {
		return nil, fmt.Errorf("crítico: %w", err)
	}
	saidasK := []string{"logits"}
	if len(meta.Categoria.Modos) > 0 {
		saidasK = append(saidasK, "modo")
	}
	sk, err := ort.NovaSessao(bk, []string{"x"}, saidasK)
	if err != nil {
		return nil, fmt.Errorf("categoria: %w", err)
	}
	return &Pixely{critico: sc, categoria: sk, Defeitos: meta.Critico.Defeitos[1:], condicoes: meta.Critico.Condicoes,
		cats: meta.Categoria.Categorias, modos: meta.Categoria.Modos, S: meta.Critico.CriticCanvas, Versao: meta.Versao}, nil
}

type janela struct {
	img                *imagem.RGBA
	y, x, yc, xc, h, w int
}

func offsets(n, s int) []int {
	set := map[int]bool{}
	for v := 0; v < max(1, n-s+1); v += s / 2 {
		set[max(0, v)] = true
	}
	if n > s {
		set[n-s] = true
	}
	out := make([]int, 0, len(set))
	for v := range set {
		out = append(out, v)
	}
	sort.Ints(out)
	return out
}

func (p *Pixely) janelas(a *imagem.RGBA) []janela {
	S := p.S
	if a.H <= S && a.W <= S {
		return []janela{{imagem.PlaceNative(a, S), 0, 0, (S - a.H) / 2, (S - a.W) / 2, a.H, a.W}}
	}
	var out []janela
	for _, y := range offsets(a.H, S) {
		for _, x := range offsets(a.W, S) {
			q := a.Recorte(y, x, min(y+S, a.H), min(x+S, a.W))
			if _, _, _, _, ok := q.CaixaAlfa(); ok {
				out = append(out, janela{imagem.PlaceNative(q, S), y, x, (S - q.H) / 2, (S - q.W) / 2, q.H, q.W})
			}
		}
	}
	return out
}

// Avaliacao é a saída de avaliar: P por defeito (média entre janelas, 4 casas, float32 como no numpy), P(limpo) e
// o mapa (H*W*K, média nas sobreposições).
type Avaliacao struct {
	P     map[string]float64
	Limpo float64
	Mapa  []float64
	H, W  int
}

// Avaliar roda o crítico com o realismo pedido.
func (p *Pixely) Avaliar(a *imagem.RGBA, realismo string) (*Avaliacao, error) {
	js := p.janelas(a)
	B, S := len(js), p.S
	x := make([]float32, 0, B*4*S*S)
	for _, j := range js {
		x = append(x, imagem.ToArray(j.img)...)
	}
	ci := int64(0)
	for i, c := range p.condicoes {
		if c == realismo {
			ci = int64(i)
		}
	}
	// lotes de até loteJanelas: cada janela é independente (BatchNorm em modo de avaliação), então o resultado é o
	// mesmo de um lote único, com pico de memória limitado em imagens grandes
	por := 4 * S * S
	var logits, mapa []float32
	for i := 0; i < B; i += loteJanelas {
		n := min(loteJanelas, B-i)
		c := make([]int64, n)
		for k := range c {
			c[k] = ci
		}
		out, err := p.critico.Rodar(ort.Entrada{F32: x[i*por : (i+n)*por], Forma: []int64{int64(n), 4, int64(S), int64(S)}},
			ort.Entrada{I64: c, Forma: []int64{int64(n)}})
		if err != nil {
			return nil, err
		}
		logits = append(logits, out[0].Dados...)
		mapa = append(mapa, out[1].Dados...)
	}
	return p.combinar(a, js, logits, mapa), nil
}

// sigmoid32 imita 1/(1+exp(-x)) do numpy em float32.
func sigmoid32(v float32) float32 {
	e := float32(math.Exp(-float64(v)))
	return float32(1) / (float32(1) + e)
}

// somaPar é a soma pairwise do numpy (np.add.reduce em float32 num eixo contíguo).
func somaPar(a []float32) float32 {
	n := len(a)
	if n < 8 {
		var r float32
		for _, v := range a {
			r += v
		}
		return r
	}
	if n <= 128 {
		var r [8]float32
		copy(r[:], a[:8])
		i := 8
		for ; i < n-n%8; i += 8 {
			for j := 0; j < 8; j++ {
				r[j] += a[i+j]
			}
		}
		res := ((r[0] + r[1]) + (r[2] + r[3])) + ((r[4] + r[5]) + (r[6] + r[7]))
		for ; i < n; i++ {
			res += a[i]
		}
		return res
	}
	n2 := n / 2
	n2 -= n2 % 8
	return somaPar(a[:n2]) + somaPar(a[n2:])
}

// arred4 é ndarray.round(4) em float32 (multiplica, rint, divide).
func arred4(v float32) float32 {
	return float32(math.RoundToEven(float64(v*10000))) / 10000
}

func (p *Pixely) combinar(a *imagem.RGBA, js []janela, logits, mapaJ []float32) *Avaliacao {
	B, S, K := len(js), p.S, len(p.Defeitos)
	pr := make([]float32, B*K)
	for i, v := range logits {
		pr[i] = sigmoid32(v)
	}
	av := &Avaliacao{P: map[string]float64{}, H: a.H, W: a.W}
	// média por defeito ao longo das janelas (eixo 0, não contíguo: soma sequencial em float32)
	for k, d := range p.Defeitos {
		var s float32
		for b := 0; b < B; b++ {
			s += pr[b*K+k]
		}
		av.P[d] = float64(arred4(s / float32(B)))
	}
	prods := make([]float32, B)
	for b := 0; b < B; b++ {
		r := float32(1)
		for k := 0; k < K; k++ {
			r *= 1 - pr[b*K+k]
		}
		prods[b] = r
	}
	av.Limpo = float64(somaPar(prods) / float32(B))
	if mapaJ != nil {
		soma := make([]float64, a.H*a.W*K)
		n := make([]float64, a.H*a.W)
		for bi, j := range js {
			for yy := 0; yy < j.h; yy++ {
				for xx := 0; xx < j.w; xx++ {
					q := (j.y+yy)*a.W + j.x + xx
					n[q]++
					for k := 0; k < K; k++ {
						soma[q*K+k] += float64(sigmoid32(mapaJ[((bi*K+k)*S+j.yc+yy)*S+j.xc+xx]))
					}
				}
			}
		}
		for q := range n {
			for k := 0; k < K; k++ {
				soma[q*K+k] /= math.Max(n[q], 1)
			}
		}
		av.Mapa = soma
	}
	return av
}

// Classe é um rótulo do modelo de categoria com a probabilidade (softmax).
type Classe struct {
	Nome string  `json:"nome"`
	P    float64 `json:"p"`
}

// Classificacao: categoria e modo (nomes, o argmax) e as 3 classes mais prováveis de cada cabeça.
type Classificacao struct {
	Categoria  string
	Modo       string
	Categorias []Classe
	Modos      []Classe
}

// topClasses devolve as n classes mais prováveis, com P arredondada a 3 casas.
func topClasses(nomes []string, ps []float64, n int) []Classe {
	cs := make([]Classe, 0, len(nomes))
	for i, nome := range nomes {
		if i < len(ps) {
			cs = append(cs, Classe{Nome: nome, P: ps[i]})
		}
	}
	sort.SliceStable(cs, func(i, j int) bool { return cs[i].P > cs[j].P })
	if len(cs) > n {
		cs = cs[:n]
	}
	for i := range cs {
		cs[i].P = arred(cs[i].P, 3)
	}
	return cs
}

// Categoria devolve a categoria e o modo (nomes) da imagem, com as probabilidades.
func (p *Pixely) Categoria(a *imagem.RGBA) (*Classificacao, error) {
	x := imagem.ToArray(imagem.FitCanvas(a, 64))
	out, err := p.categoria.Rodar(ort.Entrada{F32: x, Forma: []int64{1, 4, 64, 64}})
	if err != nil {
		return nil, err
	}
	pc := imagem.Softmax(out[0].Dados)
	r := &Classificacao{Categoria: p.cats[imagem.Argmax(pc)], Categorias: topClasses(p.cats, pc, 3)}
	if len(out) > 1 && len(p.modos) > 0 {
		pm := imagem.Softmax(out[1].Dados)
		r.Modo = p.modos[imagem.Argmax(pm)]
		r.Modos = topClasses(p.modos, pm, 3)
	}
	return r, nil
}
