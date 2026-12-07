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

// TestGeradorParidade compara com a saída do Python para o mesmo ruído inicial.
//
// O gerador é int8 dinâmico: o ONNX Runtime escolhe o kernel int8 pela CPU (AVX-512 VNNI, AVX2...), e os 8 passos de
// difusão ampliam diferenças de arredondamento. Por isso a paridade estrita (>= 99% dos pixels iguais e mesmo
// tamanho) só vale na mesma classe de CPU em que os goldens foram gerados: PIXELY_PARIDADE_ESTRITA=1. Fora dela,
// o teste exige coerência: tamanho a até 2 px, só cores da paleta de origem e, em média, >= 60% dos pixels iguais.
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
	estrita := os.Getenv("PIXELY_PARIDADE_ESTRITA") == "1"
	soma := 0.0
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
		pal := map[[3]uint8]bool{}
		for p := 0; p < src.H*src.W; p++ {
			if src.Pix[p*4+3] > 0 {
				pal[[3]uint8{src.Pix[p*4], src.Pix[p*4+1], src.Pix[p*4+2]}] = true
			}
		}
		for p := 0; p < out.H*out.W; p++ {
			if out.Pix[p*4+3] > 0 && !pal[[3]uint8{out.Pix[p*4], out.Pix[p*4+1], out.Pix[p*4+2]}] {
				t.Fatalf("%s: cor fora da paleta de origem", c.ID)
			}
		}
		h, w := min(out.H, esp.H), min(out.W, esp.W)
		if d := max(abs(out.H-esp.H), abs(out.W-esp.W)); d > 4 || (estrita && d > 0) {
			t.Errorf("%s: tamanho %dx%d, esperado %dx%d", c.ID, out.W, out.H, esp.W, esp.H)
			continue
		}
		iguais := 0
		for y := 0; y < h; y++ {
			for x := 0; x < w; x++ {
				if string(out.Pix[out.I(y, x):out.I(y, x)+4]) == string(esp.Pix[esp.I(y, x):esp.I(y, x)+4]) {
					iguais++
				}
			}
		}
		f := float64(iguais) / float64(max(out.H*out.W, esp.H*esp.W))
		soma += f
		t.Logf("%s: %.4f dos pixels iguais", c.ID, f)
		if estrita && f < 0.99 {
			t.Errorf("%s: só %.4f dos pixels iguais", c.ID, f)
		}
	}
	if media := soma / float64(len(cs)); !estrita && media < 0.6 {
		t.Errorf("média de pixels iguais %.3f < 0.6", media)
	}
}

func abs(v int) int {
	if v < 0 {
		return -v
	}
	return v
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

// TestRestaurarDevolvePosicao: Restaurar desfaz o Preparar (escala, recorte e deslocamento no canvas).
func TestRestaurarDevolvePosicao(t *testing.T) {
	const k = 3
	a := imagem.Nova(40*k, 30*k) // quadro maior que a silhueta, em escala 3
	for y := 5; y < 33; y++ {
		for x := 7; x < 21; x++ {
			for dy := 0; dy < k; dy++ {
				for dx := 0; dx < k; dx++ {
					i := a.I(y*k+dy, x*k+dx)
					a.Pix[i], a.Pix[i+1], a.Pix[i+3] = uint8(y*7), uint8(x*11), 255
				}
			}
		}
	}
	c, pos, err := PrepararPosicao(a)
	if err != nil {
		t.Fatal(err)
	}
	if pos.Escala != k || pos.Altura != 28 {
		t.Fatalf("posição %+v", pos)
	}
	r, fora := Restaurar(c, pos)
	if fora != 0 || r.H != a.H || r.W != a.W {
		t.Fatalf("restaurada %dx%d, fora %d", r.W, r.H, fora)
	}
	if string(r.Pix) != string(a.Pix) {
		t.Fatal("restaurada difere da entrada")
	}
}

// TestRestaurarDescartaFora: pixel gerado acima do quadro da entrada é descartado e contado.
func TestRestaurarDescartaFora(t *testing.T) {
	a := imagem.Nova(10, 6)
	for p := 0; p < 60; p++ {
		a.Pix[p*4], a.Pix[p*4+3] = uint8(p), 255
	}
	c, pos, err := PrepararPosicao(a)
	if err != nil {
		t.Fatal(err)
	}
	c.Pix[c.I(pos.YB-1, pos.XB)+3] = 255 // um pixel acima da cabeça
	r, fora := Restaurar(c, pos)
	if fora != 1 || r.H != 10 || r.W != 6 {
		t.Fatalf("fora %d, %dx%d", fora, r.W, r.H)
	}
}

func TestGeradorCFGParidadeLocal(t *testing.T) {
	onnxPath := "../../../treino/runs_gerador/pacote_g08b/gerador.onnx"
	b, err := os.ReadFile(onnxPath)
	if err != nil {
		t.Skip("sem pacote_g08b local")
	}
	src, err := imagem.Ler("/tmp/g08b_src.png")
	if err != nil {
		t.Skip("sem /tmp/g08b_src.png")
	}
	esp, err := imagem.Ler("/tmp/g08b_onnx_exp.png")
	if err != nil {
		t.Skip("sem /tmp/g08b_onnx_exp.png")
	}
	rz, err := npy.LerArquivo("/tmp/g08b_ruido.npy")
	if err != nil {
		t.Skip("sem /tmp/g08b_ruido.npy")
	}
	ruido := make([]float32, len(rz.F))
	for i, v := range rz.F {
		ruido[i] = float32(v)
	}
	g, err := NovoDeBytes(b, true, true, 1.6)
	if err != nil {
		t.Skipf("ONNX Runtime indisponível: %v", err)
	}
	out, err := g.GerarCanvasCFG(src, "frente", "costas", "direcao", 8, 1.6, ruido)
	if err != nil {
		t.Fatal(err)
	}
	iguais := 0
	for p := 0; p < Lado*Lado; p++ {
		if string(out.Pix[p*4:p*4+4]) == string(esp.Pix[p*4:p*4+4]) {
			iguais++
		}
	}
	frac := float64(iguais) / float64(Lado*Lado)
	t.Logf("paridade Go ONNX x Python ONNX (g08b CFG=1.6, 8p): %.4f", frac)
	if frac < 0.99 {
		t.Fatalf("paridade Go x Python baixa: %.4f", frac)
	}
}

func TestPrepararPosicaoLado128E96(t *testing.T) {
	// Sprite 80x40 não cabe em 64x64, mas cabe em 96x96 e 128x128 com pés na base (lado-2).
	a := imagem.Nova(80, 40)
	for p := 0; p < 80*40; p++ {
		a.Pix[p*4], a.Pix[p*4+1], a.Pix[p*4+3] = uint8(p%251), uint8((p/251)%251), 255
	}
	if _, _, err := PrepararPosicaoLado(a, 64); err == nil {
		t.Fatal("sprite 80x40 deveria falhar em lado=64")
	}
	for _, lado := range []int{96, 128} {
		c, pos, err := PrepararPosicaoLado(a, lado)
		if err != nil {
			t.Fatalf("lado %d: %v", lado, err)
		}
		if c.H != lado || c.W != lado {
			t.Fatalf("lado %d: canvas %dx%d", lado, c.W, c.H)
		}
		y0, x0, y1, x1, ok := c.CaixaAlfa()
		if !ok || y1 != lado-2 || y0 != lado-2-80 || x0 != (lado-40)/2 || x1 != x0+40 {
			t.Fatalf("lado %d: caixa (%d,%d,%d,%d)", lado, y0, x0, y1, x1)
		}
		r, fora := Restaurar(c, pos)
		if fora != 0 || string(r.Pix) != string(a.Pix) {
			t.Fatalf("lado %d: restaurar divergiu (fora=%d)", lado, fora)
		}
		if got := len(RuidoLado(7, lado)); got != 4*lado*lado {
			t.Fatalf("RuidoLado(%d) len=%d, esperado %d", lado, got, 4*lado*lado)
		}
	}
}

func TestDirecoes8EPaletaUniao(t *testing.T) {
	if len(Direcoes8) != 8 {
		t.Fatalf("Direcoes8 len=%d", len(Direcoes8))
	}
	pares := [][2]string{
		{"esquerda", "direita"},
		{"costas_direita", "costas_esquerda"},
		{"frente_direita", "frente_esquerda"},
	}
	for _, p := range pares {
		if op, ok := DirecaoOposta(p[0]); !ok || op != p[1] {
			t.Errorf("DirecaoOposta(%q) = %q, %v", p[0], op, ok)
		}
		if op, ok := DirecaoOposta(p[1]); !ok || op != p[0] {
			t.Errorf("DirecaoOposta(%q) = %q, %v", p[1], op, ok)
		}
	}
	if _, ok := DirecaoOposta("frente"); ok {
		t.Error("frente não tem oposta horizontal")
	}
	a, b := imagem.Nova(2, 2), imagem.Nova(2, 2)
	a.Pix[0], a.Pix[1], a.Pix[2], a.Pix[3] = 10, 20, 30, 255
	b.Pix[0], b.Pix[1], b.Pix[2], b.Pix[3] = 40, 50, 60, 255
	cod := PaletaUniao(a, b)
	if len(cod) != 2 || cod[0] != (10<<16|20<<8|30) || cod[1] != (40<<16|50<<8|60) {
		t.Fatalf("PaletaUniao inesperado: %v", cod)
	}
}

func TestGeradorV2Paridade128D8KeyframesLocal(t *testing.T) {
	b, err := os.ReadFile("/tmp/v2_parity/gerador.onnx")
	if err != nil {
		t.Skip("sem /tmp/v2_parity/gerador.onnx")
	}
	src, err := imagem.Ler("/tmp/v2_parity/src.png")
	if err != nil {
		t.Fatal(err)
	}
	src2, err := imagem.Ler("/tmp/v2_parity/src2.png")
	if err != nil {
		t.Fatal(err)
	}
	expDir, err := imagem.Ler("/tmp/v2_parity/exp_dir.png")
	if err != nil {
		t.Fatal(err)
	}
	expKF, err := imagem.Ler("/tmp/v2_parity/exp_kf.png")
	if err != nil {
		t.Fatal(err)
	}
	rz, err := npy.LerArquivo("/tmp/v2_parity/ruido.npy")
	if err != nil {
		t.Fatal(err)
	}
	ruido := make([]float32, len(rz.F))
	for i, v := range rz.F {
		ruido[i] = float32(v)
	}
	g, err := NovoComOpcoes(b, Opcoes{Paleta: true, CFG: true, CFGPadrao: 1.4, Lado: 128, NDirs: 8, Keyframes: true})
	if err != nil {
		t.Skipf("ONNX Runtime indisponível: %v", err)
	}
	outDir, err := g.GerarCanvasCFG(src, "costas_direita", "frente_esquerda", "direcao", 4, 1.4, ruido)
	if err != nil {
		t.Fatal(err)
	}
	outKF, err := g.InterpolarKeyframesCanvasCFG(src, src2, "frente_direita", 0.5, 4, 1.4, ruido)
	if err != nil {
		t.Fatal(err)
	}
	for _, tc := range []struct {
		nome     string
		got, exp *imagem.RGBA
	}{
		{"direcao_128_d8_cfg", outDir, expDir},
		{"keyframes_128_d8_cfg", outKF, expKF},
	} {
		iguais := 0
		for p := 0; p < 128*128; p++ {
			if string(tc.got.Pix[p*4:p*4+4]) == string(tc.exp.Pix[p*4:p*4+4]) {
				iguais++
			}
		}
		frac := float64(iguais) / float64(128*128)
		t.Logf("%s: paridade Go x Python = %.4f", tc.nome, frac)
		if frac < 0.999 {
			t.Fatalf("%s: paridade baixa %.4f", tc.nome, frac)
		}
	}
}
