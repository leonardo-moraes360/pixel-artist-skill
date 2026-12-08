// Package checar implementa os checks determinísticos da §8 da skill pixel-artist sem depender de Python:
// alfa binário, buracos internos (e fechamento morfológico de raio 2), cantos em L, pixels isolados, aderência à
// paleta mestre, painel cor | silhueta | cinza, checks de cena (port de tools/planos.py) e checagem de spritesheet.
package checar

import (
	"fmt"
	"math"
	"os"
	"path/filepath"
	"sort"
	"strconv"
	"strings"

	"github.com/leonardo-moraes360/pixel-artist-skill/internal/engine/imagem"
)

// Pedido descreve as opções de checagem.
type Pedido struct {
	PNG      string `json:"png"`
	Tipo     string `json:"tipo,omitempty"`     // sprite (padrão) | cena | tile | prop | efeito | peca
	Realismo string `json:"realismo,omitempty"` // chibi | estilizado | realista | hiper-realista
	Paleta   string `json:"paleta,omitempty"`   // arquivo .gpl/.hex/.txt/.json/.png ou lista hex
	Painel   string `json:"painel,omitempty"`   // caminho opcional para gravar painel cor | silhueta | cinza
	Zoom     int    `json:"zoom,omitempty"`     // zoom do painel (padrão 4)
	// Opções de cena (tools/planos.py):
	Frente string `json:"frente,omitempty"` // "y0,y1"
	Fundo  string `json:"fundo,omitempty"`  // "x0,y0,x1,y1"
	Foco   string `json:"foco,omitempty"`   // "x0,y0,x1,y1"
	Perfil bool   `json:"perfil,omitempty"`
	Faixas int    `json:"faixas,omitempty"` // padrão 12
	// Opções de spritesheet / animação:
	Sheet   string `json:"sheet,omitempty"`   // "WxH" (tamanho de cada quadro na grade)
	Quadros string `json:"quadros,omitempty"` // pasta com quadros PNG ordenados
	Loop    bool   `json:"loop,omitempty"`    // ativa checagem de fechamento de loop (quadro_N -> quadro_0)
	// Opções modulares (proposta 2026-12-05-sprites-modulares-pixely.md):
	PermitirAlfaSombra bool     `json:"permitir_alfa_sombra,omitempty"` // permite alfa parcial nos 20% inferiores (sombra de contato)
	Camadas            []string `json:"camadas,omitempty"`              // overlays alinhados empilhados sobre PNG base
	NormalMap          string   `json:"normal_map,omitempty"`           // mapa normal OpenGL (_n.png) para validar alfa 1:1 e +Y up / Z>0.5
	Mascara            string   `json:"mascara,omitempty"`              // máscara auxiliar (_pc.png / _m.png) para validar contenção no albedo
	RampasIsoladas     string   `json:"rampas_isoladas,omitempty"`      // paleta/lista hex de cores reservadas para palette swap
	MascaraRampa       string   `json:"mascara_rampa,omitempty"`        // máscara PNG onde cores reservadas são permitidas
}

// Relatorio é o JSON retornado por Checar.
type Relatorio struct {
	Tamanho           [2]int              `json:"tamanho"`
	EscalaNativa      int                 `json:"escala_nativa"`
	Tipo              string              `json:"tipo"`
	Realismo          string              `json:"realismo,omitempty"`
	CaixaAlfa         []int               `json:"caixa_xyxy"`
	TocaBorda         bool                `json:"toca_borda,omitempty"`
	Opacos            int                 `json:"opacos"`
	Cobertura         float64             `json:"cobertura"`
	AlfaParcial       int                 `json:"alfa_parcial"`
	AlfaParcialSombra int                 `json:"alfa_parcial_sombra,omitempty"`
	AlfaParcialCorpo  int                 `json:"alfa_parcial_corpo,omitempty"`
	Buracos           int                 `json:"buracos"`
	FurosRaio2        int                 `json:"furos_fechamento_r2"`
	CantosL           int                 `json:"cantos_l"`
	BordaPixels       int                 `json:"borda_pixels"`
	CantosLFrac       float64             `json:"cantos_l_frac"`
	Isolados          int                 `json:"isolados"`
	IsoladosFrac      float64             `json:"isolados_frac"`
	Cores             int                 `json:"cores"`
	MaiorCorHex       string              `json:"maior_cor,omitempty"`
	MaiorCorFrac      float64             `json:"maior_cor_frac"`
	Paleta            *RelatorioPaleta    `json:"paleta,omitempty"`
	Cena              *RelatorioCena      `json:"cena,omitempty"`
	Sheet             *RelatorioSheet     `json:"sheet,omitempty"`
	Camadas           *RelatorioCamadas   `json:"camadas,omitempty"`
	NormalMap         *RelatorioNormalMap `json:"normal_map,omitempty"`
	Mascara           *RelatorioMascara   `json:"mascara,omitempty"`
	Rampas            *RelatorioRampas    `json:"rampas,omitempty"`
	Passa             map[string]bool     `json:"passa"`
	Avisos            []string            `json:"avisos,omitempty"`
	Arquivos          []string            `json:"arquivos,omitempty"`
}

// RelatorioPaleta resume a conformidade contra a paleta mestre.
type RelatorioPaleta struct {
	TotalPaleta  int      `json:"total_paleta"`
	ForaCores    int      `json:"fora_cores"`
	ForaPixels   int      `json:"fora_pixels"`
	ForaFrac     float64  `json:"fora_frac"`
	ExemplosFora []string `json:"exemplos_fora,omitempty"`
	Conforme     bool     `json:"conforme"`
}

// MetricaPlano reúne contraste (desvio de L*), saturação média (C*ab) e detalhe (mudança entre vizinhos).
type MetricaPlano struct {
	Contraste float64 `json:"contraste"`
	Saturacao float64 `json:"saturacao"`
	Detalhe   float64 `json:"detalhe"`
}

// RelatorioPerfil traz o detalhe por faixa horizontal (port de planos.py --perfil).
type RelatorioPerfil struct {
	DetalhePorFaixa     []float64 `json:"detalhe_por_faixa"`
	SaltoMaxLog2        float64   `json:"salto_max_log2"`
	SaltoMaxEntreFaixas [2]int    `json:"salto_max_entre_faixas"`
	PassaSalto          bool      `json:"passa_salto"`
}

// RelatorioCena é o port exato do JSON de tools/planos.py.
type RelatorioCena struct {
	Realismo             string           `json:"realismo"`
	FaixaDetalhe         [2]float64       `json:"faixa_detalhe"`
	Frente               MetricaPlano     `json:"frente"`
	Fundo                MetricaPlano     `json:"fundo"`
	Foco                 *MetricaPlano    `json:"foco,omitempty"`
	CaixaFundo           [4]int           `json:"caixa_fundo"`
	CaixaFundoAutomatica bool             `json:"caixa_fundo_automatica"`
	RazaoFundoFrente     MetricaPlano     `json:"razao_fundo_frente"`
	Passa                map[string]bool  `json:"passa"`
	Perfil               *RelatorioPerfil `json:"perfil,omitempty"`
}

// QuadroInfo resume um quadro individual da animação.
type QuadroInfo struct {
	Indice      int        `json:"indice"`
	Nome        string     `json:"nome,omitempty"`
	Tamanho     [2]int     `json:"tamanho"`
	CaixaAlfa   []int      `json:"caixa_xyxy"`
	Altura      int        `json:"altura"`
	BaseY       int        `json:"base_y"`
	CentroMassa [2]float64 `json:"centro_massa,omitempty"`
	Opacos      int        `json:"opacos"`
	Cores       int        `json:"cores"`
	AlfaParcial int        `json:"alfa_parcial"`
	TocaBorda   bool       `json:"toca_borda"`
	ForaPaleta  int        `json:"fora_paleta,omitempty"`
}

// RelatorioSheet resume a consistência entre quadros de uma spritesheet ou pasta de frames.
type RelatorioSheet struct {
	TotalQuadros     int                `json:"total_quadros"`
	TamanhoQuadro    [2]int             `json:"tamanho_quadro"`
	TamanhosIguais   bool               `json:"tamanhos_iguais"`
	DesvioBaseYMax   int                `json:"desvio_base_y_max"`
	RazaoAlturaMin   float64            `json:"razao_altura_min"`
	RazaoAlturaMax   float64            `json:"razao_altura_max"`
	CoresUniao       int                `json:"cores_uniao"`
	QuadrosTocaBorda int                `json:"quadros_toca_borda"`
	Temporal         *RelatorioTemporal `json:"temporal,omitempty"`
	Quadros          []QuadroInfo       `json:"quadros"`
}

func arred(v float64, casas int) float64 {
	p := math.Pow(10, float64(casas))
	return math.Round(v*p) / p
}

func normalizarRealismo(r string) string {
	r = strings.TrimSpace(strings.ToLower(strings.ReplaceAll(r, "_", "-")))
	if r == "" {
		return "estilizado"
	}
	return r
}

// Checar executa os checks mecânicos da §8 e, quando pedido, os checks de cena e/ou spritesheet.
func Checar(q Pedido) (*Relatorio, error) {
	tipo := strings.TrimSpace(strings.ToLower(q.Tipo))
	if tipo == "" {
		tipo = "sprite"
	}
	var pal *imagem.PaletaLab
	if q.Paleta != "" {
		cores, err := imagem.LerPaleta(q.Paleta)
		if err != nil {
			return nil, err
		}
		pal = imagem.NovaPaletaLab(cores)
	}

	// Modo pasta de quadros (sem PNG único obrigatório).
	if q.Quadros != "" && q.PNG == "" {
		sh, err := checarPastaQuadros(q.Quadros, pal, q.Loop)
		if err != nil {
			return nil, err
		}
		rel := &Relatorio{
			Tamanho: sh.TamanhoQuadro,
			Tipo:    "sheet",
			Sheet:   sh,
			Passa: map[string]bool{
				"tamanhos_iguais": sh.TamanhosIguais,
				"pivo_estavel":    sh.DesvioBaseYMax <= 2,
				"sem_vazamento":   sh.QuadrosTocaBorda == 0,
			},
		}
		aplicarPassaTemporal(rel, sh)
		return rel, nil
	}

	img, err := imagem.Ler(q.PNG)
	if err != nil {
		return nil, fmt.Errorf("ler %s: %w", q.PNG, err)
	}

	// Em escala nativa para os checks geométricos (cantos em L, buracos, isolados).
	escala := imagem.NativeScale(img)
	nat := img
	if escala > 1 {
		nat = img.Passo(escala)
	}

	rel := analisarImagem(nat, img, escala, tipo, q.Realismo, pal, q.PermitirAlfaSombra)

	if tipo == "cena" {
		rc, err := analisarCena(nat, q)
		if err != nil {
			return nil, err
		}
		rel.Cena = rc
		for k, ok := range rc.Passa {
			rel.Passa["cena_"+k] = ok
		}
		if rc.Perfil != nil {
			rel.Passa["cena_salto_perfil"] = rc.Perfil.PassaSalto
		}
	}

	if q.Sheet != "" {
		sh, err := checarSpritesheet(img, q.Sheet, pal, q.Loop)
		if err != nil {
			return nil, err
		}
		rel.Sheet = sh
		rel.Passa["sheet_pivo_estavel"] = sh.DesvioBaseYMax <= 2
		rel.Passa["sheet_sem_vazamento"] = sh.QuadrosTocaBorda == 0
		aplicarPassaTemporal(rel, sh)
	} else if q.Quadros != "" {
		sh, err := checarPastaQuadros(q.Quadros, pal, q.Loop)
		if err != nil {
			return nil, err
		}
		rel.Sheet = sh
		rel.Passa["sheet_pivo_estavel"] = sh.DesvioBaseYMax <= 2
		rel.Passa["sheet_sem_vazamento"] = sh.QuadrosTocaBorda == 0
		aplicarPassaTemporal(rel, sh)
	}

	albedoRef := img
	if len(q.Camadas) > 0 {
		rc, comp, err := checarCamadas(img, q.PNG, q.Camadas, q.Sheet)
		if err != nil {
			return nil, err
		}
		rel.Camadas = rc
		rel.Passa["camadas_dimensoes_iguais"] = rc.DimensoesIguais
		rel.Passa["camadas_base_sem_furo"] = rc.BaseSemFuro
		rel.Passa["camadas_sem_borda_cortada"] = rc.CamadasTocaBorda == 0
		rel.Passa["camadas_pivo_alinhado"] = rc.DesvioBaseYMax <= 2
		albedoRef = comp
	}

	if q.NormalMap != "" {
		rn, err := checarNormalMap(albedoRef, q.NormalMap)
		if err != nil {
			return nil, err
		}
		rel.NormalMap = rn
		rel.Passa["normal_map_valido"] = rn.Valido
		if rn.Chapado {
			rel.Avisos = append(rel.Avisos, "normal map praticamente chapado (desvio XY < 0,02); confira volume por membro")
		}
	}

	if q.Mascara != "" {
		rm, err := checarMascara(albedoRef, q.Mascara)
		if err != nil {
			return nil, err
		}
		rel.Mascara = rm
		rel.Passa["mascara_valida"] = rm.Valida
	}

	if q.RampasIsoladas != "" {
		rr, err := checarRampasIsoladas(albedoRef, q.RampasIsoladas, q.MascaraRampa)
		if err != nil {
			return nil, err
		}
		rel.Rampas = rr
		rel.Passa["rampas_isoladas"] = rr.Isolada
	}

	if q.Painel != "" {
		zoom := q.Zoom
		if zoom <= 0 {
			zoom = 4
		}
		if err := PainelChecagem(nat, zoom).Gravar(q.Painel); err != nil {
			return nil, err
		}
		rel.Arquivos = append(rel.Arquivos, q.Painel)
	}

	return rel, nil
}

func analisarImagem(nat, orig *imagem.RGBA, escala int, tipo, realismo string, pal *imagem.PaletaLab, permitirAlfaSombra bool) *Relatorio {
	total := nat.H * nat.W
	op := make([]bool, total)
	alfaParcial := 0
	nOp := 0
	for p := 0; p < total; p++ {
		a := nat.Pix[p*4+3]
		if a > 0 && a < 255 {
			alfaParcial++
		}
		if a > 0 {
			op[p] = true
			nOp++
		}
	}

	caixa := []int{}
	tocaBorda := false
	y0c, y1c := 0, nat.H
	if y0, x0, y1, x1, ok := nat.CaixaAlfa(); ok {
		caixa = []int{x0, y0, x1, y1}
		tocaBorda = x0 == 0 || y0 == 0 || x1 == nat.W || y1 == nat.H
		y0c, y1c = y0, y1
	}
	cobertura := float64(nOp) / float64(max(total, 1))

	alfaSombra, alfaCorpo := 0, alfaParcial
	if permitirAlfaSombra && alfaParcial > 0 {
		// Faixa inferior de 20% da caixa da silhueta (sombra de contato nos pés).
		faixaY := y1c - int(math.Ceil(0.20*float64(max(1, y1c-y0c))))
		alfaSombra, alfaCorpo = 0, 0
		for y := 0; y < nat.H; y++ {
			for x := 0; x < nat.W; x++ {
				a := nat.Alfa(y, x)
				if a > 0 && a < 255 {
					if y >= faixaY {
						alfaSombra++
					} else {
						alfaCorpo++
					}
				}
			}
		}
	}

	// Buracos transparentes cercados pela silhueta (flood-fill a partir das bordas).
	buracos := contarBuracos(op, nat.H, nat.W)
	// Furos pequenos via fechamento morfológico de raio 2 (preenche furos estreitos < ~3 px sem contar vãos largos).
	furosR2 := contarFurosFechamento(op, nat.H, nat.W, 2)

	// Cantos em L na borda da silhueta (desconsiderando pixels colados na borda do quadro).
	cantosL, bordaPx := contarCantosL(op, nat.H, nat.W)
	cantosFrac := 0.0
	if bordaPx > 0 {
		cantosFrac = float64(cantosL) / float64(bordaPx)
	}

	// Pixels isolados (sem vizinho 8-conectado de mesma cor RGB entre opacos).
	isolados := contarIsolados(nat, op)
	isoladosFrac := 0.0
	if nOp > 0 {
		isoladosFrac = float64(isolados) / float64(nOp)
	}

	// Paleta e cobertura da maior cor.
	cores, _, cont := imagem.Unicas(nat, func(p int) bool { return op[p] })
	maiorCor := ""
	maiorCont := 0
	for i, n := range cont {
		if n > maiorCont {
			maiorCont = n
			maiorCor = imagem.Hex(cores[i])
		}
	}
	maiorFrac := 0.0
	if nOp > 0 {
		maiorFrac = float64(maiorCont) / float64(nOp)
	}

	rel := &Relatorio{
		Tamanho:           [2]int{orig.W, orig.H},
		EscalaNativa:      escala,
		Tipo:              tipo,
		Realismo:          realismo,
		CaixaAlfa:         caixa,
		TocaBorda:         tocaBorda,
		Opacos:            nOp,
		Cobertura:         arred(cobertura, 4),
		AlfaParcial:       alfaParcial,
		AlfaParcialSombra: alfaSombra,
		AlfaParcialCorpo:  alfaCorpo,
		Buracos:           buracos,
		FurosRaio2:        furosR2,
		CantosL:           cantosL,
		BordaPixels:       bordaPx,
		CantosLFrac:       arred(cantosFrac, 4),
		Isolados:          isolados,
		IsoladosFrac:      arred(isoladosFrac, 4),
		Cores:             len(cores),
		MaiorCorHex:       maiorCor,
		MaiorCorFrac:      arred(maiorFrac, 4),
		Passa:             map[string]bool{},
	}

	if permitirAlfaSombra {
		rel.Passa["alfa_binario"] = alfaCorpo == 0
	} else {
		rel.Passa["alfa_binario"] = alfaParcial == 0
	}
	if tipo == "cena" || tipo == "tile" {
		rel.Passa["opaco"] = nOp == total
	} else {
		rel.Passa["sem_buracos"] = buracos == 0
		rel.Passa["cantos_l"] = cantosFrac <= 0.02
		rel.Passa["sem_borda_cortada"] = !tocaBorda
		if tipo == "peca" {
			// Peça modular isolada (luva, elmo, arma): cobertura pode ser < 10%; referência empírica de 4-12 cores.
			rel.Passa["orcamento_cores_peca"] = len(cores) <= 16
			if len(cores) > 12 {
				rel.Avisos = append(rel.Avisos, fmt.Sprintf("peça modular isolada com %d cores (referência empírica: 4–12 cores)", len(cores)))
			}
		} else {
			rel.Passa["cobertura"] = cobertura >= 0.10 && cobertura <= 0.90
			rel.Passa["sem_area_chapada"] = maiorFrac <= 0.40
		}
	}

	if pal != nil {
		rp := &RelatorioPaleta{TotalPaleta: len(pal.Cores)}
		for i, c := range cores {
			if !pal.Conj[c] {
				rp.ForaCores++
				rp.ForaPixels += cont[i]
				if len(rp.ExemplosFora) < 10 {
					rp.ExemplosFora = append(rp.ExemplosFora, imagem.Hex(c))
				}
			}
		}
		if nOp > 0 {
			rp.ForaFrac = arred(float64(rp.ForaPixels)/float64(nOp), 4)
		}
		rp.Conforme = rp.ForaPixels == 0
		rel.Paleta = rp
		rel.Passa["paleta"] = rp.Conforme
	}

	if escala > 1 {
		rel.Avisos = append(rel.Avisos, fmt.Sprintf("imagem ampliada %dx; checks geométricos medidos em escala nativa (%dx%d)", escala, nat.W, nat.H))
	}
	return rel
}

// contarBuracos conta pixels transparentes que não alcançam a borda do quadro por 4-conectividade.
func contarBuracos(op []bool, h, w int) int {
	ext := make([]bool, h*w)
	fila := make([]int, 0, 2*(h+w))
	empurrar := func(y, x int) {
		p := y*w + x
		if !op[p] && !ext[p] {
			ext[p] = true
			fila = append(fila, p)
		}
	}
	for x := 0; x < w; x++ {
		empurrar(0, x)
		empurrar(h-1, x)
	}
	for y := 0; y < h; y++ {
		empurrar(y, 0)
		empurrar(y, w-1)
	}
	for head := 0; head < len(fila); head++ {
		p := fila[head]
		y, x := p/w, p%w
		if y > 0 {
			empurrar(y-1, x)
		}
		if y+1 < h {
			empurrar(y+1, x)
		}
		if x > 0 {
			empurrar(y, x-1)
		}
		if x+1 < w {
			empurrar(y, x+1)
		}
	}
	n := 0
	for p := range op {
		if !op[p] && !ext[p] {
			n++
		}
	}
	return n
}

// contarFurosFechamento aplica fechamento morfológico binário (dilatação + erosão) com disco de raio r e conta
// pixels transparentes preenchidos que não pertencem a vãos externos largos.
func contarFurosFechamento(op []bool, h, w, r int) int {
	dil := make([]bool, h*w)
	r2 := r * r
	for y := 0; y < h; y++ {
		for x := 0; x < w; x++ {
			if !op[y*w+x] {
				continue
			}
			for dy := -r; dy <= r; dy++ {
				yy := y + dy
				if yy < 0 || yy >= h {
					continue
				}
				for dx := -r; dx <= r; dx++ {
					if dx*dx+dy*dy > r2 {
						continue
					}
					xx := x + dx
					if xx >= 0 && xx < w {
						dil[yy*w+xx] = true
					}
				}
			}
		}
	}
	fech := make([]bool, h*w)
	for y := 0; y < h; y++ {
		for x := 0; x < w; x++ {
			if !dil[y*w+x] {
				continue
			}
			todos := true
			for dy := -r; dy <= r && todos; dy++ {
				yy := y + dy
				for dx := -r; dx <= r; dx++ {
					if dx*dx+dy*dy > r2 {
						continue
					}
					xx := x + dx
					if yy < 0 || yy >= h || xx < 0 || xx >= w || !dil[yy*w+xx] {
						todos = false
						break
					}
				}
			}
			fech[y*w+x] = todos
		}
	}
	n := 0
	for p := range op {
		if fech[p] && !op[p] {
			n++
		}
	}
	return n
}

// contarCantosL conta pixels de borda da silhueta que formam "doubles" em L (dois vizinhos de borda ortogonais +
// o diagonal entre eles também opaco, caracterizando traço engrossado em 1 px). Ignora borda cortada pelo quadro.
func contarCantosL(op []bool, h, w int) (cantos, bordaTotal int) {
	er := imagem.ErosaoBinaria(op, h, w)
	borda := make([]bool, h*w)
	for y := 0; y < h; y++ {
		for x := 0; x < w; x++ {
			p := y*w + x
			if op[p] && !er[p] {
				borda[p] = true
			}
		}
	}
	ehBorda := func(y, x int) bool {
		if y < 0 || y >= h || x < 0 || x >= w {
			return false
		}
		return borda[y*w+x]
	}
	for y := 1; y < h-1; y++ {
		for x := 1; x < w-1; x++ {
			p := y*w + x
			if !borda[p] {
				continue
			}
			bordaTotal++
			// Canto em L redundante na borda: dois vizinhos cardeais são borda, o canto oposto é transparente
			// e o diagonal entre os dois cardeais é borda (ou opaco interno fechando o L).
			norte, sul, oeste, leste := ehBorda(y-1, x), ehBorda(y+1, x), ehBorda(y, x-1), ehBorda(y, x+1)
			emL := (norte && leste && !op[(y+1)*w+(x-1)]) ||
				(norte && oeste && !op[(y+1)*w+(x+1)]) ||
				(sul && leste && !op[(y-1)*w+(x-1)]) ||
				(sul && oeste && !op[(y-1)*w+(x+1)])
			if emL {
				cantos++
			}
		}
	}
	return cantos, bordaTotal
}

func contarIsolados(a *imagem.RGBA, op []bool) int {
	n := 0
	for y := 0; y < a.H; y++ {
		for x := 0; x < a.W; x++ {
			p := y*a.W + x
			if !op[p] {
				continue
			}
			r, g, b := a.Pix[p*4], a.Pix[p*4+1], a.Pix[p*4+2]
			igual := false
			for dy := -1; dy <= 1 && !igual; dy++ {
				yy := y + dy
				if yy < 0 || yy >= a.H {
					continue
				}
				for dx := -1; dx <= 1; dx++ {
					if dy == 0 && dx == 0 {
						continue
					}
					xx := x + dx
					if xx < 0 || xx >= a.W {
						continue
					}
					q := yy*a.W + xx
					if op[q] && a.Pix[q*4] == r && a.Pix[q*4+1] == g && a.Pix[q*4+2] == b {
						igual = true
						break
					}
				}
			}
			if !igual {
				n++
			}
		}
	}
	return n
}

// ---- Cena (port de tools/planos.py) ----

var faixaDetalheCena = map[string][2]float64{
	"hiper-realista": {0.6, 0.9},
	"realista":       {0.4, 0.6},
	"estilizado":     {0.25, 0.5},
	"chibi":          {0.25, 0.5},
}

func parseInts(s string, esperado int) ([]int, error) {
	partes := strings.Split(strings.TrimSpace(s), ",")
	if len(partes) != esperado {
		return nil, fmt.Errorf("esperava %d inteiros separados por vírgula em %q", esperado, s)
	}
	out := make([]int, esperado)
	for i, p := range partes {
		v, err := strconv.Atoi(strings.TrimSpace(p))
		if err != nil {
			return nil, fmt.Errorf("inteiro inválido em %q: %w", s, err)
		}
		out[i] = v
	}
	return out, nil
}

func analisarCena(a *imagem.RGBA, q Pedido) (*RelatorioCena, error) {
	real := normalizarRealismo(q.Realismo)
	faixa, ok := faixaDetalheCena[real]
	if !ok {
		real = "estilizado"
		faixa = faixaDetalheCena[real]
	}

	h, w := a.H, a.W
	op := make([]bool, h*w)
	codes := make([]uint32, h*w)
	labs := make([][3]float64, h*w)
	cacheLab := map[imagem.Cor][3]float64{}
	for p := 0; p < h*w; p++ {
		op[p] = a.Pix[p*4+3] >= 128
		c := imagem.Cor{a.Pix[p*4], a.Pix[p*4+1], a.Pix[p*4+2]}
		codes[p] = uint32(c[0])<<16 | uint32(c[1])<<8 | uint32(c[2])
		l, ok := cacheLab[c]
		if !ok {
			l = imagem.Lab(c)
			cacheLab[c] = l
		}
		labs[p] = l
	}
	// Mapa de mudança de cor entre vizinhos (direita e baixo, igual a planos.py).
	ch := make([]bool, h*w)
	for y := 0; y < h; y++ {
		for x := 0; x < w; x++ {
			p := y*w + x
			if x+1 < w && codes[p] != codes[p+1] {
				ch[p] = true
			}
			if y+1 < h && codes[p] != codes[p+w] {
				ch[p] = true
			}
		}
	}

	medir := func(x0, y0, x1, y1 int) MetricaPlano {
		x0, y0 = max(0, x0), max(0, y0)
		x1, y1 = min(w, x1), min(h, y1)
		n := 0
		var somaL, somaC, somaCh float64
		for y := y0; y < y1; y++ {
			for x := x0; x < x1; x++ {
				p := y*w + x
				if !op[p] {
					continue
				}
				n++
				somaL += labs[p][0]
				somaC += math.Hypot(labs[p][1], labs[p][2])
				if ch[p] {
					somaCh++
				}
			}
		}
		if n == 0 {
			return MetricaPlano{}
		}
		mediaL := somaL / float64(n)
		var varL float64
		for y := y0; y < y1; y++ {
			for x := x0; x < x1; x++ {
				p := y*w + x
				if !op[p] {
					continue
				}
				d := labs[p][0] - mediaL
				varL += d * d
			}
		}
		return MetricaPlano{
			Contraste: arred(math.Sqrt(varL/float64(n)), 2),
			Saturacao: arred(somaC/float64(n), 2),
			Detalhe:   arred(somaCh/float64(n), 3),
		}
	}

	frY0, frY1 := int(float64(h)*0.8), h
	if q.Frente != "" {
		v, err := parseInts(q.Frente, 2)
		if err != nil {
			return nil, fmt.Errorf("--frente: %w", err)
		}
		frY0, frY1 = v[0], v[1]
	}

	var cx [4]int
	auto := q.Fundo == ""
	if !auto {
		v, err := parseInts(q.Fundo, 4)
		if err != nil {
			return nil, fmt.Errorf("--fundo: %w", err)
		}
		cx = [4]int{v[0], v[1], v[2], v[3]}
	} else {
		y0, ok := inicioDoTerreno(codes, h, w)
		var y1 int
		if ok {
			y1 = min(h, y0+h/4)
		} else {
			y0, y1 = int(float64(h)*0.2), int(float64(h)*0.45)
		}
		cx = [4]int{0, y0, w, y1}
	}

	F := medir(0, frY0, w, frY1)
	B := medir(cx[0], cx[1], cx[2], cx[3])
	razao := MetricaPlano{
		Contraste: arred(B.Contraste/math.Max(F.Contraste, 1e-6), 2),
		Saturacao: arred(B.Saturacao/math.Max(F.Saturacao, 1e-6), 2),
		Detalhe:   arred(B.Detalhe/math.Max(F.Detalhe, 1e-6), 2),
	}
	passa := map[string]bool{
		"contraste": razao.Contraste >= 0.3 && razao.Contraste <= 0.5,
		"saturacao": razao.Saturacao <= 0.6,
		"detalhe":   razao.Detalhe >= faixa[0] && razao.Detalhe <= faixa[1],
	}

	rc := &RelatorioCena{
		Realismo:             real,
		FaixaDetalhe:         faixa,
		Frente:               F,
		Fundo:                B,
		CaixaFundo:           cx,
		CaixaFundoAutomatica: auto,
		RazaoFundoFrente:     razao,
		Passa:                passa,
	}

	if q.Foco != "" {
		v, err := parseInts(q.Foco, 4)
		if err != nil {
			return nil, fmt.Errorf("--foco: %w", err)
		}
		fo := medir(v[0], v[1], v[2], v[3])
		rc.Foco = &fo
		rc.Passa["foco_mais_contrastado_que_fundo"] = fo.Contraste >= B.Contraste
	}

	if q.Perfil {
		nFaixas := q.Faixas
		if nFaixas <= 1 {
			nFaixas = 12
		}
		d := make([]float64, nFaixas)
		for i := 0; i < nFaixas; i++ {
			y0, y1 := h*i/nFaixas, h*(i+1)/nFaixas
			if y1 <= y0 {
				d[i] = 1e-3
				continue
			}
			m := 0
			for y := y0; y < y1; y++ {
				for x := 0; x < w; x++ {
					if ch[y*w+x] {
						m++
					}
				}
			}
			d[i] = math.Max(float64(m)/float64((y1-y0)*w), 1e-3)
		}
		saltoMax := -1.0
		kMax := 0
		for i := 0; i < nFaixas-1; i++ {
			s := math.Abs(math.Log2(d[i+1] / d[i]))
			if s > saltoMax {
				saltoMax = s
				kMax = i
			}
		}
		dArred := make([]float64, nFaixas)
		for i, v := range d {
			dArred[i] = arred(v, 3)
		}
		rc.Perfil = &RelatorioPerfil{
			DetalhePorFaixa:     dArred,
			SaltoMaxLog2:        arred(saltoMax, 2),
			SaltoMaxEntreFaixas: [2]int{kMax, kMax + 1},
			PassaSalto:          saltoMax <= 0.6,
		}
	}

	return rc, nil
}

func inicioDoTerreno(codes []uint32, h, w int) (int, bool) {
	topoLinhas := max(2, h/10)
	baixo := map[uint32]bool{}
	for y := h / 2; y < h; y++ {
		for x := 0; x < w; x++ {
			baixo[codes[y*w+x]] = true
		}
	}
	ceu := map[uint32]bool{}
	for y := 0; y < topoLinhas; y++ {
		for x := 0; x < w; x++ {
			c := codes[y*w+x]
			if !baixo[c] {
				ceu[c] = true
			}
		}
	}
	if len(ceu) == 0 {
		return 0, false
	}
	frac := make([]float64, h)
	for y := 0; y < h; y++ {
		n := 0
		for x := 0; x < w; x++ {
			if ceu[codes[y*w+x]] {
				n++
			}
		}
		frac[y] = float64(n) / float64(w)
	}
	for y := h / 10; y < h-3; y++ {
		if frac[y] < 0.5 && frac[y+1] < 0.5 && frac[y+2] < 0.5 {
			return y, true
		}
	}
	return 0, false
}

// ---- Spritesheet / pasta de quadros ----

func parseWxH(s string) (int, int, error) {
	p := strings.Split(strings.ToLower(strings.TrimSpace(s)), "x")
	if len(p) != 2 {
		return 0, 0, fmt.Errorf("tamanho inválido %q (use WxH, ex.: 128x128)", s)
	}
	w, err1 := strconv.Atoi(strings.TrimSpace(p[0]))
	h, err2 := strconv.Atoi(strings.TrimSpace(p[1]))
	if err1 != nil || err2 != nil || w <= 0 || h <= 0 {
		return 0, 0, fmt.Errorf("tamanho inválido %q", s)
	}
	return w, h, nil
}

func aplicarPassaTemporal(rel *Relatorio, sh *RelatorioSheet) {
	if sh == nil || sh.Temporal == nil {
		return
	}
	t := sh.Temporal
	rel.Passa["sheet_sem_flicker"] = t.FlickerPaleta.Passa
	rel.Passa["sheet_estabilidade_area"] = t.Passa["estabilidade_area"]
	rel.Passa["sheet_estabilidade_altura"] = t.Passa["estabilidade_altura"]
	rel.Passa["sheet_deriva_pivo"] = t.DerivaPivo.Passa
	if !t.FlickerPaleta.Passa {
		rel.Avisos = append(rel.Avisos, fmt.Sprintf(
			"flicker de paleta detectado na folha (cores isoladas=%.1f%%, pixels estáticos=%.1f%%); rode normalizar_sprite com --sheet para paleta OKLab unificada",
			t.FlickerPaleta.CoresIsoladasFrac*100, t.FlickerPaleta.PixelsEstaticosFrac*100,
		))
	}
	if !t.Passa["estabilidade_area"] || !t.Passa["estabilidade_altura"] {
		rel.Avisos = append(rel.Avisos, fmt.Sprintf(
			"variação anômala de escala/proporção na folha (área min/max=%.2f, altura min/max=%.2f)",
			t.EstabilidadeArea, t.EstabilidadeAltura,
		))
	}
	if !t.DerivaPivo.Passa {
		rel.Avisos = append(rel.Avisos, fmt.Sprintf(
			"deriva de pivô detectada na folha (desvio base_y=%d px, salto centro=%.2f px)",
			t.DerivaPivo.DesvioBaseYMax, t.DerivaPivo.SaltoCentroMax,
		))
	}
	if t.FechamentoLoop != nil {
		rel.Passa["sheet_fechamento_loop"] = t.FechamentoLoop.Passa
		if !t.FechamentoLoop.Passa {
			rel.Avisos = append(rel.Avisos, fmt.Sprintf(
				"fechamento de loop descontínuo (salto retorno/mediana=%.2fx, salto pivô=%.2f px, base_y=%d px)",
				t.FechamentoLoop.RazaoRetorno, t.FechamentoLoop.SaltoPivoRetorno, t.FechamentoLoop.SaltoBaseYRetorno,
			))
		}
	}
}

func checarSpritesheet(img *imagem.RGBA, spec string, pal *imagem.PaletaLab, loop bool) (*RelatorioSheet, error) {
	fw, fh, err := parseWxH(spec)
	if err != nil {
		return nil, fmt.Errorf("--sheet: %w", err)
	}
	if img.W%fw != 0 || img.H%fh != 0 {
		return nil, fmt.Errorf("sheet %dx%d não é múltipla do quadro %dx%d", img.W, img.H, fw, fh)
	}
	var quadros []*imagem.RGBA
	var nomes []string
	idx := 0
	for y := 0; y < img.H; y += fh {
		for x := 0; x < img.W; x += fw {
			quadros = append(quadros, img.Recorte(y, x, y+fh, x+fw))
			nomes = append(nomes, fmt.Sprintf("r%d_c%d", y/fh, x/fw))
			idx++
		}
	}
	return resumirQuadros(quadros, nomes, pal, loop), nil
}

func checarPastaQuadros(pasta string, pal *imagem.PaletaLab, loop bool) (*RelatorioSheet, error) {
	ents, err := os.ReadDir(pasta)
	if err != nil {
		return nil, err
	}
	var arqs []string
	for _, e := range ents {
		if e.IsDir() {
			continue
		}
		ext := strings.ToLower(filepath.Ext(e.Name()))
		if ext == ".png" || ext == ".jpg" || ext == ".jpeg" {
			arqs = append(arqs, e.Name())
		}
	}
	sort.Strings(arqs)
	if len(arqs) == 0 {
		return nil, fmt.Errorf("nenhuma imagem em %s", pasta)
	}
	var quadros []*imagem.RGBA
	for _, nome := range arqs {
		im, err := imagem.Ler(filepath.Join(pasta, nome))
		if err != nil {
			return nil, fmt.Errorf("ler %s: %w", nome, err)
		}
		quadros = append(quadros, im)
	}
	return resumirQuadros(quadros, arqs, pal, loop), nil
}

func resumirQuadros(quadros []*imagem.RGBA, nomes []string, pal *imagem.PaletaLab, loop bool) *RelatorioSheet {
	sh := &RelatorioSheet{
		TotalQuadros:   len(quadros),
		TamanhosIguais: true,
		Quadros:        make([]QuadroInfo, 0, len(quadros)),
	}
	if len(quadros) == 0 {
		return sh
	}
	sh.TamanhoQuadro = [2]int{quadros[0].W, quadros[0].H}
	uniao := map[imagem.Cor]bool{}
	var bases []int
	var alturas []int

	for i, q := range quadros {
		if q.W != sh.TamanhoQuadro[0] || q.H != sh.TamanhoQuadro[1] {
			sh.TamanhosIguais = false
		}
		nOp, alfaP, fora := 0, 0, 0
		var sumX, sumY float64
		coresQ := map[imagem.Cor]bool{}
		for y := 0; y < q.H; y++ {
			for x := 0; x < q.W; x++ {
				p := y*q.W + x
				a := q.Pix[p*4+3]
				if a > 0 && a < 255 {
					alfaP++
				}
				if a > 0 {
					nOp++
					sumX += float64(x)
					sumY += float64(y)
					c := imagem.Cor{q.Pix[p*4], q.Pix[p*4+1], q.Pix[p*4+2]}
					coresQ[c] = true
					uniao[c] = true
					if pal != nil && !pal.Conj[c] {
						fora++
					}
				}
			}
		}
		info := QuadroInfo{
			Indice:      i,
			Nome:        nomes[i],
			Tamanho:     [2]int{q.W, q.H},
			CaixaAlfa:   []int{},
			Opacos:      nOp,
			Cores:       len(coresQ),
			AlfaParcial: alfaP,
			ForaPaleta:  fora,
		}
		if nOp > 0 {
			info.CentroMassa = [2]float64{arred(sumX/float64(nOp), 2), arred(sumY/float64(nOp), 2)}
		}
		if y0, x0, y1, x1, ok := q.CaixaAlfa(); ok {
			info.CaixaAlfa = []int{x0, y0, x1, y1}
			info.Altura = y1 - y0
			info.BaseY = y1
			info.TocaBorda = x0 == 0 || y0 == 0 || x1 == q.W || y1 == q.H
			if info.TocaBorda {
				sh.QuadrosTocaBorda++
			}
			bases = append(bases, y1)
			alturas = append(alturas, y1-y0)
		}
		sh.Quadros = append(sh.Quadros, info)
	}
	sh.CoresUniao = len(uniao)
	if len(bases) > 0 {
		bmin, bmax := bases[0], bases[0]
		for _, v := range bases[1:] {
			bmin = min(bmin, v)
			bmax = max(bmax, v)
		}
		sh.DesvioBaseYMax = bmax - bmin
	}
	if len(alturas) > 0 && alturas[0] > 0 {
		rmin, rmax := 1.0, 1.0
		ref := float64(alturas[0])
		for _, v := range alturas {
			r := float64(v) / ref
			rmin = min(rmin, r)
			rmax = max(rmax, r)
		}
		sh.RazaoAlturaMin = arred(rmin, 3)
		sh.RazaoAlturaMax = arred(rmax, 3)
	}
	sh.Temporal = analisarTemporal(quadros, sh.Quadros, loop)
	return sh
}

// PainelChecagem monta o painel da §8: cor | silhueta preta | escala de cinza (L*), com zoom nearest neighbor.
func PainelChecagem(a *imagem.RGBA, zoom int) *imagem.RGBA {
	if zoom < 1 {
		zoom = 1
	}
	h, w := a.H, a.W
	sil := imagem.Nova(h, w)
	cinza := imagem.Nova(h, w)
	L := imagem.L(a)
	for p := 0; p < h*w; p++ {
		al := a.Pix[p*4+3]
		if al == 0 {
			continue
		}
		sil.Pix[p*4+3] = al
		v := uint8(math.Round(math.Max(0, math.Min(255, L[p]*2.55))))
		cinza.Pix[p*4], cinza.Pix[p*4+1], cinza.Pix[p*4+2], cinza.Pix[p*4+3] = v, v, v, al
	}

	colunas := []*imagem.RGBA{a, sil, cinza}
	sep := 2
	outW := len(colunas)*w + (len(colunas)-1)*sep
	base := imagem.Nova(h, outW)
	for y := 0; y < h; y++ {
		for x := 0; x < outW; x++ {
			p := base.I(y, x)
			base.Pix[p], base.Pix[p+1], base.Pix[p+2], base.Pix[p+3] = 255, 255, 255, 255
		}
	}
	for k, col := range colunas {
		xOff := k * (w + sep)
		for y := 0; y < h; y++ {
			for x := 0; x < w; x++ {
				var fundo uint8 = 235
				if ((y/2)+(x/2))%2 == 0 {
					fundo = 200
				}
				src := col.I(y, x)
				dst := base.I(y, xOff+x)
				al := float64(col.Pix[src+3]) / 255
				for c := 0; c < 3; c++ {
					v := float64(col.Pix[src+c])*al + float64(fundo)*(1-al)
					base.Pix[dst+c] = uint8(math.Round(v))
				}
				base.Pix[dst+3] = 255
			}
		}
	}
	if zoom == 1 {
		return base
	}
	out := imagem.Nova(base.H*zoom, base.W*zoom)
	for y := 0; y < base.H; y++ {
		for x := 0; x < base.W; x++ {
			s := base.I(y, x)
			for dy := 0; dy < zoom; dy++ {
				for dx := 0; dx < zoom; dx++ {
					d := out.I(y*zoom+dy, x*zoom+dx)
					copy(out.Pix[d:d+4], base.Pix[s:s+4])
				}
			}
		}
	}
	return out
}
