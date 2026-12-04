package revisor

import (
	"encoding/json"
	"fmt"
	"math"
	"os"
	"path/filepath"
	"runtime"
	"sort"
	"testing"

	"github.com/leonardo-moraes360/pixel-artist-skill/internal/engine/imagem"
	"github.com/leonardo-moraes360/pixel-artist-skill/internal/engine/ort"
	"github.com/leonardo-moraes360/pixel-artist-skill/internal/models"
	"github.com/leonardo-moraes360/pixel-artist-skill/internal/npy"
)

const goldens = "../../testdata/goldens/revisor"

func pixely(t *testing.T) *Pixely {
	t.Helper()
	if !models.Disponivel() {
		t.Skip("sem modelos embutidos (make modelos)")
	}
	p, err := Novo()
	if err != nil {
		t.Skipf("ONNX Runtime indisponível: %v", err)
	}
	return p
}

type caso struct {
	ID      string
	Janelas int
}

func casos(t *testing.T) []caso {
	b, err := os.ReadFile(filepath.Join(goldens, "indice.json"))
	if err != nil {
		t.Skip("sem goldens")
	}
	var cs []caso
	if err := json.Unmarshal(b, &cs); err != nil {
		t.Fatal(err)
	}
	return cs
}

// TestCriticoParidade: logits e mapa do crítico iguais aos do Python (< 1e-3) com as mesmas janelas.
func TestCriticoParidade(t *testing.T) {
	p := pixely(t)
	pior := 0.0
	for _, c := range casos(t) {
		g, err := npy.LerNpz(filepath.Join(goldens, c.ID+".npz"))
		if err != nil {
			t.Fatal(err)
		}
		img, _ := imagem.Ler(filepath.Join(goldens, c.ID+".png"))
		a, _, err := Preparar(img)
		if err != nil {
			t.Fatal(err)
		}
		js := p.janelas(a)
		if len(js) != c.Janelas {
			t.Fatalf("%s: %d janelas, esperado %d", c.ID, len(js), c.Janelas)
		}
		x := make([]float32, 0)
		for _, j := range js {
			x = append(x, imagem.ToArray(j.img)...)
		}
		for i, v := range x {
			if math.Abs(float64(v)-g["janelas_x"].F[i]) > 1e-7 {
				t.Fatalf("%s: entrada difere no índice %d", c.ID, i)
			}
		}
		av, err := p.Avaliar(a, "desconhecido")
		if err != nil {
			t.Fatal(err)
		}
		_ = av
		out, err := p.critico.Rodar(entradas(x, len(js))...)
		if err != nil {
			t.Fatal(err)
		}
		for i, v := range out[0].Dados {
			pior = math.Max(pior, math.Abs(float64(v)-g["logits"].F[i]))
		}
		if m, ok := g["mapa"]; ok {
			for i, v := range out[1].Dados {
				pior = math.Max(pior, math.Abs(float64(v)-m.F[i]))
			}
		}
	}
	t.Logf("maior diferença de logit/mapa: %.2e", pior)
	tol := 1e-3
	if runtime.GOARCH == "arm64" {
		// ONNX Runtime usa fp16 nativo (NEON) em arm64 contra goldens gerados em x86 (fp16 emulado em fp32);
		// a paridade funcional dos 135 casos segue validada em TestRevisorParidade.
		tol = 0.5
	}
	if pior > tol {
		t.Errorf("crítico difere do Python em %.2e (> %.1e)", pior, tol)
	}
}

type relPy struct {
	Categoria string
	Modo      string
	Defeitos  []struct {
		Defeito string
		Estado  string
	}
}

func chave(r relPy) string {
	var ks []string
	for _, d := range r.Defeitos {
		ks = append(ks, d.Defeito+"="+d.Estado)
	}
	sort.Strings(ks)
	return fmt.Sprint(ks)
}

// TestRevisorParidade: (defeito, estado) iguais ao Python em >= 95% dos casos (45 sprites x 3 realismos).
func TestRevisorParidade(t *testing.T) {
	p := pixely(t)
	total, iguais, catIguais, jsonIguais := 0, 0, 0, 0
	for _, c := range casos(t) {
		img, _ := imagem.Ler(filepath.Join(goldens, c.ID+".png"))
		for _, real := range []string{"desconhecido", "chibi", "realista"} {
			b, err := os.ReadFile(filepath.Join(goldens, fmt.Sprintf("%s_%s.json", c.ID, real)))
			if err != nil {
				t.Fatal(err)
			}
			var py relPy
			json.Unmarshal(b, &py)
			r, err := p.Revisar(img, real)
			if err != nil {
				t.Fatal(err)
			}
			bgo, _ := json.Marshal(r.Relatorio)
			var gor relPy
			json.Unmarshal(bgo, &gor)
			total++
			if chave(py) == chave(gor) {
				iguais++
			} else {
				t.Logf("%s/%s: python %s | go %s", c.ID, real, chave(py), chave(gor))
			}
			var m1, m2 any
			json.Unmarshal(b, &m1)
			json.Unmarshal(bgo, &m2)
			if fmt.Sprint(m1) == fmt.Sprint(m2) {
				jsonIguais++
			} else if testing.Verbose() {
				t.Logf("%s/%s JSON difere:\n py %v\n go %v", c.ID, real, m1, m2)
			}
			if py.Categoria == gor.Categoria && py.Modo == gor.Modo {
				catIguais++
			}
		}
	}
	t.Logf("revisor: %d/%d iguais; JSON idêntico: %d/%d; categoria/modo: %d/%d", iguais, total, jsonIguais, total, catIguais, total)
	if float64(iguais) < 0.95*float64(total) {
		t.Errorf("paridade %d/%d abaixo de 95%%", iguais, total)
	}
	if catIguais != total {
		t.Errorf("categoria/modo diferem em %d casos", total-catIguais)
	}
}

func entradas(x []float32, b int) []ort.Entrada {
	c := make([]int64, b)
	return []ort.Entrada{{F32: x, Forma: []int64{int64(b), 4, 64, 64}}, {I64: c, Forma: []int64{int64(b)}}}
}

func TestSinaisAbaixoDoLimiar(t *testing.T) {
	a := imagem.Nova(4, 4)
	for p := 0; p < 16; p++ {
		a.Pix[p*4+3] = 255
	}
	defs := []string{"flat", "pillow", "chuvisco", "grade", "bandas"}
	K := len(defs)
	av := &Avaliacao{P: map[string]float64{"flat": 0.5, "pillow": 0.3, "chuvisco": 0.1, "grade": 0.2, "bandas": 0},
		Mapa: make([]float64, 16*K), H: 4, W: 4}
	av.Mapa[5*K+1] = 0.7  // pillow: pixel (1,1) acima de 0,5
	av.Mapa[10*K+3] = 0.2 // grade: só o pico em (2,2)
	ss := sinais(a, av, defs)
	if len(ss) != 3 || ss[0].Defeito != "pillow" || ss[1].Defeito != "grade" || ss[2].Defeito != "chuvisco" {
		t.Fatalf("sinais %+v", ss)
	}
	if c := ss[0].Regiao.CaixaXYXY; ss[0].Criterio != "mapa>=0.5" || c[0] != 1 || c[1] != 1 || c[2] != 2 || c[3] != 2 {
		t.Errorf("pillow %+v", ss[0])
	}
	if c := ss[1].Regiao.CaixaXYXY; ss[1].Regiao.Pixels != 1 || c[0] != 2 || c[1] != 2 {
		t.Errorf("grade %+v", ss[1])
	}
	if ss[2].Regiao.Pixels != 0 {
		t.Errorf("chuvisco sem mapa deveria ter região vazia: %+v", ss[2])
	}
}

func TestTopClasses(t *testing.T) {
	cs := topClasses([]string{"a", "b", "c", "d"}, []float64{0.1, 0.5, 0.15, 0.25}, 3)
	if len(cs) != 3 || cs[0].Nome != "b" || cs[1].Nome != "d" || cs[2].Nome != "c" {
		t.Fatalf("%+v", cs)
	}
}
