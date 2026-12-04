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
