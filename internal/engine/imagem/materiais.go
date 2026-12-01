package imagem

import (
	"math"
	"math/bits"
)

// Lab converte RGB 8 bits em L*a*b* (D65), como pixely/corrupt.py:_lab.
func Lab(c Cor) [3]float64 {
	var lin [3]float64
	for i := 0; i < 3; i++ {
		v := float64(c[i]) / 255
		if v > 0.04045 {
			lin[i] = math.Pow((v+0.055)/1.055, 2.4)
		} else {
			lin[i] = v / 12.92
		}
	}
	m := [3][3]float64{{0.4124, 0.3576, 0.1805}, {0.2126, 0.7152, 0.0722}, {0.0193, 0.1192, 0.9505}}
	branco := [3]float64{0.95047, 1.0, 1.08883}
	var f [3]float64
	for i := 0; i < 3; i++ {
		x := (lin[0]*m[i][0] + lin[1]*m[i][1] + lin[2]*m[i][2]) / branco[i]
		if x > 0.008856 {
			f[i] = math.Cbrt(x)
		} else {
			f[i] = 7.787*x + 16.0/116
		}
	}
	return [3]float64{116*f[1] - 16, 500 * (f[0] - f[1]), 200 * (f[1] - f[2])}
}

// L devolve o L* de cada pixel (H*W), incluindo os transparentes.
func L(a *RGBA) []float64 {
	out := make([]float64, a.H*a.W)
	cache := map[Cor]float64{}
	for p := range out {
		c := Cor{a.Pix[p*4], a.Pix[p*4+1], a.Pix[p*4+2]}
		v, ok := cache[c]
		if !ok {
			v = Lab(c)[0]
			cache[c] = v
		}
		out[p] = v
	}
	return out
}

// Materiais rotula cada pixel por material, como pixely/corrupt.py:materials: -1 transparente, -2 muito escuro
// (L* < 22), senão o cluster do k-means em (a*, b*) das cores únicas (k = max(1, min(4, n_cores/2)), 12 iterações,
// inicialização `default_rng(0).choice(n, k, replace=False)` reproduzida bit a bit).
func Materiais(a *RGBA) []int {
	opaco := func(p int) bool { return a.Pix[p*4+3] > 0 }
	cores, inv, _ := Unicas(a, opaco)
	out := make([]int, a.H*a.W)
	for i := range out {
		out[i] = -1
	}
	if len(cores) == 0 {
		return out
	}
	n := len(cores)
	ab := make([][2]float64, n)
	escuro := make([]bool, n)
	for i, c := range cores {
		l := Lab(c)
		ab[i] = [2]float64{l[1], l[2]}
		escuro[i] = l[0] < 22
	}
	k := max(1, min(4, n/2))
	ini := NovoPCG64Semente0().Escolha(n, k)
	cent := make([][2]float64, k)
	for j, i := range ini {
		cent[j] = ab[i]
	}
	rot := make([]int, n)
	for it := 0; it < 12; it++ {
		for i := range ab {
			melhor, dm := 0, math.Inf(1)
			for j := range cent {
				d0, d1 := ab[i][0]-cent[j][0], ab[i][1]-cent[j][1]
				if d := d0*d0 + d1*d1; d < dm {
					melhor, dm = j, d
				}
			}
			rot[i] = melhor
		}
		for j := range cent {
			var s0, s1 float64
			c := 0
			for i := range ab {
				if rot[i] == j {
					s0 += ab[i][0]
					s1 += ab[i][1]
					c++
				}
			}
			if c > 0 {
				cent[j] = [2]float64{s0 / float64(c), s1 / float64(c)}
			}
		}
	}
	q := 0
	for p := 0; p < a.H*a.W; p++ {
		if !opaco(p) {
			continue
		}
		ci := inv[q]
		q++
		if escuro[ci] {
			out[p] = -2
		} else {
			out[p] = rot[ci]
		}
	}
	return out
}

// PCG64 reproduz o gerador padrão do numpy (PCG XSL-RR 128/64), com a saída de 32 bits bufferizada como no numpy.
type PCG64 struct {
	hi, lo, incHi, incLo uint64
	temU32               bool
	u32                  uint32
}

const multHi, multLo = 0x2360ED051FC65DA4, 0x4385DF649FCCF645

// NovoPCG64Semente0 devolve o estado de np.random.default_rng(0).
func NovoPCG64Semente0() *PCG64 {
	return &PCG64{hi: 0x1aa1b5345996452d, lo: 0x09585eb7a69561e3, incHi: 0x418ddadb3af71a82, incLo: 0x588133bc447873a9}
}

// Prox64 avança o estado e devolve 64 bits (random_raw).
func (g *PCG64) Prox64() uint64 {
	// estado = estado * mult + inc (mod 2^128)
	h, l := bits.Mul64(g.lo, multLo)
	h += g.hi*multLo + g.lo*multHi
	l, c := bits.Add64(l, g.incLo, 0)
	h, _ = bits.Add64(h, g.incHi, c)
	g.hi, g.lo = h, l
	rot := uint(g.hi >> 58)
	return bits.RotateLeft64(g.hi^g.lo, -int(rot))
}

func (g *PCG64) prox32() uint32 {
	if g.temU32 {
		g.temU32 = false
		return g.u32
	}
	v := g.Prox64()
	g.temU32 = true
	g.u32 = uint32(v >> 32)
	return uint32(v)
}

// limitado devolve um inteiro em [0, rng] (random_bounded_uint64 com Lemire de 32 bits, para rng < 2^32-1).
func (g *PCG64) limitado(rng uint64) uint64 {
	if rng == 0 {
		return 0
	}
	ex := uint64(uint32(rng) + 1)
	m := uint64(g.prox32()) * ex
	lo := uint32(m)
	if uint64(lo) < ex {
		lim := uint32((0xFFFFFFFF - rng) % ex)
		for lo < lim {
			m = uint64(g.prox32()) * ex
			lo = uint32(m)
		}
	}
	return m >> 32
}

// Escolha reproduz Generator.choice(n, k, replace=False) do numpy.
func (g *PCG64) Escolha(n, k int) []int {
	out := make([]int, k)
	if n > 10000 && k > n/50 {
		idx := make([]int, n)
		for i := range idx {
			idx[i] = i
		}
		for i := n - 1; i >= max(n-k, 1); i-- {
			j := int(g.limitado(uint64(i)))
			idx[i], idx[j] = idx[j], idx[i]
		}
		copy(out, idx[n-k:])
		return out
	}
	visto := map[int]bool{}
	for j := n - k; j < n; j++ {
		v := int(g.limitado(uint64(j)))
		if !visto[v] {
			visto[v] = true
			out[j-n+k] = v
		} else {
			visto[j] = true
			out[j-n+k] = j
		}
	}
	for i := k - 1; i >= 1; i-- {
		j := int(g.limitado(uint64(i)))
		out[i], out[j] = out[j], out[i]
	}
	return out
}

// ErosaoBinaria faz ndimage.binary_erosion com a cruz 3x3 e borda 0.
func ErosaoBinaria(m []bool, h, w int) []bool {
	out := make([]bool, h*w)
	for y := 1; y < h-1; y++ {
		for x := 1; x < w-1; x++ {
			p := y*w + x
			out[p] = m[p] && m[p-1] && m[p+1] && m[p-w] && m[p+w]
		}
	}
	return out
}

// MaisProximo devolve, para cada pixel de `alvo`, o índice (y*w+x) do pixel de `fonte` mais próximo em distância
// euclidiana. Usa a transformada de features de ndimage.distance_transform_edt(~fonte, return_indices=True) do scipy
// (Voronoi de Maurer, passo por eixo), para empatar do mesmo jeito.
func MaisProximo(alvo, fonte []bool, h, w int) map[int]int {
	fy, fx := TransformadaFeatures(fonte, h, w)
	out := map[int]int{}
	for p, a := range alvo {
		if a && fy[p] >= 0 {
			out[p] = fy[p]*w + fx[p]
		}
	}
	return out
}

// TransformadaFeatures é o NI_EuclideanFeatureTransform do scipy em 2D: para cada pixel, a coordenada (y, x) do pixel
// de `fonte` mais próximo (-1 se não há nenhum).
func TransformadaFeatures(fonte []bool, h, w int) (fy, fx []int) {
	fy, fx = make([]int, h*w), make([]int, h*w)
	// eixo 0 (y), coluna a coluna
	f := make([][2]int, max(h, w))
	g := make([]int, max(h, w))
	for x := 0; x < w; x++ {
		for y := 0; y < h; y++ {
			p := y*w + x
			if !fonte[p] {
				fy[p], fx[p] = -1, 0
			} else {
				fy[p], fx[p] = y, x
			}
		}
		voronoi(fy, fx, h, func(i int) int { return i*w + x }, [2]int{0, x}, 0, f, g)
	}
	// eixo 1 (x), linha a linha
	for y := 0; y < h; y++ {
		voronoi(fy, fx, w, func(i int) int { return y*w + i }, [2]int{y, 0}, 1, f, g)
	}
	return fy, fx
}

// voronoi é o _VoronoiFT do scipy (sampling = nil) sobre uma linha de comprimento n ao longo do eixo d.
func voronoi(fy, fx []int, n int, pos func(int) int, coor [2]int, d int, f [][2]int, g []int) {
	for i := 0; i < n; i++ {
		f[i] = [2]int{fy[pos(i)], fx[pos(i)]}
	}
	o := 1 - d // o outro eixo
	l := -1
	for i := 0; i < n; i++ {
		if f[i][0] < 0 {
			continue
		}
		fd := float64(f[i][d])
		tw := float64(f[i][o] - coor[o])
		wR := tw * tw
		for l >= 1 {
			i1, i2 := g[l], g[l-1]
			f1 := float64(f[i1][d])
			a := f1 - float64(f[i2][d])
			b := fd - f1
			c := a + b
			tu, tv := float64(f[i2][o]-coor[o]), float64(f[i1][o]-coor[o])
			uR, vR := tu*tu, tv*tv
			if c*vR-b*uR-a*wR-a*b*c <= 0 {
				break
			}
			l--
		}
		l++
		g[l] = i
	}
	maxl := l
	if maxl < 0 {
		return
	}
	dist := func(k, i int) float64 {
		var s float64
		for jj := 0; jj < 2; jj++ {
			var t float64
			if jj == d {
				t = float64(f[g[k]][jj] - i)
			} else {
				t = float64(f[g[k]][jj] - coor[jj])
			}
			s += t * t
		}
		return s
	}
	l = 0
	for i := 0; i < n; i++ {
		d1 := dist(l, i)
		for l < maxl {
			d2 := dist(l+1, i)
			if d1 <= d2 {
				break
			}
			d1 = d2
			l++
		}
		k := g[l]
		fy[pos(i)], fx[pos(i)] = f[k][0], f[k][1]
	}
}

// FracaoMudada é corrupt.changed_frac: fração dos pixels (na união dos opacos) que mudaram.
func FracaoMudada(a, b *RGBA) float64 {
	m, d := 0, 0
	for p := 0; p < a.H*a.W; p++ {
		if a.Pix[p*4+3] > 0 || b.Pix[p*4+3] > 0 {
			m++
			i := p * 4
			if a.Pix[i] != b.Pix[i] || a.Pix[i+1] != b.Pix[i+1] || a.Pix[i+2] != b.Pix[i+2] || a.Pix[i+3] != b.Pix[i+3] {
				d++
			}
		}
	}
	return float64(d) / float64(max(m, 1))
}
