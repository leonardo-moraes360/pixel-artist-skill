// Package gerador é o port da inferência do gerador condicionado do pixely: a partir de um sprite, gera outra direção
// ou o próximo quadro com o DiT (ONNX), por Euler, em escala nativa, com alfa binário e só cores da paleta da origem.
//
// Dois formatos de modelo, pelo meta.json do pacote:
//   - paleta (g04 em diante): o modelo recebe a paleta da origem (`pal`, `pm`) e devolve, além do x0, logits por pixel
//     sobre transparente + cores da paleta; no último passo, argmax. Referência Python: treino/pixely/gerador/onnx_ref.py.
//   - RGB (g02): o x0 final é encaixado na paleta da origem pela menor distância (ParaRGBA).
package gerador

import (
	"fmt"
	"math"
	"math/rand/v2"
	"slices"

	"github.com/leonardo-moraes360/pixel-artist-skill/internal/engine/imagem"
	"github.com/leonardo-moraes360/pixel-artist-skill/internal/engine/ort"
	"github.com/leonardo-moraes360/pixel-artist-skill/internal/models"
)

// Direções e tarefas, na ordem dos embeddings do modelo.
var (
	Direcoes  = []string{"costas", "esquerda", "frente", "direita"}
	Direcoes8 = []string{
		"costas", "esquerda", "frente", "direita",
		"costas_direita", "frente_direita", "frente_esquerda", "costas_esquerda",
	}
	Tarefas          = []string{"direcao", "proximo_quadro"}
	TarefasKeyframes = []string{"direcao", "proximo_quadro", "interpolar_keyframes"}
)

// DirecaoOposta devolve a direção espelhada na horizontal (lateral ou diagonal) quando houver simetria.
func DirecaoOposta(dir string) (string, bool) {
	switch dir {
	case "esquerda":
		return "direita", true
	case "direita":
		return "esquerda", true
	case "costas_direita":
		return "costas_esquerda", true
	case "costas_esquerda":
		return "costas_direita", true
	case "frente_direita":
		return "frente_esquerda", true
	case "frente_esquerda":
		return "frente_direita", true
	default:
		return "", false
	}
}

// Lado é o lado padrão do canvas do gerador (v1: 64). Modelos v2 usam g.Lado() lido do meta.json (96 ou 128).
const Lado = 64

// PassosPadrao: 8 passos dão o mesmo acerto que 32, 4x mais rápido (docs/resultados/integracao.md).
const PassosPadrao = 8

// KMax é o maior número de cores da paleta da origem que o modelo de paleta recebe (as de código RGB maior ficam de
// fora, como em treino/pixely/gerador/modelo_paleta.py).
const KMax = 256

// Opcoes configura o carregamento de um modelo ONNX do gerador (valores zero mantêm o padrão 64x64, 4 direções).
type Opcoes struct {
	Paleta    bool
	CFG       bool
	CFGPadrao float32
	Lado      int
	NDirs     int
	Keyframes bool
}

// Gerador roda o DiT.
type Gerador struct {
	s            *ort.Sessao
	paleta       bool
	cfgSuportado bool
	cfgPadrao    float32
	lado         int
	nDirs        int
	keyframes    bool
}

// Lado devolve o lado do canvas quadrado do modelo carregado (64, 96 ou 128).
func (g *Gerador) Lado() int {
	if g == nil || g.lado <= 0 {
		return Lado
	}
	return g.lado
}

// NDirs devolve o número de direções suportadas pelo modelo (4 ou 8).
func (g *Gerador) NDirs() int {
	if g == nil || g.nDirs <= 0 {
		return len(Direcoes)
	}
	return g.nDirs
}

// Direcoes devolve as direções aceitas pelo modelo carregado (4 cardeais ou 8 com diagonais).
func (g *Gerador) Direcoes() []string {
	if g.NDirs() >= len(Direcoes8) {
		return Direcoes8
	}
	return Direcoes
}

// SuportaKeyframes indica se o modelo foi exportado com interpolação entre dois keyframes (`src2`, `pos`).
func (g *Gerador) SuportaKeyframes() bool {
	return g != nil && g.keyframes
}

// Novo carrega o modelo embutido.
func Novo() (*Gerador, error) {
	b, err := models.ONNX(models.Gerador)
	if err != nil {
		return nil, err
	}
	m, err := models.Metadados()
	if err != nil {
		return nil, err
	}
	return NovoComOpcoes(b, Opcoes{
		Paleta:    m.Gerador.Paleta,
		CFG:       m.Gerador.CFG,
		CFGPadrao: m.Gerador.CFGPadrao,
		Lado:      m.Gerador.Lado,
		NDirs:     m.Gerador.NDirs,
		Keyframes: m.Gerador.Keyframes,
	})
}

// NovoDeBytes carrega um modelo ONNX do gerador direto da memória (padrão 64x64, 4 direções).
func NovoDeBytes(b []byte, paleta, cfgSuportado bool, cfgPadrao float32) (*Gerador, error) {
	return NovoComOpcoes(b, Opcoes{
		Paleta:    paleta,
		CFG:       cfgSuportado,
		CFGPadrao: cfgPadrao,
	})
}

// NovoComOpcoes carrega um modelo ONNX do gerador com suporte explícito a Lado (64/96/128), 4/8 direções e keyframes.
func NovoComOpcoes(b []byte, op Opcoes) (*Gerador, error) {
	lado := op.Lado
	if lado <= 0 {
		lado = Lado
	}
	nDirs := op.NDirs
	if nDirs <= 0 {
		nDirs = len(Direcoes)
	}
	var ents []string
	if op.Keyframes {
		ents = []string{"xt", "src", "src2", "t", "pos", "ds", "dt", "ta"}
	} else {
		ents = []string{"xt", "src", "t", "ds", "dt", "ta"}
	}
	saidas := []string{"x0"}
	if op.Paleta {
		ents, saidas = append(ents, "pal", "pm"), []string{"x0", "logits"}
		if op.CFG {
			ents = append(ents, "dc")
		}
	}
	s, err := ort.NovaSessao(b, ents, saidas)
	if err != nil {
		return nil, fmt.Errorf("gerador: %w", err)
	}
	cfgPadrao := op.CFGPadrao
	if cfgPadrao <= 0 {
		cfgPadrao = 1.0
	}
	return &Gerador{
		s:            s,
		paleta:       op.Paleta,
		cfgSuportado: op.CFG,
		cfgPadrao:    cfgPadrao,
		lado:         lado,
		nDirs:        nDirs,
		keyframes:    op.Keyframes,
	}, nil
}

// Paleta devolve os códigos RGB (r<<16 | g<<8 | b) únicos dos pixels opacos, em ordem crescente, no máximo KMax.
func Paleta(a *imagem.RGBA) []int32 {
	return PaletaUniao(a)
}

// PaletaUniao devolve os códigos RGB únicos da união de um ou mais sprites, em ordem crescente, no máximo KMax.
func PaletaUniao(imgs ...*imagem.RGBA) []int32 {
	vistos := map[int32]bool{}
	for _, a := range imgs {
		if a == nil {
			continue
		}
		for p := 0; p < a.H*a.W; p++ {
			if a.Pix[p*4+3] > 0 {
				vistos[int32(a.Pix[p*4])<<16|int32(a.Pix[p*4+1])<<8|int32(a.Pix[p*4+2])] = true
			}
		}
	}
	cod := make([]int32, 0, len(vistos))
	for c := range vistos {
		cod = append(cod, c)
	}
	slices.Sort(cod)
	if len(cod) > KMax {
		cod = cod[:KMax]
	}
	return cod
}

// entradasPaleta: `pal` (1, K, 3) em [-1, 1] e `pm` (1, K) com 1 em todas as cores.
func entradasPaleta(cod []int32) (pal, pm []float32) {
	pal = make([]float32, 3*len(cod))
	pm = make([]float32, len(cod))
	for k, c := range cod {
		for j, v := range [3]int32{(c >> 16) & 255, (c >> 8) & 255, c & 255} {
			pal[3*k+j] = float32(v)/255*2 - 1 // como o numpy: uint8 -> float32 / 255 * 2 - 1
		}
		pm[k] = 1
	}
	return pal, pm
}

// DeLogits escolhe, por pixel, a classe de maior logit (0 = transparente, k >= 1 = cor k-1 da paleta). Em empate,
// fica a primeira classe, como o argmax do numpy.
func DeLogits(logits []float32, cod []int32, lado int) *imagem.RGBA {
	n := lado * lado
	out := imagem.Nova(lado, lado)
	for p := 0; p < n; p++ {
		melhor := 0
		for k := 1; k <= len(cod); k++ {
			if logits[k*n+p] > logits[melhor*n+p] {
				melhor = k
			}
		}
		if melhor == 0 {
			continue
		}
		c := cod[melhor-1]
		out.Pix[p*4], out.Pix[p*4+1], out.Pix[p*4+2], out.Pix[p*4+3] = uint8(c>>16), uint8(c>>8), uint8(c), 255
	}
	return out
}

func indice(lista []string, v string) (int64, error) {
	for i, x := range lista {
		if x == v {
			return int64(i), nil
		}
	}
	return 0, fmt.Errorf("%q inválido (use %v)", v, lista)
}

// Posicao guarda como Preparar levou o sprite ao canvas, para Restaurar devolver a saída no lugar da entrada.
type Posicao struct {
	H, W   int // tamanho da entrada
	Escala int // escala inteira desfeita (1 se não havia)
	Y0, X0 int // origem do recorte pela caixa do alfa, em escala nativa
	YB, XB int // onde o recorte entrou no canvas Lado x Lado
	Altura int // altura da silhueta em escala nativa
}

// Preparar binariza o alfa em 128, desfaz a escala inteira ANTES do recorte e põe o sprite num canvas 64x64 com os
// pés na base (y0 = 62 - H) e x centralizado.
func Preparar(a *imagem.RGBA) (*imagem.RGBA, error) {
	c, _, err := PrepararPosicaoLado(a, Lado)
	return c, err
}

// PrepararLado é o Preparar com lado configurável (64, 96 ou 128).
func PrepararLado(a *imagem.RGBA, lado int) (*imagem.RGBA, error) {
	c, _, err := PrepararPosicaoLado(a, lado)
	return c, err
}

// PrepararPosicao é o Preparar que também devolve a Posicao do sprite no canvas padrão (64x64).
func PrepararPosicao(a *imagem.RGBA) (*imagem.RGBA, Posicao, error) {
	return PrepararPosicaoLado(a, Lado)
}

// PrepararPosicaoLado binariza o alfa em 128, desfaz a escala inteira e põe o sprite num canvas lado x lado com os
// pés na base (y0 = lado - 2 - H) e x centralizado.
func PrepararPosicaoLado(a *imagem.RGBA, lado int) (*imagem.RGBA, Posicao, error) {
	if lado <= 0 {
		lado = Lado
	}
	pos := Posicao{H: a.H, W: a.W, Escala: 1}
	a = a.Copia()
	for p := 0; p < a.H*a.W; p++ {
		if a.Pix[p*4+3] < 128 {
			a.Pix[p*4], a.Pix[p*4+1], a.Pix[p*4+2], a.Pix[p*4+3] = 0, 0, 0, 0
		} else {
			a.Pix[p*4+3] = 255
		}
	}
	if k := imagem.NativeScale(a); k > 1 {
		a = a.Passo(k)
		pos.Escala = k
	}
	y0, x0, y1, x1, ok := a.CaixaAlfa()
	if !ok {
		return nil, pos, imagem.ErrVazia
	}
	a = a.Recorte(y0, x0, y1, x1)
	if a.H > lado || a.W > lado {
		return nil, pos, fmt.Errorf("sprite %dx%d maior que %dx%d em escala nativa: o gerador só trabalha em %dx%d "+
			"(reduzir pixel art para caber perde contorno e detalhe; veja o README)", a.W, a.H, lado, lado, lado, lado)
	}
	c := imagem.Nova(lado, lado)
	yb := 0
	if a.H <= lado-2 {
		yb = lado - 2 - a.H
	}
	xb := (lado - a.W) / 2
	for y := 0; y < a.H; y++ {
		copy(c.Pix[c.I(yb+y, xb):c.I(yb+y, xb+a.W-1)+4], a.Pix[a.I(y, 0):a.I(y, a.W-1)+4])
	}
	pos.Y0, pos.X0, pos.YB, pos.XB, pos.Altura = y0, x0, yb, xb, a.H
	return c, pos, nil
}

// Restaurar põe a saída (canvas Lado x Lado) no tamanho, na escala e na posição da entrada: o pixel que estava em
// (YB, XB) no canvas volta para a origem do recorte da entrada, então os pés ficam na mesma linha. Devolve também
// quantos pixels (em escala nativa) caíram fora do quadro da entrada e foram descartados.
func Restaurar(c *imagem.RGBA, p Posicao) (*imagem.RGBA, int) {
	k := max(p.Escala, 1)
	out := imagem.Nova(p.H, p.W)
	fora := 0
	for y := 0; y < c.H; y++ {
		for x := 0; x < c.W; x++ {
			if c.Pix[c.I(y, x)+3] == 0 {
				continue
			}
			ny, nx := y-p.YB+p.Y0, x-p.XB+p.X0
			if ny < 0 || nx < 0 || (ny+1)*k > p.H || (nx+1)*k > p.W {
				fora++
				continue
			}
			for dy := 0; dy < k; dy++ {
				for dx := 0; dx < k; dx++ {
					copy(out.Pix[out.I(ny*k+dy, nx*k+dx):out.I(ny*k+dy, nx*k+dx)+4], c.Pix[c.I(y, x):c.I(y, x)+4])
				}
			}
		}
	}
	return out, fora
}

// paraArray: RGB pré-multiplicado em [-1, 1], alfa como 2a - 1 (gerador/inferencia.py:para_array).
func paraArray(a *imagem.RGBA) []float32 {
	n := a.H * a.W
	out := make([]float32, 4*n)
	for p := 0; p < n; p++ {
		al := float32(a.Pix[p*4+3]) / 255
		for c := 0; c < 3; c++ {
			out[c*n+p] = (float32(a.Pix[p*4+c])/255*2 - 1) * al
		}
		out[3*n+p] = al*2 - 1
	}
	return out
}

// ParaRGBA converte a saída (4, H, W) em RGBA com alfa binário e cores da paleta do sprite de origem.
func ParaRGBA(x []float32, src *imagem.RGBA) *imagem.RGBA {
	n := src.H * src.W
	out := imagem.Nova(src.H, src.W)
	pal, _, _ := imagem.Unicas(src, func(p int) bool { return src.Pix[p*4+3] > 0 })
	for p := 0; p < n; p++ {
		if x[3*n+p] <= 0 {
			continue
		}
		out.Pix[p*4+3] = 255
		if len(pal) == 0 {
			continue
		}
		var rgb [3]float64
		for c := 0; c < 3; c++ { // em float32, como o numpy: clip((x + 1) / 2, 0, 1) * 255
			v := (x[c*n+p] + 1) / 2
			v = min(max(v, 0), 1)
			rgb[c] = float64(v * 255)
		}
		melhor, dm := 0, math.Inf(1)
		for k, c := range pal {
			d0, d1, d2 := rgb[0]-float64(c[0]), rgb[1]-float64(c[1]), rgb[2]-float64(c[2])
			if d := d0*d0 + d1*d1 + d2*d2; d < dm {
				melhor, dm = k, d
			}
		}
		copy(out.Pix[p*4:p*4+3], pal[melhor][:])
	}
	return out
}

// Ruido gera o ruído inicial (normal padrão) com semente para o canvas padrão (64x64).
func Ruido(semente uint64) []float32 {
	return RuidoLado(semente, Lado)
}

// RuidoLado gera o ruído inicial (normal padrão) com semente para um canvas lado x lado.
func RuidoLado(semente uint64, lado int) []float32 {
	if lado <= 0 {
		lado = Lado
	}
	r := rand.New(rand.NewPCG(semente, 0x9e3779b97f4a7c15))
	x := make([]float32, 4*lado*lado)
	for i := range x {
		x[i] = float32(r.NormFloat64())
	}
	return x
}

// Gerar aplica o DiT por Euler a partir do ruído e devolve o sprite (recortado pela caixa do alfa).
func (g *Gerador) Gerar(src *imagem.RGBA, de, para, tarefa string, passos int, ruido []float32) (*imagem.RGBA, error) {
	res, err := g.GerarCanvas(src, de, para, tarefa, passos, ruido)
	if err != nil {
		return nil, err
	}
	if y0, x0, y1, x1, ok := res.CaixaAlfa(); ok {
		res = res.Recorte(y0, x0, y1, x1)
	}
	return res, nil
}

// GerarCanvas é o Gerar sem o recorte: devolve o canvas g.Lado() x g.Lado(), na mesma posição da origem preparada.
func (g *Gerador) GerarCanvas(src *imagem.RGBA, de, para, tarefa string, passos int, ruido []float32) (*imagem.RGBA, error) {
	return g.GerarCanvasCFG(src, de, para, tarefa, passos, 0, ruido)
}

// GerarCanvasCFG é o GerarCanvas com escala explícita de CFG (<= 0 usa o padrão do modelo; 1.0 desliga CFG).
func (g *Gerador) GerarCanvasCFG(src *imagem.RGBA, de, para, tarefa string, passos int, cfg float32, ruido []float32) (*imagem.RGBA, error) {
	ds, err := indice(g.Direcoes(), de)
	if err != nil {
		return nil, err
	}
	dt, err := indice(g.Direcoes(), para)
	if err != nil {
		return nil, err
	}
	ta, err := indice(Tarefas, tarefa)
	if err != nil {
		return nil, err
	}
	return g.gerarCanvasInterno(src, nil, ds, dt, ta, 0, passos, cfg, ruido)
}

// InterpolarKeyframesCanvasCFG gera um quadro intermediário em posKF ∈ (0, 1) ancorado em srcIni (t=0) e srcFim (t=1).
func (g *Gerador) InterpolarKeyframesCanvasCFG(srcIni, srcFim *imagem.RGBA, dir string, posKF float32, passos int, cfg float32, ruido []float32) (*imagem.RGBA, error) {
	if !g.keyframes {
		return nil, fmt.Errorf("gerador: o modelo carregado não suporta interpolar_keyframes")
	}
	if posKF <= 0 || posKF >= 1 {
		return nil, fmt.Errorf("gerador: pos_kf=%.3f fora de (0, 1)", posKF)
	}
	ds, err := indice(g.Direcoes(), dir)
	if err != nil {
		return nil, err
	}
	return g.gerarCanvasInterno(srcIni, srcFim, ds, ds, 2, posKF, passos, cfg, ruido)
}

func (g *Gerador) gerarCanvasInterno(src, src2 *imagem.RGBA, ds, dt, ta int64, posKF float32, passos int, cfg float32, ruido []float32) (*imagem.RGBA, error) {
	lado := g.Lado()
	if src == nil || src.H != lado || src.W != lado {
		return nil, fmt.Errorf("gerador: canvas de entrada precisa ser %dx%d", lado, lado)
	}
	if src2 != nil && (src2.H != lado || src2.W != lado) {
		return nil, fmt.Errorf("gerador: canvas do keyframe final precisa ser %dx%d", lado, lado)
	}
	if len(ruido) != 4*lado*lado {
		return nil, fmt.Errorf("gerador: ruído tem %d floats, esperado %d (%dx%d)", len(ruido), 4*lado*lado, lado, lado)
	}
	if passos <= 0 {
		passos = PassosPadrao
	}
	if cfg <= 0 {
		if g.cfgSuportado {
			cfg = g.cfgPadrao
		} else {
			cfg = 1.0
		}
	}
	usarCFG := g.cfgSuportado && cfg != 1.0

	s := paraArray(src)
	var sFim []float32
	if g.keyframes {
		if src2 != nil {
			sFim = paraArray(src2)
		} else {
			sFim = paraArray(imagem.Nova(lado, lado))
		}
	}
	x := append([]float32(nil), ruido...)
	l64 := int64(lado)
	forma := []int64{1, 4, l64, l64}
	um := []int64{1}
	ts := make([]float32, passos+1)
	for i := range ts {
		ts[i] = float32(1 - float64(i)/float64(passos)) // np.linspace(1, 0, passos+1, dtype=float32)
	}
	var cod []int32
	var pal, pm []float32
	var extra []ort.Entrada
	if g.paleta {
		if src2 != nil {
			cod = PaletaUniao(src, src2)
		} else {
			cod = Paleta(src)
		}
		if len(cod) == 0 {
			return nil, imagem.ErrVazia
		}
		pal, pm = entradasPaleta(cod)
		extra = []ort.Entrada{{F32: pal, Forma: []int64{1, int64(len(cod)), 3}}, {F32: pm, Forma: []int64{1, int64(len(cod))}}}
		if g.cfgSuportado && !usarCFG {
			extra = append(extra, ort.Entrada{F32: []float32{0}, Forma: um})
		}
	}
	// Pré-aloca tensores duplicados para lote B=2 quando CFG está ligado (0 = condicional, 1 = incondicional).
	var x2, s2, sFim2, pal2, pm2 []float32
	var forma2, dois []int64
	if usarCFG {
		x2 = make([]float32, 2*len(x))
		s2 = append(append([]float32(nil), s...), s...)
		if g.keyframes {
			sFim2 = append(append([]float32(nil), sFim...), sFim...)
		}
		pal2 = append(append([]float32(nil), pal...), pal...)
		pm2 = append(append([]float32(nil), pm...), pm...)
		forma2 = []int64{2, 4, l64, l64}
		dois = []int64{2}
	}
	var logits []float32
	for i := 0; i < passos; i++ {
		t, tn := ts[i], ts[i+1]
		var x0 []float32
		if usarCFG {
			copy(x2[:len(x)], x)
			copy(x2[len(x):], x)
			var ents []ort.Entrada
			if g.keyframes {
				ents = []ort.Entrada{
					{F32: x2, Forma: forma2}, {F32: s2, Forma: forma2}, {F32: sFim2, Forma: forma2},
					{F32: []float32{t, t}, Forma: dois}, {F32: []float32{posKF, posKF}, Forma: dois},
					{I64: []int64{ds, ds}, Forma: dois}, {I64: []int64{dt, dt}, Forma: dois}, {I64: []int64{ta, ta}, Forma: dois},
					{F32: pal2, Forma: []int64{2, int64(len(cod)), 3}},
					{F32: pm2, Forma: []int64{2, int64(len(cod))}},
					{F32: []float32{0, 1}, Forma: dois},
				}
			} else {
				ents = []ort.Entrada{
					{F32: x2, Forma: forma2}, {F32: s2, Forma: forma2},
					{F32: []float32{t, t}, Forma: dois}, {I64: []int64{ds, ds}, Forma: dois},
					{I64: []int64{dt, dt}, Forma: dois}, {I64: []int64{ta, ta}, Forma: dois},
					{F32: pal2, Forma: []int64{2, int64(len(cod)), 3}},
					{F32: pm2, Forma: []int64{2, int64(len(cod))}},
					{F32: []float32{0, 1}, Forma: dois},
				}
			}
			out, err := g.s.Rodar(ents...)
			if err != nil {
				return nil, err
			}
			nX := len(x)
			x0c, x0u := out[0].Dados[:nX], out[0].Dados[nX:]
			x0 = make([]float32, nX)
			for k := 0; k < nX; k++ {
				v := x0u[k] + cfg*(x0c[k]-x0u[k])
				if v < -1 {
					v = -1
				} else if v > 1 {
					v = 1
				}
				x0[k] = v
			}
			if tn <= 0 {
				nL := len(out[1].Dados) / 2
				lc, lu := out[1].Dados[:nL], out[1].Dados[nL:]
				logits = make([]float32, nL)
				for k := 0; k < nL; k++ {
					logits[k] = lu[k] + cfg*(lc[k]-lu[k])
				}
			}
		} else {
			var base []ort.Entrada
			if g.keyframes {
				base = []ort.Entrada{
					{F32: x, Forma: forma}, {F32: s, Forma: forma}, {F32: sFim, Forma: forma},
					{F32: []float32{t}, Forma: um}, {F32: []float32{posKF}, Forma: um},
					{I64: []int64{ds}, Forma: um}, {I64: []int64{dt}, Forma: um}, {I64: []int64{ta}, Forma: um},
				}
			} else {
				base = []ort.Entrada{
					{F32: x, Forma: forma}, {F32: s, Forma: forma},
					{F32: []float32{t}, Forma: um}, {I64: []int64{ds}, Forma: um},
					{I64: []int64{dt}, Forma: um}, {I64: []int64{ta}, Forma: um},
				}
			}
			ents := append(base, extra...)
			out, err := g.s.Rodar(ents...)
			if err != nil {
				return nil, err
			}
			x0 = out[0].Dados
			if g.paleta {
				logits = out[1].Dados
			}
		}
		if tn <= 0 {
			x = x0
			break
		}
		for k := range x {
			x[k] = x[k] + (tn-t)*(x[k]-x0[k])/t
		}
	}
	var res *imagem.RGBA
	if g.paleta {
		res = DeLogits(logits, cod, lado)
	} else {
		res = ParaRGBA(x, src)
	}
	return res, nil
}
