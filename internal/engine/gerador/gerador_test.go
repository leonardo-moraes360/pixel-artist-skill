package gerador

import (
	"encoding/json"
	"os"
	"path/filepath"
	"testing"

	"github.com/leonardo-moraes360/pixel-artist-skill/internal/engine/imagem"
	"github.com/leonardo-moraes360/pixel-artist-skill/internal/models"
	"github.com/leonardo-moraes360/pixel-artist-skill/internal/npy"
)

const goldens = "../../testdata/goldens/gerador"

// TestGeradorParidade: com o mesmo ruído inicial, >= 99% dos pixels iguais à saída do Python.
func TestGeradorParidade(t *testing.T) {
	if !models.Disponivel() {
		t.Skip("sem modelos embutidos (make modelos)")
	}
	b, err := os.ReadFile(filepath.Join(goldens, "indice.json"))
	if err != nil {
		t.Skip("sem goldens")
	}
	var cs []struct {
		ID, De, Para, Tarefa string
		Passos               int
	}
	json.Unmarshal(b, &cs)
	g, err := Novo()
	if err != nil {
		t.Skipf("ONNX Runtime indisponível: %v", err)
	}
	for _, c := range cs {
		src, _ := imagem.Ler(filepath.Join(goldens, c.ID+"_src.png"))
		esp, _ := imagem.Ler(filepath.Join(goldens, c.ID+"_esperado.png"))
		rz, err := npy.LerArquivo(filepath.Join(goldens, c.ID+"_ruido.npy"))
		if err != nil {
			t.Fatal(err)
		}
		ruido := make([]float32, len(rz.F))
		for i, v := range rz.F {
			ruido[i] = float32(v)
		}
		out, err := g.Gerar(src, c.De, c.Para, c.Tarefa, c.Passos, ruido)
		if err != nil {
			t.Fatal(err)
		}
		if out.H != esp.H || out.W != esp.W {
			t.Errorf("%s: tamanho %dx%d, esperado %dx%d", c.ID, out.W, out.H, esp.W, esp.H)
			continue
		}
		iguais := 0
		for p := 0; p < out.H*out.W; p++ {
			if string(out.Pix[p*4:p*4+4]) == string(esp.Pix[p*4:p*4+4]) {
				iguais++
			}
		}
		f := float64(iguais) / float64(out.H*out.W)
		t.Logf("%s: %.4f dos pixels iguais", c.ID, f)
		if f < 0.99 {
			t.Errorf("%s: só %.4f dos pixels iguais", c.ID, f)
		}
	}
}

func TestPrepararPes(t *testing.T) {
	a := imagem.Nova(10, 6)
	for p := 0; p < 60; p++ {
		a.Pix[p*4], a.Pix[p*4+3] = uint8(p), 255 // cores distintas: sem escala a desfazer
	}
	c, err := Preparar(a)
	if err != nil {
		t.Fatal(err)
	}
	y0, x0, y1, x1, _ := c.CaixaAlfa()
	if y1 != 62 || y0 != 52 || x0 != 29 || x1 != 35 {
		t.Fatalf("caixa (%d,%d,%d,%d)", y0, x0, y1, x1)
	}
}
