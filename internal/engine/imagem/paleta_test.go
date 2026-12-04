package imagem

import (
	"os"
	"path/filepath"
	"testing"
)

func TestLerPaletaFormatos(t *testing.T) {
	dir := t.TempDir()

	// 1. GPL
	gpl := filepath.Join(dir, "pal.gpl")
	os.WriteFile(gpl, []byte("GIMP Palette\nName: Teste\n#\n 23  16  15  Contorno\n232 213 181  Pele\n23 16 15 Dup\n"), 0o600)
	cs, err := LerPaleta(gpl)
	if err != nil {
		t.Fatalf("GPL: %v", err)
	}
	if len(cs) != 2 || cs[0] != (Cor{23, 16, 15}) || cs[1] != (Cor{232, 213, 181}) {
		t.Fatalf("GPL inesperado: %v", cs)
	}

	// 2. HEX / TXT
	hexFile := filepath.Join(dir, "pal.hex")
	os.WriteFile(hexFile, []byte("# comentario\n#17100f\ne8d5b5 // pele\n"), 0o600)
	cs, err = LerPaleta(hexFile)
	if err != nil || len(cs) != 2 {
		t.Fatalf("HEX: %v (%v)", cs, err)
	}

	// 3. JSON (rampas aninhadas + RGB)
	jsFile := filepath.Join(dir, "pal.json")
	os.WriteFile(jsFile, []byte(`{"pele":["#e8d5b5",[23,16,15]]}`), 0o600)
	cs, err = LerPaleta(jsFile)
	if err != nil || len(cs) != 2 {
		t.Fatalf("JSON: %v (%v)", cs, err)
	}

	// 4. Inline
	cs, err = LerPaleta("#17100f,#e8d5b5")
	if err != nil || len(cs) != 2 {
		t.Fatalf("inline: %v (%v)", cs, err)
	}

	// 5. Quantização CIELAB
	pl := NovaPaletaLab(cs)
	if got := pl.MaisProxima(Cor{25, 18, 16}); got != (Cor{23, 16, 15}) {
		t.Fatalf("MaisProxima = %v, esperado {23 16 15}", got)
	}
}
