// Package gerador é o port da inferência do gerador condicionado do pixely: a partir de um sprite, gera outra direção
// ou o próximo quadro com o DiT (ONNX), por Euler, em escala nativa, com alfa binário e só cores da paleta da origem.
//
// Dois formatos de modelo, pelo meta.json do pacote:
//   - paleta (g04 em diante): o modelo recebe a paleta da origem (`pal`, `pm`) e devolve, além do x0, logits por pixel
//     sobre transparente + cores da paleta; no último passo, argmax. Referência Python: treino/pixely/gerador/onnx_ref.py.
//   - RGB (g02): o x0 final é encaixado na paleta da origem pela menor distância (ParaRGBA).
package gerador

import (
	"fmt"
	"math"
	"math/rand/v2"
	"slices"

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

// KMax é o maior número de cores da paleta da origem que o modelo de paleta recebe (as de código RGB maior ficam de
// fora, como em treino/pixely/gerador/modelo_paleta.py).
const KMax = 256

// Gerador roda o DiT.
type Gerador struct {
	s      *ort.Sessao
	paleta bool
}

// Novo carrega o modelo embutido.
func Novo() (*Gerador, error) {
	b, err := models.ONNX(models.Gerador)
	if err != nil {
		return nil, err
	}
	m, err := models.Metadados()
	if err != nil {
		return nil, err
	}
	ents, saidas := []string{"xt", "src", "t", "ds", "dt", "ta"}, []string{"x0"}
	if m.Gerador.Paleta {
		ents, saidas = append(ents, "pal", "pm"), []string{"x0", "logits"}
	}
	s, err := ort.NovaSessao(b, ents, saidas)
	if err != nil {
		return nil, fmt.Errorf("gerador: %w", err)
	}
	return &Gerador{s: s, paleta: m.Gerador.Paleta}, nil
}

// Paleta devolve os códigos RGB (r<<16 | g<<8 | b) únicos dos pixels opacos, em ordem crescente, no máximo KMax.
func Paleta(a *imagem.RGBA) []int32 {
	vistos := map[int32]bool{}
	for p := 0; p < a.H*a.W; p++ {
		if a.Pix[p*4+3] > 0 {
			vistos[int32(a.Pix[p*4])<<16|int32(a.Pix[p*4+1])<<8|int32(a.Pix[p*4+2])] = true
		}
	}
	cod := make([]int32, 0, len(vistos))
	for c := range vistos {
		cod = append(cod, c)
	}
	slices.Sort(cod)
	if len(cod) > KMax {
		cod = cod[:KMax]
	}
	return cod
}

// entradasPaleta: `pal` (1, K, 3) em [-1, 1] e `pm` (1, K) com 1 em todas as cores.
func entradasPaleta(cod []int32) (pal, pm []float32) {
	pal = make([]float32, 3*len(cod))
	pm = make([]float32, len(cod))
	for k, c := range cod {
		for j, v := range [3]int32{(c >> 16) & 255, (c >> 8) & 255, c & 255} {
			pal[3*k+j] = float32(v)/255*2 - 1 // como o numpy: uint8 -> float32 / 255 * 2 - 1
		}
		pm[k] = 1
	}
	return pal, pm
}

// DeLogits escolhe, por pixel, a classe de maior logit (0 = transparente, k >= 1 = cor k-1 da paleta). Em empate,
// fica a primeira classe, como o argmax do numpy.
func DeLogits(logits []float32, cod []int32, lado int) *imagem.RGBA {
	n := lado * lado
	out := imagem.Nova(lado, lado)
	for p := 0; p < n; p++ {
		melhor := 0
		for k := 1; k <= len(cod); k++ {
			if logits[k*n+p] > logits[melhor*n+p] {
				melhor = k
			}
		}
		if melhor == 0 {
			continue
		}
		c := cod[melhor-1]
		out.Pix[p*4], out.Pix[p*4+1], out.Pix[p*4+2], out.Pix[p*4+3] = uint8(c>>16), uint8(c>>8), uint8(c), 255
	}
	return out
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
	var cod []int32
	var extra []ort.Entrada
	if g.paleta {
		cod = Paleta(src)
		if len(cod) == 0 {
			return nil, imagem.ErrVazia
		}
		pal, pm := entradasPaleta(cod)
		extra = []ort.Entrada{{F32: pal, Forma: []int64{1, int64(len(cod)), 3}}, {F32: pm, Forma: []int64{1, int64(len(cod))}}}
	}
	var logits []float32
	for i := 0; i < passos; i++ {
		t, tn := ts[i], ts[i+1]
		ents := append([]ort.Entrada{{F32: x, Forma: forma}, {F32: s, Forma: forma},
			{F32: []float32{t}, Forma: um}, {I64: []int64{ds}, Forma: um},
			{I64: []int64{dt}, Forma: um}, {I64: []int64{ta}, Forma: um}}, extra...)
		out, err := g.s.Rodar(ents...)
		if err != nil {
			return nil, err
		}
		x0 := out[0].Dados
		if g.paleta {
			logits = out[1].Dados
		}
		if tn <= 0 {
			x = x0
			break
		}
		for k := range x {
			x[k] = x[k] + (tn-t)*(x[k]-x0[k])/t
		}
	}
	var res *imagem.RGBA
	if g.paleta {
		res = DeLogits(logits, cod, Lado)
	} else {
		res = ParaRGBA(x, src)
	}
	if y0, x0, y1, x1, ok := res.CaixaAlfa(); ok {
		res = res.Recorte(y0, x0, y1, x1)
	}
	return res, nil
}
