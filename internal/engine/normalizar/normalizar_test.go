package normalizar

import (
	"image"
	"image/color"
	"image/jpeg"
	"os"
	"path/filepath"
	"testing"

	"github.com/leonardo-moraes360/pixel-artist-skill/internal/engine/imagem"
)

func TestNormalizarRecuperaGrade(t *testing.T) {
	dir := t.TempDir()
	// Sprite 8x6 ampliado 4x para 32x24 com um pouco de ruído nas bordas das células.
	orig := imagem.Nova(6, 8)
	pal := []imagem.Cor{{23, 16, 15}, {200, 120, 80}, {90, 150, 210}}
	for y := 0; y < 6; y++ {
		for x := 0; x < 8; x++ {
			p := orig.I(y, x)
			c := pal[(x+y)%len(pal)]
			orig.Pix[p], orig.Pix[p+1], orig.Pix[p+2], orig.Pix[p+3] = c[0], c[1], c[2], 255
		}
	}
	amp := ampliarNearest(orig, 4)
	inPath := filepath.Join(dir, "in.png")
	outPath := filepath.Join(dir, "out.png")
	if err := amp.Gravar(inPath); err != nil {
		t.Fatal(err)
	}

	rel, err := Normalizar(Pedido{
		Entrada: inPath,
		Saida:   outPath,
		Paleta:  "#17100f,#c87850,#5a96d2",
	})
	if err != nil {
		t.Fatal(err)
	}
	if rel.Nativo != [2]int{8, 6} {
		t.Fatalf("nativo=%v, esperado [8 6] (periodo=%v conf=%v)", rel.Nativo, rel.Periodo, rel.ConfiancaGrade)
	}
	if rel.Cores != 3 {
		t.Fatalf("cores=%d, esperado 3", rel.Cores)
	}
	if rel.ConfiancaGrade < 0.5 {
		t.Fatalf("confiança muito baixa: %v", rel.ConfiancaGrade)
	}
}

func TestNormalizarJPEGChromaKeyETamanho(t *testing.T) {
	dir := t.TempDir()
	// JPEG 64x64 com fundo magenta e quadrado azul no centro, encaixado para 16x16.
	src := image.NewNRGBA(image.Rect(0, 0, 64, 64))
	for y := 0; y < 64; y++ {
		for x := 0; x < 64; x++ {
			if x >= 16 && x < 48 && y >= 16 && y < 48 {
				src.SetNRGBA(x, y, color.NRGBA{R: 70, G: 130, B: 200, A: 255})
			} else {
				src.SetNRGBA(x, y, color.NRGBA{R: 255, G: 0, B: 255, A: 255})
			}
		}
	}
	inPath := filepath.Join(dir, "in.jpg")
	f, err := os.Create(inPath)
	if err != nil {
		t.Fatal(err)
	}
	if err := jpeg.Encode(f, src, &jpeg.Options{Quality: 92}); err != nil {
		t.Fatal(err)
	}
	f.Close()

	outPath := filepath.Join(dir, "out.png")
	rel, err := Normalizar(Pedido{
		Entrada:          inPath,
		Saida:            outPath,
		Tamanho:          "16x16",
		ChromaKey:        "#ff00ff",
		Paleta:           "#17100f,#4682c8",
		LimparFuros:      true,
		ContornoSeletivo: "#17100f",
	})
	if err != nil {
		t.Fatal(err)
	}
	if rel.Nativo != [2]int{16, 16} {
		t.Fatalf("nativo=%v, esperado [16 16]", rel.Nativo)
	}
	if !rel.Transparente {
		t.Fatalf("esperava fundo transparente após chroma-key")
	}
	if rel.Cores != 2 {
		t.Fatalf("cores=%d, esperado 2 (azul + contorno seletivo)", rel.Cores)
	}
}

func TestNormalizarComporContornoPosComposicao(t *testing.T) {
	dir := t.TempDir()
	// Base: quadrado azul x=2..8, y=4..12; overlay encostado à direita: quadrado vermelho x=8..13, y=4..12.
	// O contorno seletivo pós-composição NÃO deve pintar costura escura em x=7 (fronteira interna), só em x=12 e y=11.
	base := imagem.Nova(16, 16)
	for y := 4; y < 12; y++ {
		for x := 2; x < 8; x++ {
			p := base.I(y, x)
			base.Pix[p], base.Pix[p+1], base.Pix[p+2], base.Pix[p+3] = 70, 130, 200, 255
		}
	}
	over := imagem.Nova(16, 16)
	for y := 4; y < 12; y++ {
		for x := 8; x < 13; x++ {
			p := over.I(y, x)
			over.Pix[p], over.Pix[p+1], over.Pix[p+2], over.Pix[p+3] = 200, 70, 60, 255
		}
	}
	pBase := filepath.Join(dir, "base.png")
	pOver := filepath.Join(dir, "over.png")
	pOut := filepath.Join(dir, "out.png")
	if err := base.Gravar(pBase); err != nil {
		t.Fatal(err)
	}
	if err := over.Gravar(pOver); err != nil {
		t.Fatal(err)
	}

	rel, err := Normalizar(Pedido{
		Entrada:          pBase,
		Saida:            pOut,
		Compor:           []string{pOver},
		ContornoSeletivo: "#17100f",
	})
	if err != nil {
		t.Fatal(err)
	}
	if rel.CamadasCompostas != 1 || rel.Nativo != [2]int{16, 16} {
		t.Fatalf("relatório inesperado: %+v", rel)
	}
	out, err := imagem.Ler(pOut)
	if err != nil {
		t.Fatal(err)
	}
	// Fronteira interna (y=7, x=7) deve continuar azul (sem costura escura)
	pInt := out.I(7, 7)
	if out.Pix[pInt] != 70 || out.Pix[pInt+1] != 130 || out.Pix[pInt+2] != 200 {
		t.Errorf("costura interna indevida em (7,7): rgb=%v", out.Pix[pInt:pInt+3])
	}
	// Borda externa direita (y=7, x=12) deve receber contorno seletivo #17100f
	pExt := out.I(7, 12)
	if out.Pix[pExt] != 0x17 || out.Pix[pExt+1] != 0x10 || out.Pix[pExt+2] != 0x0f {
		t.Errorf("esperava contorno seletivo na borda externa (7,12): rgb=%v", out.Pix[pExt:pExt+3])
	}
}

func TestNormalizarEnquadrarAncorasEPreenchimentos(t *testing.T) {
	dir := t.TempDir()
	// Sprite 10x10 com borda colorida e miolo distinto para validar cópia 1:1 sem reamostragem.
	src := imagem.Nova(10, 10)
	for y := 0; y < 10; y++ {
		for x := 0; x < 10; x++ {
			p := src.I(y, x)
			if y == 0 || y == 9 || x == 0 || x == 9 {
				src.Pix[p], src.Pix[p+1], src.Pix[p+2], src.Pix[p+3] = 210, 80, 60, 255
			} else {
				src.Pix[p], src.Pix[p+1], src.Pix[p+2], src.Pix[p+3] = 60, 130, 200, 255
			}
		}
	}
	inPath := filepath.Join(dir, "sprite.png")
	if err := src.Gravar(inPath); err != nil {
		t.Fatal(err)
	}

	casos := []struct {
		ancora string
		escala float64
		fill   string
		offX   int
		offY   int
		w, h   int
	}{
		{"centro", 1.5, "transparente", 2, 2, 15, 15},
		{"base", 1.5, "transparente", 2, 5, 15, 15},
		{"topo", 2.0, "solido:#102030", 5, 0, 20, 20},
		{"esquerda", 1.5, "estender-borda", 0, 2, 15, 15},
		{"direita", 1.5, "transparente", 5, 2, 15, 15},
	}

	for _, c := range casos {
		outPath := filepath.Join(dir, "out_"+c.ancora+".png")
		rel, err := Normalizar(Pedido{
			Entrada:                inPath,
			Saida:                  outPath,
			Enquadrar:              true,
			EnquadrarEscala:        c.escala,
			EnquadrarAncora:        c.ancora,
			EnquadrarPreenchimento: c.fill,
		})
		if err != nil {
			t.Fatalf("âncora %s falhou: %v", c.ancora, err)
		}
		if rel.Enquadramento == nil {
			t.Fatalf("âncora %s: rel.Enquadramento ausente", c.ancora)
		}
		if rel.Nativo != [2]int{c.w, c.h} || rel.Enquadramento.OffsetX != c.offX || rel.Enquadramento.OffsetY != c.offY {
			t.Fatalf("âncora %s: nativo=%v off=(%d,%d), esperado (%d,%d) off=(%d,%d)",
				c.ancora, rel.Nativo, rel.Enquadramento.OffsetX, rel.Enquadramento.OffsetY, c.w, c.h, c.offX, c.offY)
		}
		out, err := imagem.Ler(outPath)
		if err != nil {
			t.Fatal(err)
		}
		// Confere preservação exata 1:1 de todos os pixels do sprite original no deslocamento reportado.
		for y := 0; y < 10; y++ {
			for x := 0; x < 10; x++ {
				sp := src.I(y, x)
				dp := out.I(c.offY+y, c.offX+x)
				for ch := 0; ch < 4; ch++ {
					if out.Pix[dp+ch] != src.Pix[sp+ch] {
						t.Fatalf("âncora %s: pixel (%d,%d) alterado em escala 1:1", c.ancora, x, y)
					}
				}
			}
		}
		// Confere preenchimento fora da região original.
		switch c.fill {
		case "transparente":
			if c.offY > 0 && out.Alfa(0, 0) != 0 {
				t.Errorf("âncora %s: esperava canto transparente", c.ancora)
			}
		case "solido:#102030":
			p := out.I(c.h-1, c.w-1)
			if out.Pix[p] != 0x10 || out.Pix[p+1] != 0x20 || out.Pix[p+2] != 0x30 || out.Pix[p+3] != 255 {
				t.Errorf("preenchimento solido incorreto no canto: %v", out.Pix[p:p+4])
			}
		case "estender-borda":
			p := out.I(0, c.w-1)
			if out.Pix[p] != 210 || out.Pix[p+1] != 80 || out.Pix[p+2] != 60 || out.Pix[p+3] != 255 {
				t.Errorf("estender-borda deveria replicar a cor da borda (210,80,60), veio %v", out.Pix[p:p+4])
			}
		}
	}

	// Erros esperados de validação
	if _, err := Normalizar(Pedido{Entrada: inPath, Saida: filepath.Join(dir, "bad.png"), Enquadrar: true, EnquadrarEscala: 4.0}); err == nil {
		t.Errorf("esperava erro para escala fora de [1.0, 3.0]")
	}
	if _, err := Normalizar(Pedido{Entrada: inPath, Saida: filepath.Join(dir, "bad2.png"), Enquadrar: true, EnquadrarAncora: "invalida"}); err == nil {
		t.Errorf("esperava erro para âncora inválida")
	}
}

func TestNormalizarSheetOKLabEliminaFlickerECombinaEnquadrar(t *testing.T) {
	dir := t.TempDir()
	// Folha 3 quadros 16x16 (48x16) com leve flicker cromático no quadro 1 e quadro 2.
	sheet := imagem.Nova(16, 48)
	tons := [3][2]imagem.Cor{
		{{200, 70, 60}, {60, 120, 190}},
		{{204, 72, 58}, {62, 118, 193}},
		{{198, 69, 62}, {58, 122, 188}},
	}
	for f := 0; f < 3; f++ {
		ox := f * 16
		for y := 3; y < 13; y++ {
			for x := 4; x < 12; x++ {
				p := sheet.I(y, ox+x)
				c := tons[f][0]
				if y >= 8 {
					c = tons[f][1]
				}
				sheet.Pix[p], sheet.Pix[p+1], sheet.Pix[p+2], sheet.Pix[p+3] = c[0], c[1], c[2], 255
			}
		}
	}
	inPath := filepath.Join(dir, "sheet_flicker.png")
	outPath := filepath.Join(dir, "sheet_oklab.png")
	if err := sheet.Gravar(inPath); err != nil {
		t.Fatal(err)
	}

	rel, err := Normalizar(Pedido{
		Entrada:         inPath,
		Saida:           outPath,
		Sheet:           "16x16",
		Cores:           2,
		Enquadrar:       true,
		EnquadrarEscala: 1.5,
		EnquadrarAncora: "base",
	})
	if err != nil {
		t.Fatal(err)
	}
	if rel.Sheet == nil || rel.Enquadramento == nil {
		t.Fatalf("esperava Sheet e Enquadramento no relatório: %+v", rel)
	}
	if rel.Sheet.TotalQuadros != 3 || rel.Sheet.CoresAntes != 6 || rel.Sheet.CoresDepois != 2 || rel.Sheet.Espaco != "oklab" {
		t.Fatalf("relatório Sheet inesperado: %+v", rel.Sheet)
	}
	// Cada quadro 16x16 -> 24x24, logo 3 quadros -> 72x24.
	if rel.Nativo != [2]int{72, 24} || rel.Sheet.Quadro != [2]int{24, 24} {
		t.Fatalf("dimensões pós-enquadrar sheet inesperadas: nativo=%v quadro=%v", rel.Nativo, rel.Sheet.Quadro)
	}
	if rel.Enquadramento.OffsetX != 4 || rel.Enquadramento.OffsetY != 8 {
		t.Fatalf("offset base inesperado: %+v", rel.Enquadramento)
	}
}
