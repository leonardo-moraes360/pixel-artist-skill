package engine

import (
	"os"
	"path/filepath"
	"strings"
	"testing"

	"github.com/leonardo-moraes360/pixel-artist-skill/internal/engine/imagem"
	"github.com/leonardo-moraes360/pixel-artist-skill/internal/models"
)

func TestNomesGeracao(t *testing.T) {
	casos := []struct {
		q    PedidoGeracao
		want []string
		erro string
	}{
		{q: PedidoGeracao{PNG: "/a/gob.png", Para: "costas", Sementes: 2},
			want: []string{"/a/gob_costas_s0.png", "/a/gob_costas_s1.png"}},
		{q: PedidoGeracao{PNG: "/a/gob.png", Para: "costas", Sementes: 1, Saida: "/b", Prefixo: "t1"},
			want: []string{"/b/t1_costas_s0.png"}},
		{q: PedidoGeracao{PNG: "/a/gob.png", Tarefa: "proximo_quadro", Sementes: 1, Saida: "/b"},
			want: []string{"/b/gob_proximo_s0.png"}},
		{q: PedidoGeracao{PNG: "/a/gob.png", Para: "costas", Sementes: 1, Saida: "/b/gen.PNG"},
			want: []string{"/b/gen.PNG"}},
		{q: PedidoGeracao{PNG: "/a/gob.png", Para: "costas", Sementes: 2, Saida: "/b/gen.png"}, erro: "uma semente"},
		{q: PedidoGeracao{PNG: "/a/gob.png", Para: "costas", Sementes: 1, Saida: "/b/gen.png", Prefixo: "x"}, erro: "prefixo"},
	}
	for _, c := range casos {
		got, err := nomesGeracao(c.q)
		if c.erro != "" {
			if err == nil || !strings.Contains(err.Error(), c.erro) {
				t.Errorf("%+v: erro %v, esperado %q", c.q, err, c.erro)
			}
			continue
		}
		if err != nil || strings.Join(got, ",") != strings.Join(c.want, ",") {
			t.Errorf("%+v: %v %v, esperado %v", c.q, got, err, c.want)
		}
	}
}

func TestGerarRecusaMesmaDirecao(t *testing.T) {
	_, err := Novo(nil).Gerar(PedidoGeracao{PNG: "nao_existe.png", De: "frente", Para: "frente"})
	if err == nil || !strings.Contains(err.Error(), "iguais") {
		t.Fatalf("erro %v", err)
	}
}

func TestValidarRealismoAceitaHifen(t *testing.T) {
	for _, r := range RealismosAceitos {
		if _, err := validarRealismo(r); err != nil {
			t.Errorf("%s: %v", r, err)
		}
	}
	if r, _ := validarRealismo("hiper-realista"); r != "hiper_realista" {
		t.Errorf("hiper-realista virou %q", r)
	}
}

// sprite de teste: retângulo opaco de 12x40 (altura nativa 40) em escala 2, num quadro 32x96.
func spriteTeste(t *testing.T, dir string) string {
	a := imagem.Nova(96, 32)
	for y := 8; y < 48; y++ {
		for x := 2; x < 14; x++ {
			for dy := 0; dy < 2; dy++ {
				for dx := 0; dx < 2; dx++ {
					i := a.I(y*2+dy, x*2+dx)
					a.Pix[i], a.Pix[i+1], a.Pix[i+2], a.Pix[i+3] = uint8(40+y), uint8(20+x*3), 90, 255
				}
			}
		}
	}
	p := filepath.Join(dir, "spr.png")
	if err := a.Gravar(p); err != nil {
		t.Fatal(err)
	}
	return p
}

// TestGerarMesmoQuadro: a saída volta no tamanho da entrada, com JSON descritivo; --saida arquivo grava nele;
// um segundo run avisa que sobrescreveu.
func TestGerarMesmoQuadro(t *testing.T) {
	if !models.Disponivel() {
		t.Skip("sem modelos embutidos (make modelos)")
	}
	dir := t.TempDir()
	png := spriteTeste(t, dir)
	e := Novo(nil)
	r, err := e.Gerar(PedidoGeracao{PNG: png, De: "frente", Para: "costas", Sementes: 2, Saida: filepath.Join(dir, "out")})
	if err != nil {
		if strings.Contains(err.Error(), "ONNX Runtime") {
			t.Skip(err)
		}
		t.Fatal(err)
	}
	if len(r.Saidas) != 2 || r.AlturaEntrada != 40 || len(r.Avisos) != 1 {
		t.Fatalf("resposta %+v", r)
	}
	for _, s := range r.Saidas {
		if s.Tamanho != [2]int{32, 96} {
			t.Errorf("%s: tamanho %v, esperado o da entrada [32 96]", s.Arquivo, s.Tamanho)
		}
		if s.Altura <= 0 || s.RazaoAltura <= 0 || s.Cores <= 0 || len(s.Caixa) != 4 {
			t.Errorf("descrição incompleta: %+v", s)
		}
	}
	arq := filepath.Join(dir, "um.png")
	r, err = e.Gerar(PedidoGeracao{PNG: png, De: "frente", Para: "direita", Saida: arq, Recortar: true})
	if err != nil {
		t.Fatal(err)
	}
	if st, err := os.Stat(arq); err != nil || st.IsDir() {
		t.Fatalf("--saida arquivo: %v", err)
	}
	if len(r.Sobrescritos) != 0 || r.Saidas[0].Tamanho[1] > 64 {
		t.Fatalf("recortada: %+v", r.Saidas[0])
	}
	r, err = e.Gerar(PedidoGeracao{PNG: png, De: "frente", Para: "direita", Saida: arq, Recortar: true})
	if err != nil || len(r.Sobrescritos) != 1 {
		t.Fatalf("sobrescrita sem aviso: %+v %v", r, err)
	}
}

func TestConferirPaleta(t *testing.T) {
	img := imagem.Nova(4, 4)
	for p := 0; p < 16; p++ {
		img.Pix[p*4], img.Pix[p*4+1], img.Pix[p*4+2], img.Pix[p*4+3] = 23, 16, 15, 255
	}
	img.Pix[0], img.Pix[1], img.Pix[2] = 250, 10, 10
	pal := imagem.NovaPaletaLab([]imagem.Cor{{23, 16, 15}})
	rp := conferirPaleta(img, pal)
	if rp.Conforme || rp.ForaCores != 1 || rp.ForaPixels != 1 {
		t.Fatalf("paleta inesperada: %+v", rp)
	}
}
