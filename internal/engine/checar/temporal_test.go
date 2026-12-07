package checar

import (
	"fmt"
	"path/filepath"
	"testing"

	"github.com/leonardo-moraes360/pixel-artist-skill/internal/engine/imagem"
)

// criarFolhaSintetica monta uma folha horizontal de 4 quadros 24x24 com um ciclo suave de caminhada (loop fechado).
func criarFolhaSintetica() *imagem.RGBA {
	fw, fh := 24, 24
	sheet := imagem.Nova(fh, fw*4)
	// Corpo fixo + pequeno balanço de braço/perna coerente entre quadros (0 -> 1 -> 2 -> 3 -> 0).
	bracoDx := [4]int{0, 1, 0, -1}
	pernaDx := [4]int{-1, 0, 1, 0}
	for f := 0; f < 4; f++ {
		ox := f * fw
		// Cabeça e tronco (estáticos, pés em y=20 -> base_y=21).
		for y := 4; y < 16; y++ {
			for x := 8; x < 16; x++ {
				p := sheet.I(y, ox+x)
				if y < 9 {
					sheet.Pix[p], sheet.Pix[p+1], sheet.Pix[p+2], sheet.Pix[p+3] = 220, 175, 135, 255
				} else {
					sheet.Pix[p], sheet.Pix[p+1], sheet.Pix[p+2], sheet.Pix[p+3] = 60, 100, 175, 255
				}
			}
		}
		// Braço oscilante (2x4)
		bx := 16 + bracoDx[f]
		for y := 10; y < 14; y++ {
			for x := bx; x < bx+2; x++ {
				p := sheet.I(y, ox+x)
				sheet.Pix[p], sheet.Pix[p+1], sheet.Pix[p+2], sheet.Pix[p+3] = 190, 65, 55, 255
			}
		}
		// Pernas (até y=20 inclusive -> base_y = 21 constante)
		lx := 9 + pernaDx[f]
		for y := 16; y < 21; y++ {
			for x := lx; x < lx+2; x++ {
				p := sheet.I(y, ox+x)
				sheet.Pix[p], sheet.Pix[p+1], sheet.Pix[p+2], sheet.Pix[p+3] = 45, 40, 50, 255
			}
			for x := 13; x < 15; x++ {
				p := sheet.I(y, ox+x)
				sheet.Pix[p], sheet.Pix[p+1], sheet.Pix[p+2], sheet.Pix[p+3] = 45, 40, 50, 255
			}
		}
	}
	return sheet
}

func TestTemporalFolhaLimpaELoop(t *testing.T) {
	dir := t.TempDir()
	sheet := criarFolhaSintetica()
	p := gravarSprite(t, dir, "walk.png", sheet)

	rel, err := Checar(Pedido{PNG: p, Sheet: "24x24", Loop: true})
	if err != nil {
		t.Fatal(err)
	}
	if rel.Sheet == nil || rel.Sheet.Temporal == nil || rel.Sheet.Temporal.FechamentoLoop == nil {
		t.Fatalf("auditoria temporal/loop ausente: %+v", rel.Sheet)
	}
	tm := rel.Sheet.Temporal
	if !tm.FlickerPaleta.Passa || !tm.DerivaPivo.Passa || !tm.FechamentoLoop.Passa ||
		!tm.Passa["estabilidade_area"] || !tm.Passa["estabilidade_altura"] {
		t.Fatalf("folha limpa falhou em check temporal: %+v", tm)
	}
	if !rel.Passa["sheet_sem_flicker"] || !rel.Passa["sheet_deriva_pivo"] ||
		!rel.Passa["sheet_estabilidade_area"] || !rel.Passa["sheet_fechamento_loop"] {
		t.Fatalf("rel.Passa deveria passar em todos os checks temporais: %+v", rel.Passa)
	}
}

func TestTemporalDetectaFlicker1Quadro(t *testing.T) {
	dir := t.TempDir()
	sheet := criarFolhaSintetica()
	// Corrompe a paleta apenas do quadro 2 (deslocamento leve de +6 RGB em todas as cores do quadro).
	for y := 0; y < 24; y++ {
		for x := 48; x < 72; x++ {
			p := sheet.I(y, x)
			if sheet.Pix[p+3] > 0 {
				sheet.Pix[p] = uint8(min(255, int(sheet.Pix[p])+6))
				sheet.Pix[p+1] = uint8(min(255, int(sheet.Pix[p+1])+5))
			}
		}
	}
	p := gravarSprite(t, dir, "flicker.png", sheet)
	rel, err := Checar(Pedido{PNG: p, Sheet: "24x24"})
	if err != nil {
		t.Fatal(err)
	}
	if rel.Sheet.Temporal.FlickerPaleta.Passa || rel.Passa["sheet_sem_flicker"] {
		t.Fatalf("flicker de 1 quadro não foi detectado: %+v", rel.Sheet.Temporal.FlickerPaleta)
	}
	if rel.Sheet.Temporal.FechamentoLoop != nil {
		t.Errorf("fechamento_loop não deveria vir preenchido sem --loop")
	}
}

func TestTemporalDetectaEncolhimento15Porcento(t *testing.T) {
	dir := t.TempDir()
	sheet := criarFolhaSintetica()
	// Encolhe o quadro 3 em ~18% de altura e ~30% de área (encolhimento tipo G3).
	for y := 0; y < 24; y++ {
		for x := 72; x < 96; x++ {
			p := sheet.I(y, x)
			sheet.Pix[p], sheet.Pix[p+1], sheet.Pix[p+2], sheet.Pix[p+3] = 0, 0, 0, 0
		}
	}
	for y := 7; y < 21; y++ {
		for x := 72 + 9; x < 72+15; x++ {
			p := sheet.I(y, x)
			sheet.Pix[p], sheet.Pix[p+1], sheet.Pix[p+2], sheet.Pix[p+3] = 60, 100, 175, 255
		}
	}
	p := gravarSprite(t, dir, "shrink.png", sheet)
	rel, err := Checar(Pedido{PNG: p, Sheet: "24x24"})
	if err != nil {
		t.Fatal(err)
	}
	if rel.Passa["sheet_estabilidade_area"] || rel.Passa["sheet_estabilidade_altura"] {
		t.Fatalf("encolhimento G3 não foi detectado: area=%v altura=%v",
			rel.Sheet.Temporal.EstabilidadeArea, rel.Sheet.Temporal.EstabilidadeAltura)
	}
}

func TestTemporalDetectaSaltoPivo3px(t *testing.T) {
	dir := t.TempDir()
	sheet := criarFolhaSintetica()
	// Desloca o quadro 1 para cima em 3 px (salto de base_y = 3 px).
	q1 := sheet.Recorte(0, 24, 24, 48)
	for y := 0; y < 24; y++ {
		for x := 24; x < 48; x++ {
			p := sheet.I(y, x)
			sheet.Pix[p], sheet.Pix[p+1], sheet.Pix[p+2], sheet.Pix[p+3] = 0, 0, 0, 0
		}
	}
	for y := 3; y < 24; y++ {
		for x := 0; x < 24; x++ {
			s := q1.I(y, x)
			d := sheet.I(y-3, 24+x)
			copy(sheet.Pix[d:d+4], q1.Pix[s:s+4])
		}
	}
	p := gravarSprite(t, dir, "pivo.png", sheet)
	rel, err := Checar(Pedido{PNG: p, Sheet: "24x24"})
	if err != nil {
		t.Fatal(err)
	}
	if rel.Sheet.Temporal.DerivaPivo.Passa || rel.Passa["sheet_deriva_pivo"] {
		t.Fatalf("salto de pivô de 3 px não foi detectado: %+v", rel.Sheet.Temporal.DerivaPivo)
	}
	if rel.Sheet.Temporal.DerivaPivo.DesvioBaseYMax != 3 {
		t.Errorf("DesvioBaseYMax=%d, esperado 3", rel.Sheet.Temporal.DerivaPivo.DesvioBaseYMax)
	}
}

func TestTemporalDetectaLoopQuebradoEModoPasta(t *testing.T) {
	dir := t.TempDir()
	// Cria 4 quadros em uma pasta onde o personagem anda progressivamente para a direita (sem retorno ao quadro 0).
	for f := 0; f < 4; f++ {
		img := imagem.Nova(24, 32)
		ox := 2 + f*4 // desloca +4 px por passo -> retorno de 12 px (3x a mediana dos passos internos)
		for y := 6; y < 20; y++ {
			for x := ox; x < ox+8; x++ {
				p := img.I(y, x)
				img.Pix[p], img.Pix[p+1], img.Pix[p+2], img.Pix[p+3] = 180, 120, 90, 255
			}
		}
		gravarSprite(t, dir, fmt.Sprintf("frame_%02d.png", f), img)
	}
	rel, err := Checar(Pedido{Quadros: dir, Loop: true})
	if err != nil {
		t.Fatal(err)
	}
	if rel.Sheet == nil || rel.Sheet.Temporal == nil || rel.Sheet.Temporal.FechamentoLoop == nil {
		t.Fatalf("esperava fechamento_loop no modo pasta: %+v", rel.Sheet)
	}
	if rel.Sheet.Temporal.FechamentoLoop.Passa || rel.Passa["sheet_fechamento_loop"] {
		t.Fatalf("loop quebrado não foi detectado: %+v", rel.Sheet.Temporal.FechamentoLoop)
	}
	if filepath.Base(rel.Sheet.Quadros[0].Nome) != "frame_00.png" {
		t.Errorf("ordem dos quadros inesperada: %+v", rel.Sheet.Quadros)
	}
}
