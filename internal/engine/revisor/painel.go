package revisor

import (
	"github.com/leonardo-moraes360/pixel-artist-skill/internal/engine/imagem"
)

// Painel monta original | mapa (defeito mais provável por pixel, colorido) | corrigida, ampliado z vezes.
func Painel(a, corrigida *imagem.RGBA, mapa []float64, nDefeitos, z int) *imagem.RGBA {
	H, W := a.H, a.W
	rgb := func(x *imagem.RGBA, y, xx int) [3]float64 {
		i := x.I(y, xx)
		al := float64(x.Pix[i+3]) / 255
		bg := 235.0
		if ((y+xx)/2)%2 == 1 {
			bg = 200
		}
		return [3]float64{float64(x.Pix[i])*al + bg*(1-al), float64(x.Pix[i+1])*al + bg*(1-al), float64(x.Pix[i+2])*al + bg*(1-al)}
	}
	cores := make([][3]float64, nDefeitos)
	for i := range cores {
		r, g, b := imagem.HSVParaRGB(float64(i)/float64(nDefeitos), 0.9, 1)
		cores[i] = [3]float64{float64(uint8(r * 255)), float64(uint8(g * 255)), float64(uint8(b * 255))}
	}
	larg := 3*W + 4
	out := imagem.Nova(H, larg)
	poe := func(y, x int, c [3]float64) {
		i := out.I(y, x)
		out.Pix[i], out.Pix[i+1], out.Pix[i+2], out.Pix[i+3] = uint8(c[0]), uint8(c[1]), uint8(c[2]), 255
	}
	for y := 0; y < H; y++ {
		for x := 0; x < W; x++ {
			poe(y, x, rgb(a, y, x))
			base := rgb(a, y, x)
			for c := range base {
				base[c] = float64(uint8(base[c])) * 0.45
			}
			if mapa != nil {
				q := y*W + x
				top, mx := 0, -1.0
				for k := 0; k < nDefeitos; k++ {
					if v := mapa[q*nDefeitos+k]; v > mx {
						top, mx = k, v
					}
				}
				if mx >= LimiarRegiao {
					for c := range base {
						base[c] = base[c]*0.3 + cores[top][c]*0.7
					}
				}
			}
			poe(y, W+2+x, base)
			poe(y, 2*W+4+x, rgb(corrigida, y, x))
		}
		for _, x := range []int{W, W + 1, 2*W + 2, 2*W + 3} {
			poe(y, x, [3]float64{255, 255, 255})
		}
	}
	return imagem.Repete(out, z)
}
