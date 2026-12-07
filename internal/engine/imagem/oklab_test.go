package imagem

import "testing"

func TestOKLabRoundtrip(t *testing.T) {
	casos := []Cor{
		{0, 0, 0},
		{255, 255, 255},
		{255, 0, 0},
		{0, 255, 0},
		{0, 0, 255},
		{200, 120, 80},
		{45, 90, 150},
		{128, 128, 128},
	}
	for _, c := range casos {
		got := OKLabParaCor(OKLab(c))
		for ch := 0; ch < 3; ch++ {
			d := int(got[ch]) - int(c[ch])
			if d < 0 {
				d = -d
			}
			if d > 1 {
				t.Errorf("roundtrip OKLab(%v) = %v (diff canal %d = %d)", c, got, ch, d)
			}
		}
	}
}

func TestQuantizarOKLabDeterministicoEUnificaFlicker(t *testing.T) {
	// Três clusters com pequenas variações de flicker ao redor de vermelho, azul e pele.
	cores := []Cor{
		{200, 50, 50}, {203, 52, 49}, {198, 48, 52},
		{40, 100, 210}, {42, 98, 212},
		{230, 190, 150}, {228, 188, 152},
	}
	pesos := []int{100, 10, 8, 90, 12, 80, 9}

	pal1 := QuantizarOKLab(cores, pesos, 3, 0)
	pal2 := QuantizarOKLab(cores, pesos, 3, 0)
	if len(pal1) != 3 {
		t.Fatalf("esperava 3 cores, veio %d: %v", len(pal1), pal1)
	}
	for i := range pal1 {
		if pal1[i] != pal2[i] {
			t.Fatalf("QuantizarOKLab não determinístico: %v vs %v", pal1, pal2)
		}
	}

	// Modo sem limite explícito (agrupamento por limiar OKLab) deve fundir as variações de flicker em 3 cores.
	agrup := QuantizarOKLab(cores, pesos, 0, 0.04)
	if len(agrup) != 3 {
		t.Fatalf("agrupamento OKLab deveria fundir variações em 3 cores, veio %d: %v", len(agrup), agrup)
	}
}
