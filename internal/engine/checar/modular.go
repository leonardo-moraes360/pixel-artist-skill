package checar

import (
	"fmt"
	"math"
	"path/filepath"

	"github.com/leonardo-moraes360/pixel-artist-skill/internal/engine/imagem"
)

// CamadaInfo resume uma camada individual (base ou overlay) na auditoria modular.
type CamadaInfo struct {
	Nome         string `json:"nome"`
	Tamanho      [2]int `json:"tamanho"`
	CaixaAlfa    []int  `json:"caixa_xyxy"`
	BaseY        int    `json:"base_y"`
	Opacos       int    `json:"opacos"`
	Cores        int    `json:"cores"`
	Buracos      int    `json:"buracos"`
	TocaBorda    bool   `json:"toca_borda"`
	QuadrosBorda int    `json:"quadros_toca_borda,omitempty"`
}

// RelatorioCamadas resume a consistência inter-camadas (paperdoll / equipamentos modulares).
type RelatorioCamadas struct {
	TotalCamadas     int          `json:"total_camadas"`
	DimensoesIguais  bool         `json:"dimensoes_iguais"`
	BaseSemFuro      bool         `json:"base_sem_furo"`
	BaseBuracos      int          `json:"base_buracos"`
	CompostoBuracos  int          `json:"composto_buracos"`
	CompostoCores    int          `json:"composto_cores"`
	CamadasTocaBorda int          `json:"camadas_toca_borda"`
	DesvioBaseYMax   int          `json:"desvio_base_y_max"`
	Camadas          []CamadaInfo `json:"camadas"`
}

// RelatorioNormalMap valida um mapa normal OpenGL (+Y up, Z > 0.5) contra o albedo.
type RelatorioNormalMap struct {
	Tamanho             [2]int  `json:"tamanho"`
	DimensoesIguais     bool    `json:"dimensoes_iguais"`
	AlfaFaltando        int     `json:"alfa_faltando"`
	AlfaSobrando        int     `json:"alfa_sobrando"`
	ZInvalidoPixels     int     `json:"z_invalido_pixels"`
	NormaInvalidaPixels int     `json:"norma_invalida_pixels"`
	BMedio              float64 `json:"b_medio"`
	DesvioXY            float64 `json:"desvio_xy"`
	Chapado             bool    `json:"chapado"`
	Valido              bool    `json:"valido"`
}

// RelatorioMascara valida uma máscara auxiliar (_pc.png / _m.png) contra o albedo.
type RelatorioMascara struct {
	Tamanho          [2]int `json:"tamanho"`
	DimensoesIguais  bool   `json:"dimensoes_iguais"`
	PixelsMascara    int    `json:"pixels_mascara"`
	ForaAlbedoPixels int    `json:"fora_albedo_pixels"`
	Valida           bool   `json:"valida"`
}

// RelatorioRampas valida o isolamento de cores reservadas para palette swap.
type RelatorioRampas struct {
	TotalReservadas   int      `json:"total_reservadas"`
	ComMascara        bool     `json:"com_mascara"`
	PixelsReservados  int      `json:"pixels_reservados"`
	VazamentoCores    int      `json:"vazamento_cores"`
	VazamentoPixels   int      `json:"vazamento_pixels"`
	ExemplosVazamento []string `json:"exemplos_vazamento,omitempty"`
	Isolada           bool     `json:"isolada"`
}

func checarCamadas(base *imagem.RGBA, basePath string, overlays []string, sheetSpec string) (*RelatorioCamadas, *imagem.RGBA, error) {
	rc := &RelatorioCamadas{
		TotalCamadas:    1 + len(overlays),
		DimensoesIguais: true,
		Camadas:         make([]CamadaInfo, 0, 1+len(overlays)),
	}
	var fw, fh int
	if sheetSpec != "" {
		var err error
		fw, fh, err = parseWxH(sheetSpec)
		if err != nil {
			return nil, nil, fmt.Errorf("--sheet: %w", err)
		}
		if base.W%fw != 0 || base.H%fh != 0 {
			return nil, nil, fmt.Errorf("base %dx%d não é múltipla do quadro %dx%d", base.W, base.H, fw, fh)
		}
	}

	composto := base.Copia()
	resumirCamada := func(im *imagem.RGBA, nome string) CamadaInfo {
		total := im.H * im.W
		op := make([]bool, total)
		nOp := 0
		for p := 0; p < total; p++ {
			if im.Pix[p*4+3] > 0 {
				op[p] = true
				nOp++
			}
		}
		cores, _, _ := imagem.Unicas(im, func(p int) bool { return op[p] })
		info := CamadaInfo{
			Nome:      nome,
			Tamanho:   [2]int{im.W, im.H},
			CaixaAlfa: []int{},
			Opacos:    nOp,
			Cores:     len(cores),
			Buracos:   contarBuracos(op, im.H, im.W),
		}
		if y0, x0, y1, x1, ok := im.CaixaAlfa(); ok {
			info.CaixaAlfa = []int{x0, y0, x1, y1}
			info.BaseY = y1
			info.TocaBorda = x0 == 0 || y0 == 0 || x1 == im.W || y1 == im.H
		}
		if fw > 0 && fh > 0 && im.W%fw == 0 && im.H%fh == 0 {
			for y := 0; y < im.H; y += fh {
				for x := 0; x < im.W; x += fw {
					q := im.Recorte(y, x, y+fh, x+fw)
					if y0, x0, y1, x1, ok := q.CaixaAlfa(); ok {
						if x0 == 0 || y0 == 0 || x1 == q.W || y1 == q.H {
							info.QuadrosBorda++
							info.TocaBorda = true
						}
					}
				}
			}
		}
		return info
	}

	baseInfo := resumirCamada(base, filepath.Base(basePath))
	rc.BaseBuracos = baseInfo.Buracos
	rc.BaseSemFuro = baseInfo.Buracos == 0
	if baseInfo.TocaBorda {
		rc.CamadasTocaBorda++
	}
	rc.Camadas = append(rc.Camadas, baseInfo)

	baseYRef := baseInfo.BaseY
	for _, camPath := range overlays {
		im, err := imagem.Ler(camPath)
		if err != nil {
			return nil, nil, fmt.Errorf("ler camada %s: %w", camPath, err)
		}
		if im.W != base.W || im.H != base.H {
			rc.DimensoesIguais = false
		}
		info := resumirCamada(im, filepath.Base(camPath))
		if info.TocaBorda {
			rc.CamadasTocaBorda++
		}
		// Desvio de pivô só conta quando a camada ultrapassa para baixo o pé da base (desalinhamento de chão).
		if baseYRef > 0 && info.BaseY > baseYRef {
			d := info.BaseY - baseYRef
			if d > rc.DesvioBaseYMax {
				rc.DesvioBaseYMax = d
			}
		}
		rc.Camadas = append(rc.Camadas, info)
		if im.W == composto.W && im.H == composto.H {
			comporSobre(composto, im)
		}
	}

	// Métricas da composição final
	total := composto.H * composto.W
	opC := make([]bool, total)
	for p := 0; p < total; p++ {
		if composto.Pix[p*4+3] > 0 {
			opC[p] = true
		}
	}
	rc.CompostoBuracos = contarBuracos(opC, composto.H, composto.W)
	coresC, _, _ := imagem.Unicas(composto, func(p int) bool { return opC[p] })
	rc.CompostoCores = len(coresC)

	return rc, composto, nil
}

// comporSobre aplica alpha-over de src sobre dst (mesmas dimensões).
func comporSobre(dst, src *imagem.RGBA) {
	n := dst.H * dst.W
	for p := 0; p < n; p++ {
		sa := src.Pix[p*4+3]
		if sa == 0 {
			continue
		}
		if sa == 255 || dst.Pix[p*4+3] == 0 {
			copy(dst.Pix[p*4:p*4+4], src.Pix[p*4:p*4+4])
			continue
		}
		a := float64(sa) / 255.0
		da := float64(dst.Pix[p*4+3]) / 255.0
		outA := a + da*(1-a)
		for c := 0; c < 3; c++ {
			v := (float64(src.Pix[p*4+c])*a + float64(dst.Pix[p*4+c])*da*(1-a)) / outA
			dst.Pix[p*4+c] = uint8(math.Round(v))
		}
		dst.Pix[p*4+3] = uint8(math.Round(outA * 255.0))
	}
}

func checarNormalMap(albedo *imagem.RGBA, normalPath string) (*RelatorioNormalMap, error) {
	nm, err := imagem.Ler(normalPath)
	if err != nil {
		return nil, fmt.Errorf("ler normal map %s: %w", normalPath, err)
	}
	rn := &RelatorioNormalMap{
		Tamanho:         [2]int{nm.W, nm.H},
		DimensoesIguais: nm.W == albedo.W && nm.H == albedo.H,
	}
	if !rn.DimensoesIguais {
		return rn, nil
	}

	n := albedo.H * albedo.W
	var sumB, sumX, sumY, sumX2, sumY2 float64
	nComum := 0
	for p := 0; p < n; p++ {
		oa := albedo.Pix[p*4+3] > 0
		on := nm.Pix[p*4+3] > 0
		if oa && !on {
			rn.AlfaFaltando++
			continue
		}
		if !oa && on {
			rn.AlfaSobrando++
			continue
		}
		if !oa {
			continue
		}
		nComum++
		r := float64(nm.Pix[p*4])
		g := float64(nm.Pix[p*4+1])
		b := float64(nm.Pix[p*4+2])
		sumB += b
		nx := r/127.5 - 1.0
		ny := g/127.5 - 1.0
		nz := b/127.5 - 1.0
		sumX += nx
		sumY += ny
		sumX2 += nx * nx
		sumY2 += ny * ny
		if nm.Pix[p*4+2] <= 127 {
			rn.ZInvalidoPixels++
		}
		norma := math.Sqrt(nx*nx + ny*ny + nz*nz)
		if norma < 0.85 || norma > 1.15 {
			rn.NormaInvalidaPixels++
		}
	}
	if nComum > 0 {
		fn := float64(nComum)
		rn.BMedio = arred(sumB/fn, 2)
		varX := math.Max(0, sumX2/fn-(sumX/fn)*(sumX/fn))
		varY := math.Max(0, sumY2/fn-(sumY/fn)*(sumY/fn))
		rn.DesvioXY = arred(math.Sqrt(varX+varY), 4)
		rn.Chapado = rn.DesvioXY < 0.02
	}
	rn.Valido = rn.DimensoesIguais && rn.AlfaFaltando == 0 && rn.AlfaSobrando == 0 && rn.ZInvalidoPixels == 0 && rn.NormaInvalidaPixels == 0
	return rn, nil
}

func checarMascara(albedo *imagem.RGBA, mascaraPath string) (*RelatorioMascara, error) {
	ms, err := imagem.Ler(mascaraPath)
	if err != nil {
		return nil, fmt.Errorf("ler máscara %s: %w", mascaraPath, err)
	}
	rm := &RelatorioMascara{
		Tamanho:         [2]int{ms.W, ms.H},
		DimensoesIguais: ms.W == albedo.W && ms.H == albedo.H,
	}
	if !rm.DimensoesIguais {
		return rm, nil
	}
	n := albedo.H * albedo.W
	for p := 0; p < n; p++ {
		// Pixel ativo na máscara: alfa > 0 e (se imagem totalmente opaca, RGB > 0).
		ativo := ms.Pix[p*4+3] > 0 && (ms.Pix[p*4] > 0 || ms.Pix[p*4+1] > 0 || ms.Pix[p*4+2] > 0 || ms.Pix[p*4+3] < 255)
		if !ativo {
			continue
		}
		rm.PixelsMascara++
		if albedo.Pix[p*4+3] == 0 {
			rm.ForaAlbedoPixels++
		}
	}
	rm.Valida = rm.DimensoesIguais && rm.ForaAlbedoPixels == 0
	return rm, nil
}

func checarRampasIsoladas(img *imagem.RGBA, rampasSpec, mascaraRampaPath string) (*RelatorioRampas, error) {
	cores, err := imagem.LerPaleta(rampasSpec)
	if err != nil {
		return nil, fmt.Errorf("rampas_isoladas: %w", err)
	}
	res := map[imagem.Cor]bool{}
	for _, c := range cores {
		res[c] = true
	}
	var mask *imagem.RGBA
	if mascaraRampaPath != "" {
		mask, err = imagem.Ler(mascaraRampaPath)
		if err != nil {
			return nil, fmt.Errorf("mascara_rampa: %w", err)
		}
		if mask.W != img.W || mask.H != img.H {
			return nil, fmt.Errorf("mascara_rampa %dx%d difere da imagem %dx%d", mask.W, mask.H, img.W, img.H)
		}
	}
	rr := &RelatorioRampas{
		TotalReservadas: len(res),
		ComMascara:      mask != nil,
	}
	vazCores := map[imagem.Cor]bool{}
	n := img.H * img.W
	for p := 0; p < n; p++ {
		if img.Pix[p*4+3] == 0 {
			continue
		}
		c := imagem.Cor{img.Pix[p*4], img.Pix[p*4+1], img.Pix[p*4+2]}
		if !res[c] {
			continue
		}
		rr.PixelsReservados++
		dentroMascara := false
		if mask != nil {
			dentroMascara = mask.Pix[p*4+3] > 0 && (mask.Pix[p*4] > 0 || mask.Pix[p*4+1] > 0 || mask.Pix[p*4+2] > 0)
		}
		if !dentroMascara {
			rr.VazamentoPixels++
			if !vazCores[c] {
				vazCores[c] = true
				if len(rr.ExemplosVazamento) < 10 {
					rr.ExemplosVazamento = append(rr.ExemplosVazamento, imagem.Hex(c))
				}
			}
		}
	}
	rr.VazamentoCores = len(vazCores)
	rr.Isolada = rr.VazamentoPixels == 0
	return rr, nil
}
