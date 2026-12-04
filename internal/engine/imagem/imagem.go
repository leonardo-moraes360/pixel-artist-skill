// Package imagem tem o pré-processamento do pixely (port de pixely/imagem.py e de partes de corrupt.py) e as
// operações de imagem que o revisor usa no lugar de numpy/scipy.
package imagem

import (
	"errors"
	"image"
	"image/color"
	_ "image/jpeg"
	"image/png"
	"io"
	"math"
	"os"
	"sort"
)

// RGBA é uma imagem H x W com 4 canais uint8, não pré-multiplicada (como um array numpy (H, W, 4)).
type RGBA struct {
	H, W int
	Pix  []uint8 // len = H*W*4, linha a linha
}

// Nova cria uma imagem transparente.
func Nova(h, w int) *RGBA { return &RGBA{H: h, W: w, Pix: make([]uint8, h*w*4)} }

// I é o índice do pixel (y, x) em Pix.
func (a *RGBA) I(y, x int) int { return (y*a.W + x) * 4 }

// Alfa devolve o alfa do pixel.
func (a *RGBA) Alfa(y, x int) uint8 { return a.Pix[a.I(y, x)+3] }

// Copia devolve uma cópia profunda.
func (a *RGBA) Copia() *RGBA {
	b := &RGBA{H: a.H, W: a.W, Pix: make([]uint8, len(a.Pix))}
	copy(b.Pix, a.Pix)
	return b
}

// Recorte devolve a[y0:y1, x0:x1] (cópia).
func (a *RGBA) Recorte(y0, x0, y1, x1 int) *RGBA {
	b := Nova(y1-y0, x1-x0)
	for y := y0; y < y1; y++ {
		copy(b.Pix[(y-y0)*b.W*4:(y-y0+1)*b.W*4], a.Pix[a.I(y, x0):a.I(y, x1-1)+4])
	}
	return b
}

// Passo devolve a[::k, ::k].
func (a *RGBA) Passo(k int) *RGBA {
	if k <= 1 {
		return a.Copia()
	}
	h, w := (a.H+k-1)/k, (a.W+k-1)/k
	b := Nova(h, w)
	for y := 0; y < h; y++ {
		for x := 0; x < w; x++ {
			copy(b.Pix[b.I(y, x):b.I(y, x)+4], a.Pix[a.I(y*k, x*k):a.I(y*k, x*k)+4])
		}
	}
	return b
}

// Espelho devolve a[:, ::-1].
func (a *RGBA) Espelho() *RGBA {
	b := Nova(a.H, a.W)
	for y := 0; y < a.H; y++ {
		for x := 0; x < a.W; x++ {
			copy(b.Pix[b.I(y, x):b.I(y, x)+4], a.Pix[a.I(y, a.W-1-x):a.I(y, a.W-1-x)+4])
		}
	}
	return b
}

// CaixaAlfa devolve a caixa (y0, x0, y1, x1) dos pixels com alfa > 0; ok = false se não houver nenhum.
func (a *RGBA) CaixaAlfa() (y0, x0, y1, x1 int, ok bool) {
	y0, x0, y1, x1 = a.H, a.W, -1, -1
	for y := 0; y < a.H; y++ {
		for x := 0; x < a.W; x++ {
			if a.Pix[a.I(y, x)+3] > 0 {
				y0, x0 = min(y0, y), min(x0, x)
				y1, x1 = max(y1, y), max(x1, x)
			}
		}
	}
	if y1 < 0 {
		return 0, 0, 0, 0, false
	}
	return y0, x0, y1 + 1, x1 + 1, true
}

// ErrVazia indica imagem sem nenhum pixel opaco.
var ErrVazia = errors.New("imagem sem pixels opacos")

// Ler decodifica uma imagem (PNG ou JPEG) como RGBA não pré-multiplicado, como `Image.open(p).convert('RGBA')` do PIL.
func Ler(caminho string) (*RGBA, error) {
	f, err := os.Open(caminho)
	if err != nil {
		return nil, err
	}
	defer f.Close()
	return Decodificar(f)
}

// Decodificar lê uma imagem (PNG ou JPEG) de r.
func Decodificar(r io.Reader) (*RGBA, error) {
	im, _, err := image.Decode(r)
	if err != nil {
		return nil, err
	}
	return DeImage(im), nil
}

// DeImage converte qualquer image.Image para RGBA não pré-multiplicado de 8 bits.
func DeImage(im image.Image) *RGBA {
	b := im.Bounds()
	a := Nova(b.Dy(), b.Dx())
	for y := 0; y < a.H; y++ {
		for x := 0; x < a.W; x++ {
			var c color.NRGBA
			switch p := im.(type) {
			case *image.NRGBA:
				c = p.NRGBAAt(b.Min.X+x, b.Min.Y+y)
			case *image.Paletted:
				c = color.NRGBAModel.Convert(p.At(b.Min.X+x, b.Min.Y+y)).(color.NRGBA)
			case *image.NRGBA64:
				c64 := p.NRGBA64At(b.Min.X+x, b.Min.Y+y)
				c = color.NRGBA{uint8(c64.R >> 8), uint8(c64.G >> 8), uint8(c64.B >> 8), uint8(c64.A >> 8)}
			case *image.Gray:
				g := p.GrayAt(b.Min.X+x, b.Min.Y+y).Y
				c = color.NRGBA{g, g, g, 255}
			case *image.Gray16:
				g := uint8(p.Gray16At(b.Min.X+x, b.Min.Y+y).Y >> 8)
				c = color.NRGBA{g, g, g, 255}
			default:
				c = color.NRGBAModel.Convert(im.At(b.Min.X+x, b.Min.Y+y)).(color.NRGBA)
			}
			i := a.I(y, x)
			a.Pix[i], a.Pix[i+1], a.Pix[i+2], a.Pix[i+3] = c.R, c.G, c.B, c.A
		}
	}
	return a
}

// Image converte para *image.NRGBA.
func (a *RGBA) Image() *image.NRGBA {
	im := image.NewNRGBA(image.Rect(0, 0, a.W, a.H))
	copy(im.Pix, a.Pix)
	return im
}

// Gravar salva como PNG.
func (a *RGBA) Gravar(caminho string) error {
	f, err := os.Create(caminho)
	if err != nil {
		return err
	}
	if err := png.Encode(f, a.Image()); err != nil {
		f.Close()
		return err
	}
	return f.Close()
}

// NativeScale é o maior fator inteiro k (8, 6, 5, 4, 3, 2) tal que a imagem é ampliação nearest exata por k.
func NativeScale(a *RGBA) int {
	for _, k := range []int{8, 6, 5, 4, 3, 2} {
		if a.H%k != 0 || a.W%k != 0 {
			continue
		}
		ok := true
		for y := 0; y < a.H && ok; y++ {
			for x := 0; x < a.W; x++ {
				i, j := a.I(y, x), a.I(y-y%k, x-x%k)
				if a.Pix[i] != a.Pix[j] || a.Pix[i+1] != a.Pix[j+1] || a.Pix[i+2] != a.Pix[j+2] || a.Pix[i+3] != a.Pix[j+3] {
					ok = false
					break
				}
			}
		}
		if ok {
			return k
		}
	}
	return 1
}

// ToArray converte para float32 (4, H, W): RGB em [-1, 1] pré-multiplicado pelo alfa, alfa em [0, 1].
func ToArray(a *RGBA) []float32 {
	n := a.H * a.W
	out := make([]float32, 4*n)
	for p := 0; p < n; p++ {
		al := float32(a.Pix[p*4+3]) / 255
		for c := 0; c < 3; c++ {
			v := float32(a.Pix[p*4+c]) / 255
			out[c*n+p] = (v - 0.5) / 0.5 * al
		}
		out[3*n+p] = al
	}
	return out
}

// PlaceNative põe o sprite centralizado num canvas size x size, em escala nativa. Maior que o canvas: recorta o
// primeiro trecho size x size (o revisor nunca passa imagem maior; ver pixely/imagem.py).
func PlaceNative(a *RGBA, size int) *RGBA {
	if a.H > size || a.W > size {
		a = a.Recorte(0, 0, min(a.H, size), min(a.W, size))
	}
	c := Nova(size, size)
	y0, x0 := (size-a.H)/2, (size-a.W)/2
	for y := 0; y < a.H; y++ {
		copy(c.Pix[c.I(y0+y, x0):c.I(y0+y, x0+a.W-1)+4], a.Pix[a.I(y, 0):a.I(y, a.W-1)+4])
	}
	return c
}

// FitCanvas encaixa o sprite em size x size por fator inteiro (nearest), centralizado.
func FitCanvas(a *RGBA, size int) *RGBA {
	m := max(a.H, a.W)
	if m > size {
		k := int(math.Ceil(float64(m) / float64(size)))
		a = a.Passo(k)
	} else {
		k := max(1, size/m)
		a = Repete(a, k)
	}
	h, w := min(a.H, size), min(a.W, size)
	c := Nova(size, size)
	y0, x0 := (size-a.H)/2, (size-a.W)/2
	for y := 0; y < h; y++ {
		for x := 0; x < w; x++ {
			copy(c.Pix[c.I(y0+y, x0+x):c.I(y0+y, x0+x)+4], a.Pix[a.I(y, x):a.I(y, x)+4])
		}
	}
	return c
}

// Repete amplia por nearest com fator inteiro k.
func Repete(a *RGBA, k int) *RGBA {
	b := Nova(a.H*k, a.W*k)
	for y := 0; y < b.H; y++ {
		for x := 0; x < b.W; x++ {
			copy(b.Pix[b.I(y, x):b.I(y, x)+4], a.Pix[a.I(y/k, x/k):a.I(y/k, x/k)+4])
		}
	}
	return b
}

// Cor é um RGB de 8 bits.
type Cor [3]uint8

func menorCor(p, q Cor) bool {
	if p[0] != q[0] {
		return p[0] < q[0]
	}
	if p[1] != q[1] {
		return p[1] < q[1]
	}
	return p[2] < q[2]
}

// Unicas devolve as cores RGB distintas dos pixels selecionados, em ordem lexicográfica (np.unique(axis=0)), o índice
// de cada pixel selecionado na lista (return_inverse) e a contagem de cada cor (return_counts).
func Unicas(a *RGBA, sel func(i int) bool) (cores []Cor, inv []int, cont []int) {
	idx := map[Cor]int{}
	var pixels []Cor
	for p := 0; p < a.H*a.W; p++ {
		if !sel(p) {
			continue
		}
		c := Cor{a.Pix[p*4], a.Pix[p*4+1], a.Pix[p*4+2]}
		pixels = append(pixels, c)
		if _, ok := idx[c]; !ok {
			idx[c] = 0
			cores = append(cores, c)
		}
	}
	sort.Slice(cores, func(i, j int) bool { return menorCor(cores[i], cores[j]) })
	for i, c := range cores {
		idx[c] = i
	}
	cont = make([]int, len(cores))
	inv = make([]int, len(pixels))
	for i, c := range pixels {
		inv[i] = idx[c]
		cont[idx[c]]++
	}
	return cores, inv, cont
}

// HueRotate gira o matiz (HLS) das cores opacas em dh, como pixely/imagem.py:hue_rotate.
func HueRotate(a *RGBA, dh float64) *RGBA {
	if dh == 0 {
		return a
	}
	opaco := func(p int) bool { return a.Pix[p*4+3] > 0 }
	cores, inv, _ := Unicas(a, opaco)
	if len(cores) == 0 {
		return a
	}
	novas := make([]Cor, len(cores))
	for i, c := range cores {
		h, l, s := RGBParaHLS(float64(c[0])/255, float64(c[1])/255, float64(c[2])/255)
		r, g, b := HLSParaRGB(math.Mod(h+dh, 1), l, s)
		novas[i] = Cor{roundHalfEven(r * 255), roundHalfEven(g * 255), roundHalfEven(b * 255)}
	}
	out := a.Copia()
	k := 0
	for p := 0; p < a.H*a.W; p++ {
		if !opaco(p) {
			continue
		}
		c := novas[inv[k]]
		out.Pix[p*4], out.Pix[p*4+1], out.Pix[p*4+2] = c[0], c[1], c[2]
		k++
	}
	return out
}

func roundHalfEven(v float64) uint8 { return uint8(math.RoundToEven(v)) }

// RGBParaHLS e HLSParaRGB seguem o módulo colorsys do Python.
func RGBParaHLS(r, g, b float64) (h, l, s float64) {
	maxc, minc := math.Max(r, math.Max(g, b)), math.Min(r, math.Min(g, b))
	soma := maxc + minc
	rng := maxc - minc
	l = soma / 2
	if minc == maxc {
		return 0, l, 0
	}
	if l <= 0.5 {
		s = rng / soma
	} else {
		s = rng / (2.0 - maxc - minc) // como o colorsys (gh-106498), não 2 - soma
	}
	rc, gc, bc := (maxc-r)/rng, (maxc-g)/rng, (maxc-b)/rng
	switch {
	case r == maxc:
		h = bc - gc
	case g == maxc:
		h = 2 + rc - bc
	default:
		h = 4 + gc - rc
	}
	h = pyMod(h/6, 1)
	return h, l, s
}

func HLSParaRGB(h, l, s float64) (r, g, b float64) {
	if s == 0 {
		return l, l, l
	}
	var m2 float64
	if l <= 0.5 {
		m2 = l * (1 + s)
	} else {
		m2 = l + s - (l * s)
	}
	m1 := 2*l - m2
	return hlsV(m1, m2, h+umTerco), hlsV(m1, m2, h), hlsV(m1, m2, h-umTerco)
}

const (
	umTerco   = 1.0 / 3.0
	umSexto   = 1.0 / 6.0
	doisTerco = 2.0 / 3.0
)

func hlsV(m1, m2, h float64) float64 {
	h = pyMod(h, 1)
	switch {
	case h < umSexto:
		return m1 + (m2-m1)*h*6
	case h < 0.5:
		return m2
	case h < doisTerco:
		return m1 + (m2-m1)*(doisTerco-h)*6
	}
	return m1
}

// pyMod é o % do Python para floats (resultado com o sinal do divisor).
func pyMod(a, b float64) float64 {
	r := math.Mod(a, b)
	if r != 0 && (r < 0) != (b < 0) {
		r += b
	}
	return r
}

// HSVParaRGB segue colorsys.hsv_to_rgb.
func HSVParaRGB(h, s, v float64) (r, g, b float64) {
	if s == 0 {
		return v, v, v
	}
	i := int(h * 6)
	f := h*6 - float64(i)
	p, q, t := v*(1-s), v*(1-s*f), v*(1-s*(1-f))
	switch i % 6 {
	case 0:
		return v, t, p
	case 1:
		return q, v, p
	case 2:
		return p, v, t
	case 3:
		return p, q, v
	case 4:
		return t, p, v
	}
	return v, p, q
}

// Sigmoid em float32, como torch.sigmoid / numpy float32.
func Sigmoid(x float32) float32 { return float32(1 / (1 + math.Exp(-float64(x)))) }

// Softmax em float64.
func Softmax(x []float32) []float64 {
	m := math.Inf(-1)
	for _, v := range x {
		m = math.Max(m, float64(v))
	}
	out := make([]float64, len(x))
	s := 0.0
	for i, v := range x {
		out[i] = math.Exp(float64(v) - m)
		s += out[i]
	}
	for i := range out {
		out[i] /= s
	}
	return out
}

// Argmax devolve o índice do maior valor (o primeiro em empate, como numpy).
func Argmax[T float32 | float64](x []T) int {
	k := 0
	for i, v := range x {
		if v > x[k] {
			k = i
		}
	}
	return k
}
