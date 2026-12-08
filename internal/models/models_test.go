package models

import (
	"strings"
	"testing"
)

func TestAtribuicoesEmbutidasIncluemV6s(t *testing.T) {
	if !Disponivel() {
		t.Skip("modelos não embutidos (rode make modelos)")
	}
	atrib, err := Texto("ATRIBUICOES.md")
	if err != nil {
		t.Fatalf("erro ao ler ATRIBUICOES.md: %v", err)
	}
	for _, trecho := range []string{"<!-- v7_critico -->", "<!-- v6 -->", "<!-- v6s -->", "v6_render3d"} {
		if !strings.Contains(atrib, trecho) {
			t.Errorf("ATRIBUICOES.md embutido não contém %q", trecho)
		}
	}
	lic, err := Texto("LICENCAS.md")
	if err != nil {
		t.Fatalf("erro ao ler LICENCAS.md: %v", err)
	}
	if !strings.Contains(lic, "datasets/v6s") {
		t.Errorf("LICENCAS.md embutido não menciona datasets/v6s")
	}
}
