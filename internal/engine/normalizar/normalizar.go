// Package normalizar porta tools/normalizar.py para Go (zero dependências Python) e acrescenta os recursos
// usados em produção (leitura de JPEG, --tamanho WxH, --chroma-key, --limpar-furos, --contorno-seletivo e
// paletas .gpl/.hex/.txt/.json/.png).
package normalizar

import (
	"fmt"
	"math"
	"sort"
	"strconv"
	"strings"

	"github.com/leonardo-moraes360/pixel-artist-skill/internal/engine/imagem"
)

// Pedido descreve as opções de normalização.
type Pedido struct {
	Entrada                string   `json:"entrada"`
	Saida                  string   `json:"saida"`
	Paleta                 string   `json:"paleta,omitempty"`                  // arquivo .gpl/.hex/.txt/.json/.png ou lista hex
	Cores                  int      `json:"cores,omitempty"`                   // limite máximo de cores (sem --paleta)
	Limiar                 float64  `json:"limiar,omitempty"`                  // ΔE76 de agrupamento sem --paleta (padrão 6.0)
	Periodo                string   `json:"periodo,omitempty"`                 // "px" ou "px,py"
	Tamanho                string   `json:"tamanho,omitempty"`                 // "WxH" alvo explícito (pula detecção de período)
	ChromaKey              string   `json:"chroma_key,omitempty"`              // ex.: "#ff00ff" para remover fundo a partir das bordas
	ChromaTol              float64  `json:"chroma_tol,omitempty"`              // tolerância ΔE76 do chroma-key (padrão 28.0)
	LimparFuros            bool     `json:"limpar_furos,omitempty"`            // fecha buracos internos de 1 px e pixels órfãos isolados
	ContornoSeletivo       string   `json:"contorno_seletivo,omitempty"`       // cor hex para borda da silhueta no lado da sombra (baixo/direita)
	Compor                 []string `json:"compor,omitempty"`                  // camadas alinhadas compostas sobre a entrada antes de limpar/contornar
	Sheet                  string   `json:"sheet,omitempty"`                   // "WxH" para quantização conjunta de folha em OKLab (e reframe por quadro)
	Enquadrar              bool     `json:"enquadrar,omitempty"`               // ativa expansão de canvas pré-animação em escala 1:1 (nunca reamostra)
	EnquadrarEscala        float64  `json:"enquadrar_escala,omitempty"`        // fator 1.0–3.0 (padrão 1.5)
	EnquadrarAncora        string   `json:"enquadrar_ancora,omitempty"`        // centro | base | esquerda | direita | topo (padrão centro)
	EnquadrarPreenchimento string   `json:"enquadrar_preenchimento,omitempty"` // transparente | solido:#rrggbb | estender-borda (padrão transparente)
	Previa                 string   `json:"previa,omitempty"`                  // opcional: grava prévia ampliada nearest neighbor
}

// RelatorioEnquadramento descreve o enquadramento pré-animação (reframe) aplicado em escala 1:1.
type RelatorioEnquadramento struct {
	Escala        float64 `json:"escala"`
	Ancora        string  `json:"ancora"`
	Preenchimento string  `json:"preenchimento"`
	Origem        [2]int  `json:"origem"`
	Destino       [2]int  `json:"destino"`
	OffsetX       int     `json:"offset_x"`
	OffsetY       int     `json:"offset_y"`
}

// RelatorioSheetNorm resume a quantização conjunta em OKLab de uma spritesheet.
type RelatorioSheetNorm struct {
	Quadro       [2]int `json:"quadro"`
	TotalQuadros int    `json:"total_quadros"`
	CoresAntes   int    `json:"cores_antes"`
	CoresDepois  int    `json:"cores_depois"`
	Espaco       string `json:"espaco"`
}

// Relatorio é o JSON retornado por Normalizar.
type Relatorio struct {
	Entrada          [2]int                  `json:"entrada"`
	Periodo          [2]float64              `json:"periodo"`
	Fase             [2]float64              `json:"fase"`
	Nativo           [2]int                  `json:"nativo"`
	ConfiancaGrade   float64                 `json:"confianca_grade"`
	Cores            int                     `json:"cores"`
	Transparente     bool                    `json:"transparente"`
	ErroReconstrucao float64                 `json:"erro_reconstrucao"`
	CamadasCompostas int                     `json:"camadas_compostas,omitempty"`
	Sheet            *RelatorioSheetNorm     `json:"sheet,omitempty"`
	Enquadramento    *RelatorioEnquadramento `json:"enquadramento,omitempty"`
	Saida            string                  `json:"saida"`
	Previa           string                  `json:"previa,omitempty"`
	Aviso            string                  `json:"aviso,omitempty"`
}

func arred(v float64, casas int) float64 {
	p := math.Pow(10, float64(casas))
	return math.Round(v*p) / p
}

// Normalizar executa o pipeline completo e grava o PNG nativo em q.Saida.
func Normalizar(q Pedido) (*Relatorio, error) {
	if q.Entrada == "" {
		return nil, fmt.Errorf("informe a imagem de entrada")
	}
	if q.Saida == "" {
		return nil, fmt.Errorf("informe o caminho de saída (.png)")
	}
	if q.Limiar <= 0 {
		q.Limiar = 6.0
	}
	if q.ChromaTol <= 0 {
		q.ChromaTol = 28.0
	}

	usarEnquadrar := q.Enquadrar || q.EnquadrarEscala != 0 || q.EnquadrarAncora != "" || q.EnquadrarPreenchimento != ""
	var cfgEnq configEnquadrar
	if usarEnquadrar {
		var err error
		cfgEnq, err = parseEnquadramento(q.EnquadrarEscala, q.EnquadrarAncora, q.EnquadrarPreenchimento)
		if err != nil {
			return nil, fmt.Errorf("enquadrar: %w", err)
		}
	}

	var sheetW, sheetH int
	if q.Sheet != "" {
		var err error
		sheetW, sheetH, err = parseWxH(q.Sheet)
		if err != nil {
			return nil, fmt.Errorf("sheet: %w", err)
		}
	}

	img, err := imagem.Ler(q.Entrada)
	if err != nil {
		return nil, fmt.Errorf("ler %s: %w", q.Entrada, err)
	}
	if q.ChromaKey != "" {
		ck, err := imagem.ParseHex(q.ChromaKey)
		if err != nil {
			return nil, fmt.Errorf("chroma_key: %w", err)
		}
		img = removerChromaKey(img, ck, q.ChromaTol)
	}

	h, w := img.H, img.W
	var celX, celY [][2]float64
	var px, py, fasex, fasey, conf float64

	var out *imagem.RGBA
	nativoDireto := (len(q.Compor) > 0 || usarEnquadrar || q.Sheet != "") && q.Tamanho == "" && q.Periodo == ""
	if nativoDireto {
		px, py, conf = 1.0, 1.0, 1.0
		celX = gradeUniforme(w, w)
		celY = gradeUniforme(h, h)
		out = img.Copia()
	} else {
		if q.Tamanho != "" {
			tw, th, err := parseWxH(q.Tamanho)
			if err != nil {
				return nil, fmt.Errorf("tamanho: %w", err)
			}
			px = float64(w) / float64(tw)
			py = float64(h) / float64(th)
			celX = gradeUniforme(w, tw)
			celY = gradeUniforme(h, th)
			conf = 1.0
		} else {
			var fx, fy float64
			if q.Periodo != "" {
				partes := strings.Split(strings.TrimSpace(q.Periodo), ",")
				v0, err := strconv.ParseFloat(strings.TrimSpace(partes[0]), 64)
				if err != nil || v0 <= 0 {
					return nil, fmt.Errorf("periodo inválido %q", q.Periodo)
				}
				fx = v0
				fy = v0
				if len(partes) > 1 {
					v1, err := strconv.ParseFloat(strings.TrimSpace(partes[1]), 64)
					if err != nil || v1 <= 0 {
						return nil, fmt.Errorf("periodo inválido %q", q.Periodo)
					}
					fy = v1
				}
			}
			pmax := math.Max(float64(min(h, w))/4.0, 2.5)
			var cx, cy float64
			px, fasex, cx = estimarPeriodo(img, 1, 2.0, pmax, fx)
			py, fasey, cy = estimarPeriodo(img, 0, 2.0, pmax, fy)
			conf = math.Min(cx, cy)
			celX = cortes(w, px, fasex)
			celY = cortes(h, py, fasey)
		}

		if len(celX) == 0 || len(celY) == 0 {
			return nil, fmt.Errorf("grade vazia para imagem %dx%d", w, h)
		}

		out = reduzirCelulas(img, celX, celY)
	}

	// Compõe camadas extras (alpha-over) sobre a base antes de quantizar/limpar/contornar a silhueta externa final.
	for _, camPath := range q.Compor {
		cam, err := imagem.Ler(camPath)
		if err != nil {
			return nil, fmt.Errorf("compor %s: %w", camPath, err)
		}
		if !nativoDireto && (cam.W == w && cam.H == h) && (out.W != w || out.H != h) {
			cam = reduzirCelulas(cam, celX, celY)
		}
		if cam.W != out.W || cam.H != out.H {
			return nil, fmt.Errorf("compor %s: tamanho %dx%d difere da base %dx%d", camPath, cam.W, cam.H, out.W, out.H)
		}
		for p := 0; p < out.H*out.W; p++ {
			if cam.Pix[p*4+3] >= 128 {
				copy(out.Pix[p*4:p*4+4], cam.Pix[p*4:p*4+4])
				out.Pix[p*4+3] = 255
			}
		}
	}

	var relSheet *RelatorioSheetNorm
	if q.Sheet != "" {
		if out.W%sheetW != 0 || out.H%sheetH != 0 {
			return nil, fmt.Errorf("sheet %dx%d não é múltipla do quadro %dx%d", out.W, out.H, sheetW, sheetH)
		}
		cores, _, cont := imagem.Unicas(out, func(p int) bool { return out.Pix[p*4+3] >= 128 })
		coresAntes := len(cores)
		var palOK *imagem.PaletaOKLab
		espaco := "oklab"
		if q.Paleta != "" {
			cs, err := imagem.LerPaleta(q.Paleta)
			if err != nil {
				return nil, err
			}
			palOK = imagem.NovaPaletaOKLab(cs)
			espaco = "paleta_oklab"
		} else if len(cores) > 0 {
			// Extrai paleta mestre unificada em OKLab sobre todos os quadros da folha.
			agrup := imagem.QuantizarOKLab(cores, cont, q.Cores, q.Limiar/150.0)
			palOK = imagem.NovaPaletaOKLab(agrup)
		}
		if palOK != nil {
			cache := map[imagem.Cor]imagem.Cor{}
			for p := 0; p < out.H*out.W; p++ {
				if out.Pix[p*4+3] < 128 {
					out.Pix[p*4], out.Pix[p*4+1], out.Pix[p*4+2], out.Pix[p*4+3] = 0, 0, 0, 0
					continue
				}
				c := imagem.Cor{out.Pix[p*4], out.Pix[p*4+1], out.Pix[p*4+2]}
				qCor, ok := cache[c]
				if !ok {
					qCor = palOK.MaisProxima(c)
					cache[c] = qCor
				}
				out.Pix[p*4], out.Pix[p*4+1], out.Pix[p*4+2], out.Pix[p*4+3] = qCor[0], qCor[1], qCor[2], 255
			}
		} else {
			for p := 0; p < out.H*out.W; p++ {
				if out.Pix[p*4+3] < 128 {
					out.Pix[p*4], out.Pix[p*4+1], out.Pix[p*4+2], out.Pix[p*4+3] = 0, 0, 0, 0
				} else {
					out.Pix[p*4+3] = 255
				}
			}
		}
		coresDepois, _, _ := imagem.Unicas(out, func(p int) bool { return out.Pix[p*4+3] > 0 })
		relSheet = &RelatorioSheetNorm{
			Quadro:       [2]int{sheetW, sheetH},
			TotalQuadros: (out.W / sheetW) * (out.H / sheetH),
			CoresAntes:   coresAntes,
			CoresDepois:  len(coresDepois),
			Espaco:       espaco,
		}
	} else {
		// Binariza alfa e quantiza cores opacas.
		var pal *imagem.PaletaLab
		if q.Paleta != "" {
			cs, err := imagem.LerPaleta(q.Paleta)
			if err != nil {
				return nil, err
			}
			pal = imagem.NovaPaletaLab(cs)
		} else if !nativoDireto || q.Cores > 0 {
			cores, _, cont := imagem.Unicas(out, func(p int) bool { return out.Pix[p*4+3] >= 128 })
			if len(cores) > 0 {
				agrup := agruparDeltaE(cores, cont, q.Limiar, q.Cores)
				pal = imagem.NovaPaletaLab(agrup)
			}
		}

		if pal != nil {
			cache := map[imagem.Cor]imagem.Cor{}
			for p := 0; p < out.H*out.W; p++ {
				if out.Pix[p*4+3] < 128 {
					out.Pix[p*4], out.Pix[p*4+1], out.Pix[p*4+2], out.Pix[p*4+3] = 0, 0, 0, 0
					continue
				}
				c := imagem.Cor{out.Pix[p*4], out.Pix[p*4+1], out.Pix[p*4+2]}
				qCor, ok := cache[c]
				if !ok {
					qCor = pal.MaisProxima(c)
					cache[c] = qCor
				}
				out.Pix[p*4], out.Pix[p*4+1], out.Pix[p*4+2], out.Pix[p*4+3] = qCor[0], qCor[1], qCor[2], 255
			}
		} else {
			for p := 0; p < out.H*out.W; p++ {
				if out.Pix[p*4+3] < 128 {
					out.Pix[p*4], out.Pix[p*4+1], out.Pix[p*4+2], out.Pix[p*4+3] = 0, 0, 0, 0
				} else {
					out.Pix[p*4+3] = 255
				}
			}
		}
	}

	if q.LimparFuros {
		if q.Sheet != "" {
			out = aplicarPorQuadro(out, sheetW, sheetH, limparFurosEOrfaos)
		} else {
			out = limparFurosEOrfaos(out)
		}
	}
	if q.ContornoSeletivo != "" {
		cc, err := imagem.ParseHex(q.ContornoSeletivo)
		if err != nil {
			return nil, fmt.Errorf("contorno_seletivo: %w", err)
		}
		if q.Sheet != "" {
			out = aplicarPorQuadro(out, sheetW, sheetH, func(f *imagem.RGBA) *imagem.RGBA {
				return aplicarContornoSeletivo(f, cc)
			})
		} else {
			out = aplicarContornoSeletivo(out, cc)
		}
	}

	erro := erroReconstrucao(img, out, celX, celY)

	var relEnq *RelatorioEnquadramento
	if usarEnquadrar {
		if q.Sheet != "" {
			out, relEnq = enquadrarSheet(out, sheetW, sheetH, cfgEnq)
			if relSheet != nil {
				relSheet.Quadro = relEnq.Destino
			}
		} else {
			out, relEnq = enquadrarImagem(out, cfgEnq)
		}
	}

	if err := out.Gravar(q.Saida); err != nil {
		return nil, fmt.Errorf("gravar %s: %w", q.Saida, err)
	}

	if q.Previa != "" {
		k := max(1, 512/max(out.H, out.W))
		if err := ampliarNearest(out, k).Gravar(q.Previa); err != nil {
			return nil, fmt.Errorf("gravar prévia %s: %w", q.Previa, err)
		}
	}

	coresOut, _, _ := imagem.Unicas(out, func(p int) bool { return out.Pix[p*4+3] > 0 })
	transp := false
	for p := 0; p < out.H*out.W; p++ {
		if out.Pix[p*4+3] == 0 {
			transp = true
			break
		}
	}

	rel := &Relatorio{
		Entrada:          [2]int{w, h},
		Periodo:          [2]float64{arred(px, 3), arred(py, 3)},
		Fase:             [2]float64{arred(fasex, 2), arred(fasey, 2)},
		Nativo:           [2]int{out.W, out.H},
		ConfiancaGrade:   arred(conf, 3),
		Cores:            len(coresOut),
		Transparente:     transp,
		ErroReconstrucao: arred(erro, 2),
		CamadasCompostas: len(q.Compor),
		Sheet:            relSheet,
		Enquadramento:    relEnq,
		Saida:            q.Saida,
		Previa:           q.Previa,
	}
	if q.Tamanho == "" && !nativoDireto {
		if conf < 0.18 {
			rel.Aviso = "sem grade clara: ilustração com filtro ou ruído forte; a saída não é pixel art nativa"
		} else if px < 2.05 && py < 2.05 {
			rel.Aviso = "período ~2 px: a imagem talvez já esteja em escala nativa"
		}
	}
	return rel, nil
}

func parseWxH(s string) (int, int, error) {
	p := strings.Split(strings.ToLower(strings.TrimSpace(s)), "x")
	if len(p) != 2 {
		return 0, 0, fmt.Errorf("esperava WxH em %q", s)
	}
	w, e1 := strconv.Atoi(strings.TrimSpace(p[0]))
	h, e2 := strconv.Atoi(strings.TrimSpace(p[1]))
	if e1 != nil || e2 != nil || w <= 0 || h <= 0 {
		return 0, 0, fmt.Errorf("dimensão inválida %q", s)
	}
	return w, h, nil
}

func gradeUniforme(n, m int) [][2]float64 {
	cel := make([][2]float64, m)
	passo := float64(n) / float64(m)
	for i := 0; i < m; i++ {
		cel[i] = [2]float64{float64(i) * passo, float64(i+1) * passo}
	}
	return cel
}

// removerChromaKey faz flood-fill a partir das bordas removendo pixels próximos à cor chave em CIELAB.
func removerChromaKey(a *imagem.RGBA, chave imagem.Cor, tol float64) *imagem.RGBA {
	b := a.Copia()
	lChave := imagem.Lab(chave)
	tol2 := tol * tol
	h, w := b.H, b.W
	vis := make([]bool, h*w)
	fila := make([]int, 0, 2*(h+w))
	casa := func(p int) bool {
		if b.Pix[p*4+3] == 0 {
			return true
		}
		l := imagem.Lab(imagem.Cor{b.Pix[p*4], b.Pix[p*4+1], b.Pix[p*4+2]})
		return imagem.DeltaE2(l, lChave) <= tol2
	}
	empurrar := func(y, x int) {
		p := y*w + x
		if !vis[p] && casa(p) {
			vis[p] = true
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
		b.Pix[p*4], b.Pix[p*4+1], b.Pix[p*4+2], b.Pix[p*4+3] = 0, 0, 0, 0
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
	return b
}

// energiaBordas calcula a energia de borda entre colunas (eixo=1) ou linhas (eixo=0), igual a normalizar.py:bordas.
func energiaBordas(a *imagem.RGBA, eixo int) []float64 {
	h, w := a.H, a.W
	pre := func(p int) [4]float64 {
		al := float64(a.Pix[p*4+3])
		s := al / 255.0
		return [4]float64{float64(a.Pix[p*4]) * s, float64(a.Pix[p*4+1]) * s, float64(a.Pix[p*4+2]) * s, al}
	}
	if eixo == 1 {
		e := make([]float64, max(0, w-1))
		for y := 0; y < h; y++ {
			ant := pre(y * w)
			for x := 1; x < w; x++ {
				cur := pre(y*w + x)
				e[x-1] += math.Abs(cur[0]-ant[0]) + math.Abs(cur[1]-ant[1]) + math.Abs(cur[2]-ant[2]) + math.Abs(cur[3]-ant[3])
				ant = cur
			}
		}
		return e
	}
	e := make([]float64, max(0, h-1))
	for y := 1; y < h; y++ {
		var soma float64
		for x := 0; x < w; x++ {
			c0 := pre((y-1)*w + x)
			c1 := pre(y*w + x)
			soma += math.Abs(c1[0]-c0[0]) + math.Abs(c1[1]-c0[1]) + math.Abs(c1[2]-c0[2]) + math.Abs(c1[3]-c0[3])
		}
		e[y-1] = soma
	}
	return e
}

func candidatosPeriodo(e []float64, n int, pmin, pmax float64) (ps, sc, fs []float64) {
	p := pmin
	for p <= pmax {
		ps = append(ps, p)
		p += math.Max(p*p/(8.0*float64(n)), 0.0005)
	}
	total := 0.0
	for _, v := range e {
		total += v
	}
	if total == 0 {
		total = 1.0
	}
	sc = make([]float64, len(ps))
	fs = make([]float64, len(ps))
	for i, per := range ps {
		var re, im float64
		k := 2 * math.Pi / per
		for j, ev := range e {
			ang := k * float64(j+1)
			s, c := math.Sincos(ang)
			re += ev * c
			im += ev * s
		}
		sc[i] = math.Hypot(re, im) / total
		ang := math.Atan2(im, re)
		f := math.Mod(ang/(2*math.Pi)*per, per)
		if f < 0 {
			f += per
		}
		fs[i] = f
	}
	return ps, sc, fs
}

func cortes(n int, p, fase float64) [][2]float64 {
	k0 := int(math.Floor((0 - fase) / p))
	k1 := int(math.Ceil((float64(n) - fase) / p))
	var cel [][2]float64
	for k := k0; k < k1; k++ {
		a := fase + p*float64(k)
		b := fase + p*float64(k+1)
		if math.Min(b, float64(n))-math.Max(a, 0) >= 0.5*p {
			cel = append(cel, [2]float64{a, b})
		}
	}
	return cel
}

func miolo(a, b float64, n int) (int, int) {
	m := 0.25 * (b - a)
	i0 := max(0, int(math.Ceil(a+m-0.5)))
	i1 := min(n, int(math.Floor(b-m-0.5))+1)
	if i1 <= i0 {
		c := int(math.Floor((a + b) / 2))
		c = max(0, min(n-1, c))
		return c, c + 1
	}
	return i0, i1
}

func mediana(vals []float64) float64 {
	sort.Float64s(vals)
	n := len(vals)
	if n == 0 {
		return 0
	}
	if n%2 == 1 {
		return vals[n/2]
	}
	return 0.5 * (vals[n/2-1] + vals[n/2])
}

func celulaDe(n int, cel [][2]float64) []int {
	out := make([]int, n)
	for i := 0; i < n; i++ {
		pos := float64(i) + 0.5
		melhor, dm := 0, math.Inf(1)
		for j, c := range cel {
			d := math.Abs(pos - 0.5*(c[0]+c[1]))
			if d < dm {
				melhor, dm = j, d
			}
		}
		out[i] = melhor
	}
	return out
}

func erroEixo(a *imagem.RGBA, eixo int, p, fase float64) float64 {
	h, w := a.H, a.W
	n := h
	if eixo == 1 {
		n = w
	}
	cel := cortes(n, p, fase)
	if len(cel) < 2 {
		return math.Inf(1)
	}
	// Reduz ao longo de um único eixo pela mediana do miolo e mede L1 contra a entrada.
	mapa := celulaDe(n, cel)
	buf := make([]float64, 0, 32)
	var soma float64
	if eixo == 1 {
		red := make([]float64, h*len(cel)*4)
		for j, c := range cel {
			x0, x1 := miolo(c[0], c[1], w)
			for y := 0; y < h; y++ {
				for ch := 0; ch < 4; ch++ {
					buf = buf[:0]
					for x := x0; x < x1; x++ {
						buf = append(buf, float64(a.Pix[(y*w+x)*4+ch]))
					}
					red[(y*len(cel)+j)*4+ch] = mediana(buf)
				}
			}
		}
		for y := 0; y < h; y++ {
			for x := 0; x < w; x++ {
				j := mapa[x]
				for ch := 0; ch < 4; ch++ {
					soma += math.Abs(red[(y*len(cel)+j)*4+ch] - float64(a.Pix[(y*w+x)*4+ch]))
				}
			}
		}
	} else {
		red := make([]float64, len(cel)*w*4)
		for j, c := range cel {
			y0, y1 := miolo(c[0], c[1], h)
			for x := 0; x < w; x++ {
				for ch := 0; ch < 4; ch++ {
					buf = buf[:0]
					for y := y0; y < y1; y++ {
						buf = append(buf, float64(a.Pix[(y*w+x)*4+ch]))
					}
					red[(j*w+x)*4+ch] = mediana(buf)
				}
			}
		}
		for y := 0; y < h; y++ {
			j := mapa[y]
			for x := 0; x < w; x++ {
				for ch := 0; ch < 4; ch++ {
					soma += math.Abs(red[(j*w+x)*4+ch] - float64(a.Pix[(y*w+x)*4+ch]))
				}
			}
		}
	}
	return soma / float64(h*w*4)
}

func estimarPeriodo(a *imagem.RGBA, eixo int, pmin, pmax, forcado float64) (float64, float64, float64) {
	n := a.H
	if eixo == 1 {
		n = a.W
	}
	e := energiaBordas(a, eixo)
	if forcado > 0 {
		_, sc, fs := candidatosPeriodo(e, n, forcado, forcado)
		return forcado, fs[0], sc[0]
	}
	ps, sc, fs := candidatosPeriodo(e, n, pmin, pmax)
	if len(ps) == 0 {
		return 1, 0, 0
	}
	scMax := 0.0
	idxMax := 0
	for i, v := range sc {
		if v > scMax {
			scMax = v
			idxMax = i
		}
	}
	var ordem []int
	for i := 1; i < len(sc)-1; i++ {
		if sc[i] >= sc[i-1] && sc[i] >= sc[i+1] && sc[i] >= 0.5*scMax {
			ordem = append(ordem, i)
		}
	}
	sort.Slice(ordem, func(i, j int) bool { return sc[ordem[i]] > sc[ordem[j]] })
	if len(ordem) > 12 {
		ordem = ordem[:12]
	}
	if len(ordem) == 0 {
		ordem = []int{idxMax}
	}
	erros := make(map[int]float64, len(ordem))
	emin := math.Inf(1)
	for _, i := range ordem {
		er := erroEixo(a, eixo, ps[i], fs[i])
		erros[i] = er
		if er < emin {
			emin = er
		}
	}
	melhor := ordem[0]
	for _, i := range ordem {
		if erros[i] <= emin*1.15+1.0 {
			if erros[melhor] > emin*1.15+1.0 || ps[i] > ps[melhor] {
				melhor = i
			}
		}
	}
	return ps[melhor], fs[melhor], sc[melhor]
}

// reduzirCelulas reduz cada célula (celY x celX) à mediana do miolo de cada canal RGBA.
func reduzirCelulas(a *imagem.RGBA, celX, celY [][2]float64) *imagem.RGBA {
	out := imagem.Nova(len(celY), len(celX))
	buf := make([]float64, 0, 64)
	for cy, ry := range celY {
		y0, y1 := miolo(ry[0], ry[1], a.H)
		for cx, rx := range celX {
			x0, x1 := miolo(rx[0], rx[1], a.W)
			dst := out.I(cy, cx)
			for ch := 0; ch < 4; ch++ {
				buf = buf[:0]
				for y := y0; y < y1; y++ {
					for x := x0; x < x1; x++ {
						buf = append(buf, float64(a.Pix[(y*a.W+x)*4+ch]))
					}
				}
				v := math.Round(mediana(buf))
				if v < 0 {
					v = 0
				} else if v > 255 {
					v = 255
				}
				out.Pix[dst+ch] = uint8(v)
			}
		}
	}
	return out
}

func erroReconstrucao(orig, out *imagem.RGBA, celX, celY [][2]float64) float64 {
	mx := celulaDe(orig.W, celX)
	my := celulaDe(orig.H, celY)
	var soma float64
	for y := 0; y < orig.H; y++ {
		oy := my[y]
		for x := 0; x < orig.W; x++ {
			ox := mx[x]
			p1 := orig.I(y, x)
			p2 := out.I(oy, ox)
			for ch := 0; ch < 4; ch++ {
				soma += math.Abs(float64(out.Pix[p2+ch]) - float64(orig.Pix[p1+ch]))
			}
		}
	}
	return soma / float64(orig.H*orig.W*4)
}

// agruparDeltaE agrupa cores em ordem de frequência (distância < limiar ΔE76); se maxCores > 0, aumenta o limiar
// até caber em maxCores.
func agruparDeltaE(cores []imagem.Cor, pesos []int, limiar float64, maxCores int) []imagem.Cor {
	ordem := make([]int, len(cores))
	for i := range ordem {
		ordem[i] = i
	}
	sort.SliceStable(ordem, func(i, j int) bool { return pesos[ordem[i]] > pesos[ordem[j]] })
	labs := make([][3]float64, len(cores))
	for i, c := range cores {
		labs[i] = imagem.Lab(c)
	}

	agrupar := func(lim float64) []imagem.Cor {
		lim2 := lim * lim
		var centros []int
		for _, idx := range ordem {
			perto := false
			for _, ci := range centros {
				if imagem.DeltaE2(labs[ci], labs[idx]) < lim2 {
					perto = true
					break
				}
			}
			if !perto {
				centros = append(centros, idx)
			}
		}
		out := make([]imagem.Cor, len(centros))
		for i, ci := range centros {
			out[i] = cores[ci]
		}
		return out
	}

	pal := agrupar(limiar)
	if maxCores > 0 && len(pal) > maxCores {
		// Busca limiar mínimo que caiba em maxCores (preservando sempre cores reais da imagem).
		lo, hi := limiar, 150.0
		for it := 0; it < 16; it++ {
			mid := 0.5 * (lo + hi)
			cand := agrupar(mid)
			if len(cand) <= maxCores {
				pal = cand
				hi = mid
			} else {
				lo = mid
			}
		}
		if len(pal) > maxCores {
			pal = pal[:maxCores]
		}
	}
	return pal
}

// limparFurosEOrfaos fecha buracos transparentes de 1 px (4 vizinhos opacos) e remove pixels opacos isolados (0 vizinhos opacos).
func limparFurosEOrfaos(a *imagem.RGBA) *imagem.RGBA {
	b := a.Copia()
	h, w := a.H, a.W
	for y := 1; y < h-1; y++ {
		for x := 1; x < w-1; x++ {
			p := b.I(y, x)
			viz := [4]int{a.I(y-1, x), a.I(y+1, x), a.I(y, x-1), a.I(y, x+1)}
			nOp := 0
			for _, q := range viz {
				if a.Pix[q+3] > 0 {
					nOp++
				}
			}
			if a.Pix[p+3] == 0 && nOp == 4 {
				// Fecha buraco de 1 px com a cor do vizinho mais próximo (norte).
				copy(b.Pix[p:p+4], a.Pix[viz[0]:viz[0]+4])
			} else if a.Pix[p+3] > 0 && nOp == 0 {
				// Remove pixel solto sem nenhum vizinho cardinal opaco.
				b.Pix[p], b.Pix[p+1], b.Pix[p+2], b.Pix[p+3] = 0, 0, 0, 0
			}
		}
	}
	return b
}

// aplicarContornoSeletivo colore os pixels de borda voltados para a sombra (luz alto-esquerda: borda direita ou inferior).
func aplicarContornoSeletivo(a *imagem.RGBA, cor imagem.Cor) *imagem.RGBA {
	b := a.Copia()
	h, w := a.H, a.W
	transp := func(y, x int) bool {
		if y < 0 || y >= h || x < 0 || x >= w {
			return true
		}
		return a.Alfa(y, x) == 0
	}
	for y := 0; y < h; y++ {
		for x := 0; x < w; x++ {
			if a.Alfa(y, x) == 0 {
				continue
			}
			if transp(y+1, x) || transp(y, x+1) {
				p := b.I(y, x)
				b.Pix[p], b.Pix[p+1], b.Pix[p+2] = cor[0], cor[1], cor[2]
			}
		}
	}
	return b
}

func ampliarNearest(a *imagem.RGBA, k int) *imagem.RGBA {
	if k <= 1 {
		return a.Copia()
	}
	out := imagem.Nova(a.H*k, a.W*k)
	for y := 0; y < a.H; y++ {
		for x := 0; x < a.W; x++ {
			s := a.I(y, x)
			for dy := 0; dy < k; dy++ {
				for dx := 0; dx < k; dx++ {
					d := out.I(y*k+dy, x*k+dx)
					copy(out.Pix[d:d+4], a.Pix[s:s+4])
				}
			}
		}
	}
	return out
}
