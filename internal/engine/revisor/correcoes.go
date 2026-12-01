package revisor

import (
	"sort"

	"github.com/leonardo-moraes360/pixel-artist-skill/internal/engine/imagem"
)

// Correções contrafactuais: cada uma mexe só na região (máscara H*W) e devolve uma imagem nova.

type correcao func(a *imagem.RGBA, reg []bool) *imagem.RGBA

var corrige = map[string]correcao{
	"chuvisco":       corrigeChuvisco,
	"alfa_parcial":   corrigeAlfa,
	"contorno_preto": corrigeContorno,
	"preto_puro":     corrigePreto,
	"reamostrado":    corrigePaleta,
	"grade":          corrigePaleta,
	"rgb_float":      corrigePaleta,
}

func opacos(a *imagem.RGBA) []bool {
	m := make([]bool, a.H*a.W)
	for p := range m {
		m[p] = a.Pix[p*4+3] > 0
	}
	return m
}

func mesmoPixel(a *imagem.RGBA, p, q int) bool {
	return a.Pix[p*4] == a.Pix[q*4] && a.Pix[p*4+1] == a.Pix[q*4+1] && a.Pix[p*4+2] == a.Pix[q*4+2] && a.Pix[p*4+3] == a.Pix[q*4+3]
}

// vizinhosIguais conta, como no Python, vizinhos idênticos com padding de zeros (pixel transparente zerado conta).
func vizinhosIguais(a *imagem.RGBA, y, x int) int {
	n := 0
	for dy := -1; dy <= 1; dy++ {
		for dx := -1; dx <= 1; dx++ {
			if dy == 0 && dx == 0 {
				continue
			}
			yy, xx := y+dy, x+dx
			p := a.I(y, x)
			if yy < 0 || yy >= a.H || xx < 0 || xx >= a.W {
				if a.Pix[p] == 0 && a.Pix[p+1] == 0 && a.Pix[p+2] == 0 && a.Pix[p+3] == 0 {
					n++
				}
				continue
			}
			if mesmoPixel(a, y*a.W+x, yy*a.W+xx) {
				n++
			}
		}
	}
	return n
}

// modaVizinhos: cor (RGBA) mais frequente entre os vizinhos opacos; empate fica com a primeira vista (dy, dx de -1 a 1).
func modaVizinhos(a *imagem.RGBA, y, x int) [4]uint8 {
	type cand struct {
		c [4]uint8
		n int
	}
	var cs []cand
	for dy := -1; dy <= 1; dy++ {
		for dx := -1; dx <= 1; dx++ {
			yy, xx := y+dy, x+dx
			if (dy == 0 && dx == 0) || yy < 0 || yy >= a.H || xx < 0 || xx >= a.W || a.Alfa(yy, xx) == 0 {
				continue
			}
			i := a.I(yy, xx)
			c := [4]uint8{a.Pix[i], a.Pix[i+1], a.Pix[i+2], a.Pix[i+3]}
			achou := false
			for k := range cs {
				if cs[k].c == c {
					cs[k].n++
					achou = true
				}
			}
			if !achou {
				cs = append(cs, cand{c, 1})
			}
		}
	}
	i := a.I(y, x)
	if len(cs) == 0 {
		return [4]uint8{a.Pix[i], a.Pix[i+1], a.Pix[i+2], a.Pix[i+3]}
	}
	m := 0
	for k := range cs {
		if cs[k].n > cs[m].n {
			m = k
		}
	}
	return cs[m].c
}

func corrigeChuvisco(a *imagem.RGBA, reg []bool) *imagem.RGBA {
	b := a.Copia()
	op := opacos(a)
	er := imagem.ErosaoBinaria(op, a.H, a.W)
	for y := 0; y < a.H; y++ {
		for x := 0; x < a.W; x++ {
			p := y*a.W + x
			if reg[p] && op[p] && er[p] && vizinhosIguais(a, y, x) == 0 {
				c := modaVizinhos(a, y, x)
				copy(b.Pix[p*4:p*4+4], c[:])
			}
		}
	}
	return b
}

func corrigeAlfa(a *imagem.RGBA, reg []bool) *imagem.RGBA {
	b := a.Copia()
	for p := 0; p < a.H*a.W; p++ {
		if reg[p] {
			if b.Pix[p*4+3] >= 128 {
				b.Pix[p*4+3] = 255
			} else {
				b.Pix[p*4+3] = 0
			}
		}
		if b.Pix[p*4+3] == 0 {
			b.Pix[p*4], b.Pix[p*4+1], b.Pix[p*4+2] = 0, 0, 0
		}
	}
	return b
}

// tomEscuroVizinho: cada pixel de alvo recebe o RGB mais escuro (menor L*) do material do pixel de fonte mais próximo.
func tomEscuroVizinho(a *imagem.RGBA, alvo, fonte []bool) *imagem.RGBA {
	b := a.Copia()
	if !algum(fonte) || !algum(alvo) {
		return b
	}
	mat := imagem.Materiais(a)
	L := imagem.L(a)
	prox := imagem.MaisProximo(alvo, fonte, a.H, a.W)
	for p := 0; p < a.H*a.W; p++ {
		if !alvo[p] {
			continue
		}
		m := mat[prox[p]]
		j, lmin := -1, 0.0
		for q := 0; q < a.H*a.W; q++ {
			if mat[q] == m && fonte[q] && (j < 0 || L[q] < lmin) {
				j, lmin = q, L[q]
			}
		}
		if j < 0 {
			continue
		}
		copy(b.Pix[p*4:p*4+3], a.Pix[j*4:j*4+3])
	}
	return b
}

func algum(m []bool) bool {
	for _, v := range m {
		if v {
			return true
		}
	}
	return false
}

func corrigeContorno(a *imagem.RGBA, reg []bool) *imagem.RGBA {
	op := opacos(a)
	er := imagem.ErosaoBinaria(op, a.H, a.W)
	L := imagem.L(a)
	alvo, fonte := make([]bool, len(op)), make([]bool, len(op))
	for p := range op {
		borda := op[p] && !er[p]
		alvo[p] = reg[p] && borda && L[p] < 25
		fonte[p] = op[p] && !borda && L[p] >= 25
	}
	return tomEscuroVizinho(a, alvo, fonte)
}

func corrigePreto(a *imagem.RGBA, reg []bool) *imagem.RGBA {
	op := opacos(a)
	alvo, fonte := make([]bool, len(op)), make([]bool, len(op))
	for p := range op {
		// como no Python: alvo = região & opaco & preto; fonte = opaco & ~alvo (preto fora da região é fonte)
		alvo[p] = reg[p] && op[p] && int(a.Pix[p*4])+int(a.Pix[p*4+1])+int(a.Pix[p*4+2]) < 30
		fonte[p] = op[p] && !alvo[p]
	}
	return tomEscuroVizinho(a, alvo, fonte)
}

// corrigePaleta encaixa a região nas até 32 cores mais frequentes (contagem >= max(2, 0,4% dos opacos)).
func corrigePaleta(a *imagem.RGBA, reg []bool) *imagem.RGBA {
	op := opacos(a)
	cores, _, cont := imagem.Unicas(a, func(p int) bool { return op[p] })
	ordem := make([]int, len(cores))
	for i := range ordem {
		ordem[i] = i
	}
	// numpy usa argsort(-cnt) (instável); aqui: contagem decrescente, empate pela ordem lexicográfica da cor
	sort.SliceStable(ordem, func(i, j int) bool { return cont[ordem[i]] > cont[ordem[j]] })
	if len(ordem) > 32 {
		ordem = ordem[:32]
	}
	nop := 0
	for _, v := range op {
		if v {
			nop++
		}
	}
	limiar := max(2, 0.004*float64(nop))
	var dom []imagem.Cor
	for _, i := range ordem {
		if float64(cont[i]) >= limiar {
			dom = append(dom, cores[i])
		}
	}
	b := a.Copia()
	if len(dom) < 2 {
		return b
	}
	for p := range op {
		if !reg[p] || !op[p] {
			continue
		}
		melhor, dm := 0, 1<<62
		for k, c := range dom {
			d0, d1, d2 := int(a.Pix[p*4])-int(c[0]), int(a.Pix[p*4+1])-int(c[1]), int(a.Pix[p*4+2])-int(c[2])
			if d := d0*d0 + d1*d1 + d2*d2; d < dm {
				melhor, dm = k, d
			}
		}
		copy(b.Pix[p*4:p*4+3], dom[melhor][:])
	}
	return b
}
