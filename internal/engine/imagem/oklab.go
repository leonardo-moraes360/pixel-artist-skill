package imagem

import (
	"math"
	"sort"
)

func srgbParaLinear(u uint8) float64 {
	c := float64(u) / 255.0
	if c <= 0.04045 {
		return c / 12.92
	}
	return math.Pow((c+0.055)/1.055, 2.4)
}

func linearParaSrgb(v float64) uint8 {
	if v <= 0 {
		return 0
	}
	if v >= 1 {
		return 255
	}
	var s float64
	if v <= 0.0031308 {
		s = 12.92 * v
	} else {
		s = 1.055*math.Pow(v, 1.0/2.4) - 0.055
	}
	n := math.Round(s * 255.0)
	if n < 0 {
		return 0
	}
	if n > 255 {
		return 255
	}
	return uint8(n)
}

// OKLab converte uma cor sRGB uint8 para o espaço perceptual OKLab (Björn Ottosson).
func OKLab(c Cor) [3]float64 {
	r := srgbParaLinear(c[0])
	g := srgbParaLinear(c[1])
	b := srgbParaLinear(c[2])

	l := math.Cbrt(math.Max(0.4122214708*r+0.5363325363*g+0.0514459929*b, 0))
	m := math.Cbrt(math.Max(0.2119034982*r+0.6806995451*g+0.1073969566*b, 0))
	s := math.Cbrt(math.Max(0.0883024619*r+0.2817188376*g+0.6299787005*b, 0))

	return [3]float64{
		0.2104542553*l + 0.7936177850*m - 0.0040720468*s,
		1.9779984951*l - 2.4285922050*m + 0.4505937099*s,
		0.0259040371*l + 0.7827717662*m - 0.8086757660*s,
	}
}

// OKLabParaCor converte coordenadas OKLab de volta para sRGB uint8 (com recorte no gamut [0, 1]).
func OKLabParaCor(lab [3]float64) Cor {
	L, a, b := lab[0], lab[1], lab[2]
	l := L + 0.3963377774*a + 0.2158037573*b
	m := L - 0.1055613458*a - 0.0638541728*b
	s := L - 0.0894841775*a - 1.2914855480*b

	l3, m3, s3 := l*l*l, m*m*m, s*s*s
	r := +4.0767416621*l3 - 3.3077115913*m3 + 0.2309699292*s3
	g := -1.2684380046*l3 + 2.6097574011*m3 - 0.3413193965*s3
	bl := -0.0041960863*l3 - 0.7034186147*m3 + 1.7076147010*s3
	return Cor{linearParaSrgb(r), linearParaSrgb(g), linearParaSrgb(bl)}
}

// DistOKLab2 devolve a distância euclidiana ao quadrado entre duas cores em OKLab.
func DistOKLab2(a, b [3]float64) float64 {
	d0, d1, d2 := a[0]-b[0], a[1]-b[1], a[2]-b[2]
	return d0*d0 + d1*d1 + d2*d2
}

// PaletaOKLab pré-calcula coordenadas OKLab de uma paleta para quantização perceptual uniforme.
type PaletaOKLab struct {
	Cores  []Cor
	OKLabs [][3]float64
	Conj   map[Cor]bool
}

// NovaPaletaOKLab prepara a tabela OKLab e o conjunto de pertinência exata.
func NovaPaletaOKLab(cores []Cor) *PaletaOKLab {
	p := &PaletaOKLab{
		Cores:  append([]Cor(nil), cores...),
		OKLabs: make([][3]float64, len(cores)),
		Conj:   make(map[Cor]bool, len(cores)),
	}
	for i, c := range cores {
		p.OKLabs[i] = OKLab(c)
		p.Conj[c] = true
	}
	return p
}

// MaisProxima devolve a cor da paleta mais próxima em distância euclidiana no espaço OKLab.
func (p *PaletaOKLab) MaisProxima(c Cor) Cor {
	if p.Conj[c] {
		return c
	}
	l := OKLab(c)
	melhor, dm := 0, math.Inf(1)
	for i, pl := range p.OKLabs {
		if d := DistOKLab2(l, pl); d < dm {
			melhor, dm = i, d
		}
	}
	return p.Cores[melhor]
}

// QuantizarOKLab extrai uma paleta unificada de até maxCores em OKLab a partir de cores únicas e seus pesos
// (frequência de pixels), usando inicialização determinística ponderada (farthest-point ponderado) + k-médias
// ponderado em OKLab. Quando maxCores <= 0, agrupa cores dentro de limiarOK (distância euclidiana em OKLab).
func QuantizarOKLab(cores []Cor, pesos []int, maxCores int, limiarOK float64) []Cor {
	n := len(cores)
	if n == 0 {
		return nil
	}
	ordem := make([]int, n)
	for i := range ordem {
		ordem[i] = i
	}
	sort.SliceStable(ordem, func(i, j int) bool {
		if pesos[ordem[i]] != pesos[ordem[j]] {
			return pesos[ordem[i]] > pesos[ordem[j]]
		}
		ci, cj := cores[ordem[i]], cores[ordem[j]]
		if ci[0] != cj[0] {
			return ci[0] < cj[0]
		}
		if ci[1] != cj[1] {
			return ci[1] < cj[1]
		}
		return ci[2] < cj[2]
	})

	labs := make([][3]float64, n)
	for i, c := range cores {
		labs[i] = OKLab(c)
	}

	if maxCores <= 0 {
		if limiarOK <= 0 {
			limiarOK = 0.04
		}
		lim2 := limiarOK * limiarOK
		var centros []int
		for _, idx := range ordem {
			perto := false
			for _, ci := range centros {
				if DistOKLab2(labs[ci], labs[idx]) < lim2 {
					perto = true
					break
				}
			}
			if !perto {
				centros = append(centros, idx)
			}
		}
		out := make([]Cor, len(centros))
		for i, ci := range centros {
			out[i] = cores[ci]
		}
		return out
	}

	if n <= maxCores {
		out := make([]Cor, n)
		for i, idx := range ordem {
			out[i] = cores[idx]
		}
		return out
	}

	// Inicialização determinística tipo k-means++: começa pela cor mais frequente e escolhe o ponto que maximiza
	// peso * min_dist^2 até os centros já escolhidos (preserva tanto massas grandes quanto acentos distintos).
	centros := make([][3]float64, 0, maxCores)
	centros = append(centros, labs[ordem[0]])
	minDist2 := make([]float64, n)
	for i := 0; i < n; i++ {
		minDist2[i] = DistOKLab2(labs[i], centros[0])
	}
	for len(centros) < maxCores {
		melhor := -1
		melhorScore := -1.0
		for _, idx := range ordem {
			score := float64(pesos[idx]) * minDist2[idx]
			if score > melhorScore {
				melhorScore = score
				melhor = idx
			}
		}
		if melhor < 0 || melhorScore == 0 {
			break
		}
		cNovo := labs[melhor]
		centros = append(centros, cNovo)
		for i := 0; i < n; i++ {
			if d := DistOKLab2(labs[i], cNovo); d < minDist2[i] {
				minDist2[i] = d
			}
		}
	}

	k := len(centros)
	atrib := make([]int, n)
	for i := range atrib {
		atrib[i] = -1
	}

	// Refinamento k-médias ponderado em OKLab (até 24 iterações).
	for it := 0; it < 24; it++ {
		mudou := false
		for i := 0; i < n; i++ {
			best, bd := 0, math.Inf(1)
			for j := 0; j < k; j++ {
				if d := DistOKLab2(labs[i], centros[j]); d < bd {
					best, bd = j, d
				}
			}
			if atrib[i] != best {
				atrib[i] = best
				mudou = true
			}
		}
		if !mudou {
			break
		}
		somaW := make([]float64, k)
		somaL := make([][3]float64, k)
		for i := 0; i < n; i++ {
			j := atrib[i]
			w := float64(pesos[i])
			somaW[j] += w
			somaL[j][0] += w * labs[i][0]
			somaL[j][1] += w * labs[i][1]
			somaL[j][2] += w * labs[i][2]
		}
		for j := 0; j < k; j++ {
			if somaW[j] > 0 {
				centros[j][0] = somaL[j][0] / somaW[j]
				centros[j][1] = somaL[j][1] / somaW[j]
				centros[j][2] = somaL[j][2] / somaW[j]
			}
		}
	}

	out := make([]Cor, 0, k)
	vistos := make(map[Cor]bool, k)
	for _, cl := range centros {
		c := OKLabParaCor(cl)
		if !vistos[c] {
			vistos[c] = true
			out = append(out, c)
		}
	}
	return out
}
