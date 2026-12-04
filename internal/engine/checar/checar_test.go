package checar

import (
	"os"
	"path/filepath"
	"testing"

	"github.com/leonardo-moraes360/pixel-artist-skill/internal/engine/imagem"
)

func gravarSprite(t *testing.T, dir, nome string, img *imagem.RGBA) string {
	t.Helper()
	p := filepath.Join(dir, nome)
	if err := img.Gravar(p); err != nil {
		t.Fatal(err)
	}
	return p
}

func TestChecarSpriteMecanicoEPaleta(t *testing.T) {
	dir := t.TempDir()
	img := imagem.Nova(16, 16)
	// Bloco sólido 10x10 (cobertura 100/256 ≈ 0.39) com 3 cores + 1 buraco + 1 alfa parcial + 1 cor fora da paleta.
	for y := 3; y < 13; y++ {
		for x := 3; x < 13; x++ {
			p := img.I(y, x)
			if y < 6 {
				img.Pix[p], img.Pix[p+1], img.Pix[p+2], img.Pix[p+3] = 200, 180, 140, 255
			} else if y < 10 {
				img.Pix[p], img.Pix[p+1], img.Pix[p+2], img.Pix[p+3] = 120, 90, 70, 255
			} else {
				img.Pix[p], img.Pix[p+1], img.Pix[p+2], img.Pix[p+3] = 60, 40, 35, 255
			}
		}
	}
	// Buraco no meio
	b := img.I(7, 7)
	img.Pix[b+3] = 0
	// Alfa parcial
	ap := img.I(3, 3)
	img.Pix[ap+3] = 128
	// Pixel fora da paleta e isolado
	fp := img.I(8, 8)
	img.Pix[fp], img.Pix[fp+1], img.Pix[fp+2], img.Pix[fp+3] = 0, 255, 0, 255

	pngPath := gravarSprite(t, dir, "sprite.png", img)
	painelPath := filepath.Join(dir, "painel.png")
	rel, err := Checar(Pedido{
		PNG:    pngPath,
		Tipo:   "sprite",
		Paleta: "#c8b48c,#785a46,#3c2823",
		Painel: painelPath,
		Zoom:   2,
	})
	if err != nil {
		t.Fatal(err)
	}
	if rel.AlfaParcial != 1 {
		t.Errorf("AlfaParcial=%d, esperado 1", rel.AlfaParcial)
	}
	if rel.Buracos != 1 {
		t.Errorf("Buracos=%d, esperado 1", rel.Buracos)
	}
	if rel.Isolados != 1 {
		t.Errorf("Isolados=%d, esperado 1", rel.Isolados)
	}
	if rel.Paleta == nil || rel.Paleta.ForaCores != 1 || rel.Paleta.ForaPixels != 1 || rel.Paleta.Conforme {
		t.Errorf("Paleta inesperada: %+v", rel.Paleta)
	}
	if rel.Passa["alfa_binario"] || rel.Passa["sem_buracos"] || rel.Passa["paleta"] {
		t.Errorf("Passa deveria falhar em alfa/buracos/paleta: %+v", rel.Passa)
	}
	if _, err := os.Stat(painelPath); err != nil {
		t.Errorf("painel não gravado: %v", err)
	}
}

func TestChecarCenaPlanos(t *testing.T) {
	dir := t.TempDir()
	img := imagem.Nova(40, 60)
	// Céu uniforme (topo), fundo suave (meio), primeiro plano contrastado e detalhado (base).
	for y := 0; y < 40; y++ {
		for x := 0; x < 60; x++ {
			p := img.I(y, x)
			img.Pix[p+3] = 255
			switch {
			case y < 10:
				img.Pix[p], img.Pix[p+1], img.Pix[p+2] = 160, 190, 230
			case y < 25:
				// Fundo com pouco contraste e pouco detalhe
				if (x/6)%2 == 0 {
					img.Pix[p], img.Pix[p+1], img.Pix[p+2] = 110, 125, 135
				} else {
					img.Pix[p], img.Pix[p+1], img.Pix[p+2] = 125, 138, 148
				}
			default:
				// Frente muito contrastada e detalhada
				if (x+y)%2 == 0 {
					img.Pix[p], img.Pix[p+1], img.Pix[p+2] = 40, 90, 30
				} else {
					img.Pix[p], img.Pix[p+1], img.Pix[p+2] = 210, 190, 60
				}
			}
		}
	}
	pngPath := gravarSprite(t, dir, "cena.png", img)
	rel, err := Checar(Pedido{
		PNG:      pngPath,
		Tipo:     "cena",
		Realismo: "realista",
		Foco:     "20,25,40,39",
		Perfil:   true,
		Faixas:   8,
	})
	if err != nil {
		t.Fatal(err)
	}
	if rel.Cena == nil || rel.Cena.Foco == nil || rel.Cena.Perfil == nil {
		t.Fatalf("Cena incompleta: %+v", rel.Cena)
	}
	if !rel.Cena.Passa["foco_mais_contrastado_que_fundo"] {
		t.Errorf("esperava foco mais contrastado que fundo: foco=%+v fundo=%+v", rel.Cena.Foco, rel.Cena.Fundo)
	}
	if len(rel.Cena.Perfil.DetalhePorFaixa) != 8 {
		t.Errorf("esperava 8 faixas no perfil, veio %d", len(rel.Cena.Perfil.DetalhePorFaixa))
	}
}

func TestChecarSpritesheet(t *testing.T) {
	dir := t.TempDir()
	// 2 quadros de 16x16 lado a lado = 32x16
	sheet := imagem.Nova(16, 32)
	// Quadro 0: pés em y=14 (y1=15)
	for y := 4; y < 15; y++ {
		for x := 5; x < 11; x++ {
			p := sheet.I(y, x)
			sheet.Pix[p], sheet.Pix[p+1], sheet.Pix[p+2], sheet.Pix[p+3] = 180, 120, 90, 255
		}
	}
	// Quadro 1: pés em y=13 (y1=14) -> desvio 1 px
	for y := 3; y < 14; y++ {
		for x := 16 + 5; x < 16+11; x++ {
			p := sheet.I(y, x)
			sheet.Pix[p], sheet.Pix[p+1], sheet.Pix[p+2], sheet.Pix[p+3] = 180, 120, 90, 255
		}
	}
	pngPath := gravarSprite(t, dir, "walk.png", sheet)
	rel, err := Checar(Pedido{PNG: pngPath, Sheet: "16x16", Paleta: "#b4785a"})
	if err != nil {
		t.Fatal(err)
	}
	if rel.Sheet == nil || rel.Sheet.TotalQuadros != 2 {
		t.Fatalf("Sheet inesperada: %+v", rel.Sheet)
	}
	if rel.Sheet.DesvioBaseYMax != 1 {
		t.Errorf("DesvioBaseYMax=%d, esperado 1", rel.Sheet.DesvioBaseYMax)
	}
	if !rel.Passa["sheet_pivo_estavel"] || !rel.Passa["sheet_sem_vazamento"] {
		t.Errorf("Passa sheet inesperado: %+v", rel.Passa)
	}
}
