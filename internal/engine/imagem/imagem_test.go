package imagem

import (
	"bytes"
	"encoding/json"
	"fmt"
	"image"
	"image/color"
	"image/jpeg"
	"os"
	"path/filepath"
	"testing"

	"github.com/leonardo-moraes360/pixel-artist-skill/internal/npy"
)

const goldens = "../../testdata/goldens"

func TestPCG64Semente0(t *testing.T) {
	g := NovoPCG64Semente0()
	for i, esperado := range []uint64{0xa30febcfd9c2825f, 0x4510bdf882d9d721, 0x0a7d3da94ecde8b8} {
		if v := g.Prox64(); v != esperado {
			t.Fatalf("saída %d: %#x, esperado %#x", i, v, esperado)
		}
	}
}

func TestEscolhaIgualNumpy(t *testing.T) {
	b, err := os.ReadFile(filepath.Join(goldens, "rng_choice.json"))
	if err != nil {
		t.Skip("sem goldens")
	}
	var tab []struct {
		N, K int
		Idx  []int
	}
	if err := json.Unmarshal(b, &tab); err != nil {
		t.Fatal(err)
	}
	for _, c := range tab {
		got := NovoPCG64Semente0().Escolha(c.N, c.K)
		if fmt.Sprint(got) != fmt.Sprint(c.Idx) {
			t.Fatalf("choice(%d, %d) = %v, numpy %v", c.N, c.K, got, c.Idx)
		}
	}
}

type caso struct {
	ID     string
	Origem string
	Escala int
}

func casos(t *testing.T) []caso {
	b, err := os.ReadFile(filepath.Join(goldens, "revisor", "indice.json"))
	if err != nil {
		t.Skip("sem goldens")
	}
	var cs []caso
	if err := json.Unmarshal(b, &cs); err != nil {
		t.Fatal(err)
	}
	return cs
}

// preparar repete revisor.preparar (alfa parcial mantido; recorte; escala nativa).
func preparar(a *RGBA) (*RGBA, int) {
	a = a.Copia()
	for p := 0; p < a.H*a.W; p++ {
		if a.Pix[p*4+3] == 0 {
			a.Pix[p*4], a.Pix[p*4+1], a.Pix[p*4+2] = 0, 0, 0
		}
	}
	y0, x0, y1, x1, _ := a.CaixaAlfa()
	a = a.Recorte(y0, x0, y1, x1)
	k := NativeScale(a)
	return a.Passo(k), k
}

func paraRGBA(arr *npy.Array) *RGBA {
	a := Nova(arr.Forma[0], arr.Forma[1])
	for i, v := range arr.Int {
		a.Pix[i] = uint8(v)
	}
	return a
}

func TestPreparoHueMateriais(t *testing.T) {
	for _, c := range casos(t) {
		img, err := Ler(filepath.Join(goldens, "revisor", c.ID+".png"))
		if err != nil {
			t.Fatal(err)
		}
		g, err := npy.LerNpz(filepath.Join(goldens, "revisor", c.ID+".npz"))
		if err != nil {
			t.Fatal(err)
		}
		prep, k := preparar(img)
		if k != c.Escala {
			t.Errorf("%s: escala %d, esperado %d", c.ID, k, c.Escala)
		}
		esp := paraRGBA(g["preparada"])
		if fmt.Sprint(prep.Pix) != fmt.Sprint(esp.Pix) {
			t.Errorf("%s: imagem preparada difere", c.ID)
			continue
		}
		hue := HueRotate(prep, 0.06)
		eh := paraRGBA(g["hue_006"])
		dif := 0
		for i := range hue.Pix {
			if hue.Pix[i] != eh.Pix[i] {
				dif++
			}
		}
		if dif > 0 {
			t.Errorf("%s: hue_rotate difere em %d canais", c.ID, dif)
		}
		mat := Materiais(prep)
		em := g["materiais"]
		dm := 0
		for i, v := range mat {
			if int64(v) != em.Int[i] {
				dm++
			}
		}
		if dm > 0 {
			t.Errorf("%s: materiais diferem em %d de %d pixels", c.ID, dm, len(mat))
		}
	}
}

func TestToArray(t *testing.T) {
	for _, c := range casos(t)[:5] {
		g, _ := npy.LerNpz(filepath.Join(goldens, "revisor", c.ID+".npz"))
		if g["janelas_x"].Forma[0] != 1 {
			continue
		}
		prep := paraRGBA(g["preparada"])
		x := ToArray(PlaceNative(prep, 64))
		for i, v := range x {
			if d := float64(v) - g["janelas_x"].F[i]; d > 1e-7 || d < -1e-7 {
				t.Fatalf("%s: to_array difere no índice %d (%v x %v)", c.ID, i, v, g["janelas_x"].F[i])
			}
		}
	}
}

func TestDecodificarJPEG(t *testing.T) {
	src := image.NewNRGBA(image.Rect(0, 0, 8, 6))
	for y := 0; y < 6; y++ {
		for x := 0; x < 8; x++ {
			src.SetNRGBA(x, y, color.NRGBA{R: 200, G: 80, B: 40, A: 255})
		}
	}
	var buf bytes.Buffer
	if err := jpeg.Encode(&buf, src, &jpeg.Options{Quality: 95}); err != nil {
		t.Fatal(err)
	}
	got, err := Decodificar(&buf)
	if err != nil {
		t.Fatalf("Decodificar JPEG: %v", err)
	}
	if got.W != 8 || got.H != 6 {
		t.Fatalf("dimensões %dx%d, esperado 8x6", got.W, got.H)
	}
	if got.Alfa(0, 0) != 255 {
		t.Fatalf("alfa=%d, esperado 255", got.Alfa(0, 0))
	}
}
