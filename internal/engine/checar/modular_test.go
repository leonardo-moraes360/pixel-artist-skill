package checar

import (
	"testing"

	"github.com/leonardo-moraes360/pixel-artist-skill/internal/engine/imagem"
)

func pintarBloco(im *imagem.RGBA, y0, y1, x0, x1 int, r, g, b, a uint8) {
	for y := y0; y < y1; y++ {
		for x := x0; x < x1; x++ {
			p := im.I(y, x)
			im.Pix[p], im.Pix[p+1], im.Pix[p+2], im.Pix[p+3] = r, g, b, a
		}
	}
}

func TestChecarPecaModular(t *testing.T) {
	dir := t.TempDir()
	// Luva pequena 4x4 num canvas 32x32 (cobertura 16/1024 = 1.5% < 10%)
	im := imagem.Nova(32, 32)
	pintarBloco(im, 14, 18, 10, 14, 120, 80, 50, 255)
	p := gravarSprite(t, dir, "luva.png", im)

	rel, err := Checar(Pedido{PNG: p, Tipo: "peca"})
	if err != nil {
		t.Fatal(err)
	}
	if _, existe := rel.Passa["cobertura"]; existe {
		t.Errorf("tipo=peca não deveria exigir cobertura >= 10%%: %+v", rel.Passa)
	}
	if !rel.Passa["orcamento_cores_peca"] || !rel.Passa["sem_borda_cortada"] {
		t.Errorf("esperava peca passar orcamento e sem_borda_cortada: %+v", rel.Passa)
	}
}

func TestChecarPermitirAlfaSombra(t *testing.T) {
	dir := t.TempDir()
	im := imagem.Nova(20, 20)
	// Corpo sólido y=3..16, x=5..14 (coordenadas ímpares -> escala nativa 1); sombra nos pés y=16..18 (2x8 = 16 px)
	pintarBloco(im, 3, 16, 5, 14, 100, 120, 140, 255)
	pintarBloco(im, 16, 18, 6, 14, 20, 20, 30, 120)
	p := gravarSprite(t, dir, "com_sombra.png", im)

	relSem, err := Checar(Pedido{PNG: p, Tipo: "sprite"})
	if err != nil {
		t.Fatal(err)
	}
	if relSem.Passa["alfa_binario"] {
		t.Errorf("sem permitir_alfa_sombra deveria falhar alfa_binario")
	}

	relCom, err := Checar(Pedido{PNG: p, Tipo: "sprite", PermitirAlfaSombra: true})
	if err != nil {
		t.Fatal(err)
	}
	if !relCom.Passa["alfa_binario"] || relCom.AlfaParcialCorpo != 0 || relCom.AlfaParcialSombra != 16 {
		t.Errorf("permitir_alfa_sombra inesperado: passa=%+v sombra=%d corpo=%d", relCom.Passa, relCom.AlfaParcialSombra, relCom.AlfaParcialCorpo)
	}

	// Alfa parcial no topo (corpo) ainda deve falhar
	ap := im.I(5, 8)
	im.Pix[ap+3] = 120
	p2 := gravarSprite(t, dir, "corpo_sujo.png", im)
	relRuim, err := Checar(Pedido{PNG: p2, Tipo: "sprite", PermitirAlfaSombra: true})
	if err != nil {
		t.Fatal(err)
	}
	if relRuim.Passa["alfa_binario"] || relRuim.AlfaParcialCorpo != 1 {
		t.Errorf("alfa parcial no corpo deveria falhar: passa=%+v corpo=%d", relRuim.Passa, relRuim.AlfaParcialCorpo)
	}
}

func TestChecarCamadasBordaEFuro(t *testing.T) {
	dir := t.TempDir()
	base := imagem.Nova(16, 16)
	pintarBloco(base, 3, 14, 4, 12, 180, 140, 110, 255)
	// Furo na base (tampado pelo overlay, mas visível ao desequipar)
	furo := base.I(8, 8)
	base.Pix[furo+3] = 0
	pBase := gravarSprite(t, dir, "base.png", base)

	capa := imagem.Nova(16, 16)
	// Tampa o furo da base, mas toca a borda x=15
	pintarBloco(capa, 6, 12, 7, 16, 60, 80, 120, 255)
	pCapa := gravarSprite(t, dir, "capa.png", capa)

	rel, err := Checar(Pedido{PNG: pBase, Camadas: []string{pCapa}})
	if err != nil {
		t.Fatal(err)
	}
	if rel.Camadas == nil {
		t.Fatalf("esperava rel.Camadas preenchido")
	}
	if !rel.Passa["camadas_dimensoes_iguais"] {
		t.Errorf("dimensões eram iguais")
	}
	if rel.Passa["camadas_base_sem_furo"] || rel.Camadas.BaseBuracos != 1 || rel.Camadas.CompostoBuracos != 0 {
		t.Errorf("esperava furo só na base (desequipar): %+v", rel.Camadas)
	}
	if rel.Passa["camadas_sem_borda_cortada"] || rel.Camadas.CamadasTocaBorda != 1 {
		t.Errorf("esperava borda cortada na capa: %+v", rel.Camadas)
	}
}

func TestChecarNormalMapEMascara(t *testing.T) {
	dir := t.TempDir()
	albedo := imagem.Nova(16, 16)
	pintarBloco(albedo, 4, 12, 4, 12, 160, 120, 90, 255)
	pAlb := gravarSprite(t, dir, "albedo.png", albedo)

	// Normal map OpenGL válido com volume (nx varia em x, nz > 0.5)
	nm := imagem.Nova(16, 16)
	for y := 4; y < 12; y++ {
		for x := 4; x < 12; x++ {
			p := nm.I(y, x)
			if x < 8 {
				nm.Pix[p], nm.Pix[p+1], nm.Pix[p+2], nm.Pix[p+3] = 90, 140, 248, 255
			} else {
				nm.Pix[p], nm.Pix[p+1], nm.Pix[p+2], nm.Pix[p+3] = 166, 140, 248, 255
			}
		}
	}
	pNm := gravarSprite(t, dir, "albedo_n.png", nm)

	// Máscara contida no albedo
	ms := imagem.Nova(16, 16)
	pintarBloco(ms, 5, 10, 5, 10, 255, 255, 255, 255)
	pMs := gravarSprite(t, dir, "albedo_pc.png", ms)

	rel, err := Checar(Pedido{PNG: pAlb, NormalMap: pNm, Mascara: pMs})
	if err != nil {
		t.Fatal(err)
	}
	if !rel.Passa["normal_map_valido"] || rel.NormalMap.Chapado {
		t.Errorf("normal map válido falhou: %+v", rel.NormalMap)
	}
	if !rel.Passa["mascara_valida"] || rel.Mascara.ForaAlbedoPixels != 0 {
		t.Errorf("máscara válida falhou: %+v", rel.Mascara)
	}

	// Quebra Z <= 127 no normal e vaza 1 pixel da máscara fora do albedo
	nm.Pix[nm.I(6, 6)+2] = 50
	ms.Pix[ms.I(1, 1)], ms.Pix[ms.I(1, 1)+3] = 255, 255
	pNmRuim := gravarSprite(t, dir, "ruim_n.png", nm)
	pMsRuim := gravarSprite(t, dir, "ruim_pc.png", ms)

	rel2, err := Checar(Pedido{PNG: pAlb, NormalMap: pNmRuim, Mascara: pMsRuim})
	if err != nil {
		t.Fatal(err)
	}
	if rel2.Passa["normal_map_valido"] || rel2.NormalMap.ZInvalidoPixels != 1 {
		t.Errorf("esperava detectar Z inválido: %+v", rel2.NormalMap)
	}
	if rel2.Passa["mascara_valida"] || rel2.Mascara.ForaAlbedoPixels != 1 {
		t.Errorf("esperava detectar pixel fora do albedo na máscara: %+v", rel2.Mascara)
	}
}

func TestChecarRampasIsoladas(t *testing.T) {
	dir := t.TempDir()
	im := imagem.Nova(16, 16)
	// Corpo azul + faixa de pele (#f0c090) em y=4..8, x=6..10
	pintarBloco(im, 4, 12, 4, 12, 60, 100, 180, 255)
	pintarBloco(im, 4, 8, 6, 10, 0xf0, 0xc0, 0x90, 255)
	pIm := gravarSprite(t, dir, "char.png", im)

	// Máscara cobrindo exatamente a pele
	mask := imagem.Nova(16, 16)
	pintarBloco(mask, 4, 8, 6, 10, 255, 255, 255, 255)
	pMask := gravarSprite(t, dir, "pele_mask.png", mask)

	// Com máscara exata -> isolada = true
	relOk, err := Checar(Pedido{PNG: pIm, RampasIsoladas: "#f0c090", MascaraRampa: pMask})
	if err != nil {
		t.Fatal(err)
	}
	if !relOk.Passa["rampas_isoladas"] || relOk.Rampas.VazamentoPixels != 0 {
		t.Errorf("esperava rampa isolada: %+v", relOk.Rampas)
	}

	// Sem máscara (auditoria de peça fixa) -> acusa os 16 pixels da cor reservada
	relVaz, err := Checar(Pedido{PNG: pIm, RampasIsoladas: "#f0c090"})
	if err != nil {
		t.Fatal(err)
	}
	if relVaz.Passa["rampas_isoladas"] || relVaz.Rampas.VazamentoPixels != 16 {
		t.Errorf("esperava 16 pixels de vazamento sem máscara: %+v", relVaz.Rampas)
	}
}
