// Package gerador é o port da inferência do gerador condicionado do pixely (gerador/inferencia.py): a partir de um
// sprite, gera outra direção ou o próximo quadro com o DiT (ONNX), por Euler, e encaixa o resultado na paleta da
// origem, em escala nativa e com alfa binário.
package gerador

import (
	"fmt"
	"math"
	"math/rand/v2"

	"github.com/leonardo-moraes360/pixel-artist-skill/internal/engine/imagem"
	"github.com/leonardo-moraes360/pixel-artist-skill/internal/engine/ort"
	"github.com/leonardo-moraes360/pixel-artist-skill/internal/models"
)

// Direções e tarefas, na ordem dos embeddings do modelo.
var (
	Direcoes = []string{"costas", "esquerda", "frente", "direita"}
	Tarefas  = []string{"direcao", "proximo_quadro"}
)

const Lado = 64

// PassosPadrao: 8 passos dão o mesmo acerto que 32, 4x mais rápido (docs/resultados/integracao.md).
const PassosPadrao = 8

// Gerador roda o DiT.
type Gerador struct{ s *ort.Sessao }

// Novo carrega o modelo embutido.
func Novo() (*Gerador, error) {
	b, err := models.ONNX(models.Gerador)
	if err != nil {
		return nil, err
	}
	s, err := ort.NovaSessao(b, []string{"xt", "src", "t", "ds", "dt", "ta"}, []string{"x0"})
	if err != nil {
		return nil, fmt.Errorf("gerador: %w", err)
	}
	return &Gerador{s: s}, nil
}

func indice(lista []string, v string) (int64, error) {
	for i, x := range lista {
		if x == v {
			return int64(i), nil
		}
	}
	return 0, fmt.Errorf("%q inválido (use %v)", v, lista)
}

// Preparar binariza o alfa em 128, desfaz a escala inteira ANTES do recorte e põe o sprite num canvas 64x64 com os
// pés na base (y0 = 62 - H) e x centralizado.
func Preparar(a *imagem.RGBA) (*imagem.RGBA, error) {
	a = a.Copia()
	for p := 0; p < a.H*a.W; p++ {
		if a.Pix[p*4+3] < 128 {
			a.Pix[p*4], a.Pix[p*4+1], a.Pix[p*4+2], a.Pix[p*4+3] = 0, 0, 0, 0
		} else {
			a.Pix[p*4+3] = 255
		}
	}
	if k := imagem.NativeScale(a); k > 1 {
		a = a.Passo(k)
	}
	y0, x0, y1, x1, ok := a.CaixaAlfa()
	if !ok {
		return nil, imagem.ErrVazia
	}
	a = a.Recorte(y0, x0, y1, x1)
	if a.H > Lado || a.W > Lado {
		return nil, fmt.Errorf("sprite %dx%d maior que %dx%d em escala nativa", a.W, a.H, Lado, Lado)
	}
	c := imagem.Nova(Lado, Lado)
	yb := 0
	if a.H <= Lado-2 {
		yb = Lado - 2 - a.H
	}
	xb := (Lado - a.W) / 2
	for y := 0; y < a.H; y++ {
		copy(c.Pix[c.I(yb+y, xb):c.I(yb+y, xb+a.W-1)+4], a.Pix[a.I(y, 0):a.I(y, a.W-1)+4])
	}
	return c, nil
}

// paraArray: RGB pré-multiplicado em [-1, 1], alfa como 2a - 1 (gerador/inferencia.py:para_array).
func paraArray(a *imagem.RGBA) []float32 {
	n := a.H * a.W
	out := make([]float32, 4*n)
	for p := 0; p < n; p++ {
		al := float32(a.Pix[p*4+3]) / 255
		for c := 0; c < 3; c++ {
			out[c*n+p] = (float32(a.Pix[p*4+c])/255*2 - 1) * al
		}
		out[3*n+p] = al*2 - 1
	}
	return out
}

// ParaRGBA converte a saída (4, H, W) em RGBA com alfa binário e cores da paleta do sprite de origem.
func ParaRGBA(x []float32, src *imagem.RGBA) *imagem.RGBA {
	n := src.H * src.W
	out := imagem.Nova(src.H, src.W)
	pal, _, _ := imagem.Unicas(src, func(p int) bool { return src.Pix[p*4+3] > 0 })
	for p := 0; p < n; p++ {
		if x[3*n+p] <= 0 {
			continue
		}
		out.Pix[p*4+3] = 255
		if len(pal) == 0 {
			continue
		}
		var rgb [3]float64
		for c := 0; c < 3; c++ { // em float32, como o numpy: clip((x + 1) / 2, 0, 1) * 255
			v := (x[c*n+p] + 1) / 2
			v = min(max(v, 0), 1)
			rgb[c] = float64(v * 255)
		}
		melhor, dm := 0, math.Inf(1)
		for k, c := range pal {
			d0, d1, d2 := rgb[0]-float64(c[0]), rgb[1]-float64(c[1]), rgb[2]-float64(c[2])
			if d := d0*d0 + d1*d1 + d2*d2; d < dm {
				melhor, dm = k, d
			}
		}
		copy(out.Pix[p*4:p*4+3], pal[melhor][:])
	}
	return out
}

// Ruido gera o ruído inicial (normal padrão) com semente; não reproduz o numpy (ver docs/desenvolvimento/binario.md).
func Ruido(semente uint64) []float32 {
	r := rand.New(rand.NewPCG(semente, 0x9e3779b97f4a7c15))
	x := make([]float32, 4*Lado*Lado)
	for i := range x {
		x[i] = float32(r.NormFloat64())
	}
	return x
}

// Gerar aplica o DiT por Euler a partir do ruído e devolve o sprite (recortado pela caixa do alfa).
func (g *Gerador) Gerar(src *imagem.RGBA, de, para, tarefa string, passos int, ruido []float32) (*imagem.RGBA, error) {
	ds, err := indice(Direcoes, de)
	if err != nil {
		return nil, err
	}
	dt, err := indice(Direcoes, para)
	if err != nil {
		return nil, err
	}
	ta, err := indice(Tarefas, tarefa)
	if err != nil {
		return nil, err
	}
	if passos <= 0 {
		passos = PassosPadrao
	}
	s := paraArray(src)
	x := append([]float32(nil), ruido...)
	forma := []int64{1, 4, Lado, Lado}
	um := []int64{1}
	ts := make([]float32, passos+1)
	for i := range ts {
		ts[i] = float32(1 - float64(i)/float64(passos)) // np.linspace(1, 0, passos+1, dtype=float32)
	}
	for i := 0; i < passos; i++ {
		t, tn := ts[i], ts[i+1]
		out, err := g.s.Rodar(ort.Entrada{F32: x, Forma: forma}, ort.Entrada{F32: s, Forma: forma},
			ort.Entrada{F32: []float32{t}, Forma: um}, ort.Entrada{I64: []int64{ds}, Forma: um},
			ort.Entrada{I64: []int64{dt}, Forma: um}, ort.Entrada{I64: []int64{ta}, Forma: um})
		if err != nil {
			return nil, err
		}
		x0 := out[0].Dados
		if tn <= 0 {
			x = x0
			break
		}
		for k := range x {
			x[k] = x[k] + (tn-t)*(x[k]-x0[k])/t
		}
	}
	res := ParaRGBA(x, src)
	if y0, x0, y1, x1, ok := res.CaixaAlfa(); ok {
		res = res.Recorte(y0, x0, y1, x1)
	}
	return res, nil
}
