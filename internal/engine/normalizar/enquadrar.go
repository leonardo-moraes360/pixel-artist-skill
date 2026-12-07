package normalizar

import (
	"fmt"
	"math"
	"strings"

	"github.com/leonardo-moraes360/pixel-artist-skill/internal/engine/imagem"
)

type configEnquadrar struct {
	escala        float64
	ancora        string
	preenchimento string
	modoFill      string // "transparente" | "solido" | "estender-borda"
	corSolida     imagem.Cor
}

func parseEnquadramento(escala float64, ancora, preenchimento string) (configEnquadrar, error) {
	if escala == 0 {
		escala = 1.5
	}
	if escala < 1.0 || escala > 3.0 {
		return configEnquadrar{}, fmt.Errorf("escala %.3f fora da faixa permitida [1.0, 3.0]", escala)
	}
	anc := strings.TrimSpace(strings.ToLower(ancora))
	if anc == "" {
		anc = "centro"
	}
	switch anc {
	case "centro", "base", "esquerda", "direita", "topo":
	default:
		return configEnquadrar{}, fmt.Errorf("âncora inválida %q (use centro, base, esquerda, direita ou topo)", ancora)
	}

	preRaw := strings.TrimSpace(strings.ToLower(preenchimento))
	if preRaw == "" {
		preRaw = "transparente"
	}
	cfg := configEnquadrar{
		escala:        arred(escala, 3),
		ancora:        anc,
		preenchimento: preRaw,
	}
	switch {
	case preRaw == "transparente":
		cfg.modoFill = "transparente"
	case preRaw == "estender-borda" || preRaw == "estender_borda":
		cfg.modoFill = "estender-borda"
		cfg.preenchimento = "estender-borda"
	case strings.HasPrefix(preRaw, "solido:"):
		hexStr := strings.TrimSpace(strings.TrimPrefix(preRaw, "solido:"))
		c, err := imagem.ParseHex(hexStr)
		if err != nil {
			return configEnquadrar{}, fmt.Errorf("preenchimento %q: %w", preenchimento, err)
		}
		cfg.modoFill = "solido"
		cfg.corSolida = c
		cfg.preenchimento = "solido:" + imagem.Hex(c)
	default:
		return configEnquadrar{}, fmt.Errorf("preenchimento inválido %q (use transparente, solido:#rrggbb ou estender-borda)", preenchimento)
	}
	return cfg, nil
}

func calcularEnquadramento(w, h int, cfg configEnquadrar) (novoW, novoH, offX, offY int) {
	novoW = max(w, int(math.Round(float64(w)*cfg.escala)))
	novoH = max(h, int(math.Round(float64(h)*cfg.escala)))
	switch cfg.ancora {
	case "base":
		offX = (novoW - w) / 2
		offY = novoH - h
	case "topo":
		offX = (novoW - w) / 2
		offY = 0
	case "esquerda":
		offX = 0
		offY = (novoH - h) / 2
	case "direita":
		offX = novoW - w
		offY = (novoH - h) / 2
	default: // centro
		offX = (novoW - w) / 2
		offY = (novoH - h) / 2
	}
	return novoW, novoH, offX, offY
}

// enquadrarImagem expande o canvas em escala nativa 1:1 (sem reamostrar) respeitando âncora e preenchimento.
func enquadrarImagem(src *imagem.RGBA, cfg configEnquadrar) (*imagem.RGBA, *RelatorioEnquadramento) {
	novoW, novoH, offX, offY := calcularEnquadramento(src.W, src.H, cfg)
	out := imagem.Nova(novoH, novoW)

	switch cfg.modoFill {
	case "solido":
		for y := 0; y < novoH; y++ {
			for x := 0; x < novoW; x++ {
				d := out.I(y, x)
				out.Pix[d], out.Pix[d+1], out.Pix[d+2], out.Pix[d+3] = cfg.corSolida[0], cfg.corSolida[1], cfg.corSolida[2], 255
			}
		}
		for y := 0; y < src.H; y++ {
			for x := 0; x < src.W; x++ {
				s := src.I(y, x)
				if src.Pix[s+3] > 0 {
					d := out.I(offY+y, offX+x)
					copy(out.Pix[d:d+4], src.Pix[s:s+4])
				}
			}
		}
	case "estender-borda":
		for y := 0; y < novoH; y++ {
			sy := max(0, min(src.H-1, y-offY))
			for x := 0; x < novoW; x++ {
				sx := max(0, min(src.W-1, x-offX))
				s := src.I(sy, sx)
				d := out.I(y, x)
				copy(out.Pix[d:d+4], src.Pix[s:s+4])
			}
		}
	default: // transparente
		for y := 0; y < src.H; y++ {
			for x := 0; x < src.W; x++ {
				s := src.I(y, x)
				d := out.I(offY+y, offX+x)
				copy(out.Pix[d:d+4], src.Pix[s:s+4])
			}
		}
	}

	rel := &RelatorioEnquadramento{
		Escala:        cfg.escala,
		Ancora:        cfg.ancora,
		Preenchimento: cfg.preenchimento,
		Origem:        [2]int{src.W, src.H},
		Destino:       [2]int{novoW, novoH},
		OffsetX:       offX,
		OffsetY:       offY,
	}
	return out, rel
}

// enquadrarSheet aplica o mesmo enquadramento 1:1 a cada célula (fw x fh) da spritesheet mantendo a grade.
func enquadrarSheet(sheet *imagem.RGBA, fw, fh int, cfg configEnquadrar) (*imagem.RGBA, *RelatorioEnquadramento) {
	cols := sheet.W / fw
	rows := sheet.H / fh
	novoW, novoH, offX, offY := calcularEnquadramento(fw, fh, cfg)
	out := imagem.Nova(rows*novoH, cols*novoW)
	for r := 0; r < rows; r++ {
		for c := 0; c < cols; c++ {
			cel := sheet.Recorte(r*fh, c*fw, (r+1)*fh, (c+1)*fw)
			enq, _ := enquadrarImagem(cel, cfg)
			for y := 0; y < novoH; y++ {
				for x := 0; x < novoW; x++ {
					s := enq.I(y, x)
					d := out.I(r*novoH+y, c*novoW+x)
					copy(out.Pix[d:d+4], enq.Pix[s:s+4])
				}
			}
		}
	}
	rel := &RelatorioEnquadramento{
		Escala:        cfg.escala,
		Ancora:        cfg.ancora,
		Preenchimento: cfg.preenchimento,
		Origem:        [2]int{fw, fh},
		Destino:       [2]int{novoW, novoH},
		OffsetX:       offX,
		OffsetY:       offY,
	}
	return out, rel
}

// aplicarPorQuadro executa fn isoladamente em cada célula fw x fh de uma spritesheet.
func aplicarPorQuadro(sheet *imagem.RGBA, fw, fh int, fn func(*imagem.RGBA) *imagem.RGBA) *imagem.RGBA {
	cols := sheet.W / fw
	rows := sheet.H / fh
	out := imagem.Nova(sheet.H, sheet.W)
	for r := 0; r < rows; r++ {
		for c := 0; c < cols; c++ {
			cel := sheet.Recorte(r*fh, c*fw, (r+1)*fh, (c+1)*fw)
			res := fn(cel)
			for y := 0; y < fh; y++ {
				for x := 0; x < fw; x++ {
					s := res.I(y, x)
					d := out.I(r*fh+y, c*fw+x)
					copy(out.Pix[d:d+4], res.Pix[s:s+4])
				}
			}
		}
	}
	return out
}
