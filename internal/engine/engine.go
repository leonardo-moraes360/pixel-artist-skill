// Package engine é a fachada de inferência do pixely: carrega os modelos sob demanda (o binário sobe rápido mesmo
// sem uso) e aplica o cache por conteúdo em cima do revisor e do gerador. MCP e CLI só falam com este pacote.
package engine

import (
	"encoding/json"
	"fmt"
	"math"
	"os"
	"path/filepath"
	"runtime/debug"
	"sort"
	"strings"
	"sync"
	"time"

	"github.com/leonardo-moraes360/pixel-artist-skill/internal/cache"
	"github.com/leonardo-moraes360/pixel-artist-skill/internal/engine/checar"
	"github.com/leonardo-moraes360/pixel-artist-skill/internal/engine/gerador"
	"github.com/leonardo-moraes360/pixel-artist-skill/internal/engine/imagem"
	"github.com/leonardo-moraes360/pixel-artist-skill/internal/engine/normalizar"
	"github.com/leonardo-moraes360/pixel-artist-skill/internal/engine/revisor"
	"github.com/leonardo-moraes360/pixel-artist-skill/internal/models"
)

// Realismos aceitos pelo crítico.
var Realismos = []string{"desconhecido", "chibi", "estilizado", "realista", "hiper_realista"}

// RealismosAceitos: os de Realismos mais a grafia da skill (hiper-realista), que validarRealismo normaliza.
var RealismosAceitos = []string{"desconhecido", "chibi", "estilizado", "realista", "hiper-realista", "hiper_realista"}

// esquemaRelatorio entra na chave do cache do revisor: muda quando o JSON ganha campos, para não servir relatórios
// antigos gravados por versões anteriores do binário.
const esquemaRelatorio = "rel-v0.2.1"

// AlturaMinimaTreino: o gerador foi treinado com personagens de altura nativa >= 48 (bloco A do dataset v6).
const AlturaMinimaTreino = 48

// Engine guarda os modelos carregados e o cache.
type Engine struct {
	Cache *cache.Cache

	umRev  sync.Once
	rev    *revisor.Pixely
	errRev error
	umGer  sync.Once
	ger    *gerador.Gerador
	errGer error
}

// Novo cria o engine com o cache dado (nil desliga o cache).
func Novo(c *cache.Cache) *Engine { return &Engine{Cache: c} }

func (e *Engine) revisor() (*revisor.Pixely, error) {
	e.umRev.Do(func() { e.rev, e.errRev = revisor.Novo(); debug.FreeOSMemory() })
	return e.rev, e.errRev
}

func (e *Engine) gerador() (*gerador.Gerador, error) {
	e.umGer.Do(func() { e.ger, e.errGer = gerador.Novo(); debug.FreeOSMemory() })
	return e.ger, e.errGer
}

func versao(nome string) string {
	m, err := models.Metadados()
	if err != nil {
		return ""
	}
	return m.Versao[nome]
}

// PedidoRevisao: caminho da imagem (PNG ou JPEG), realismo, paleta mestre opcional, referência(s) para calibração
// relativa (item 11) e saídas opcionais.
type PedidoRevisao struct {
	PNG       string `json:"png"`
	Realismo  string `json:"realismo,omitempty"`
	Paleta    string `json:"paleta,omitempty"`
	Ref       string `json:"ref,omitempty"`
	Corrigido string `json:"corrigido,omitempty"`
	Painel    string `json:"painel,omitempty"`
}

// ComparacaoRef compara as probabilidades do sprite contra uma ou mais referências aprovadas do projeto (§8).
type ComparacaoRef struct {
	Referencias     []string           `json:"referencias"`
	LimpoRefMediana float64            `json:"limpo_ref_mediana"`
	RefMax          map[string]float64 `json:"ref_max"`
	Deltas          map[string]float64 `json:"deltas"`
	AcimaDaRef      []string           `json:"acima_da_ref,omitempty"`
}

// RespostaRevisao: o relatório do revisor, conformidade opcional de paleta, comparação relativa e se veio do cache.
type RespostaRevisao struct {
	*revisor.Relatorio
	Paleta        *checar.RelatorioPaleta `json:"paleta,omitempty"`
	ComparacaoRef *ComparacaoRef          `json:"comparacao_ref,omitempty"`
	Cache         bool                    `json:"cache"`
	Arquivos      []string                `json:"arquivos,omitempty"`
}

func validarRealismo(r string) (string, error) {
	if r == "" {
		return "desconhecido", nil
	}
	r = strings.ReplaceAll(r, "-", "_") // a skill escreve hiper-realista; o modelo usa hiper_realista
	for _, v := range Realismos {
		if v == r {
			return r, nil
		}
	}
	return "", fmt.Errorf("realismo %q inválido (use %s)", r, strings.Join(Realismos, ", "))
}

// Revisar roda o revisor (com cache quando não há saída de imagem pedida).
func (e *Engine) Revisar(q PedidoRevisao) (*RespostaRevisao, error) {
	real, err := validarRealismo(q.Realismo)
	if err != nil {
		return nil, err
	}
	img, err := imagem.Ler(q.PNG)
	if err != nil {
		return nil, fmt.Errorf("ler %s: %w", q.PNG, err)
	}
	var relPal *checar.RelatorioPaleta
	if q.Paleta != "" {
		cs, err := imagem.LerPaleta(q.Paleta)
		if err != nil {
			return nil, err
		}
		relPal = conferirPaleta(img, imagem.NovaPaletaLab(cs))
	}
	k := cache.Chave(img.Pix, img.H, img.W, "revisar", real, versao(models.Critico), versao(models.Categoria), esquemaRelatorio)
	usaCache := e.Cache != nil && q.Corrigido == "" && q.Painel == ""
	if usaCache {
		if b, ok := e.Cache.Pegar(k); ok {
			var rel revisor.Relatorio
			if json.Unmarshal(b, &rel) == nil {
				out := &RespostaRevisao{Relatorio: &rel, Paleta: relPal, Cache: true}
				if q.Ref != "" {
					cmp, err := e.compararComReferencias(&rel, q.Ref, real)
					if err != nil {
						return nil, err
					}
					out.ComparacaoRef = cmp
				}
				return out, nil
			}
		}
	}
	p, err := e.revisor()
	if err != nil {
		return nil, err
	}
	res, err := p.Revisar(img, real)
	if err != nil {
		return nil, err
	}
	out := &RespostaRevisao{Relatorio: res.Relatorio, Paleta: relPal}
	if q.Ref != "" {
		cmp, err := e.compararComReferencias(res.Relatorio, q.Ref, real)
		if err != nil {
			return nil, err
		}
		out.ComparacaoRef = cmp
	}
	if q.Corrigido != "" {
		if err := res.Corrigida.Gravar(q.Corrigido); err != nil {
			return nil, err
		}
		out.Arquivos = append(out.Arquivos, q.Corrigido)
	}
	if q.Painel != "" {
		if err := revisor.Painel(res.Preparada, res.Corrigida, res.Mapa, len(p.Defeitos), 4).Gravar(q.Painel); err != nil {
			return nil, err
		}
		out.Arquivos = append(out.Arquivos, q.Painel)
	}
	if e.Cache != nil {
		if b, err := json.Marshal(res.Relatorio); err == nil {
			e.Cache.Por(k, b)
		}
	}
	return out, nil
}

// PedidoGeracao: sprite de origem, direções, tarefa, sementes, passos e saída.
type PedidoGeracao struct {
	PNG      string `json:"png"`
	De       string `json:"de"`
	Para     string `json:"para"`
	Tarefa   string `json:"tarefa,omitempty"`
	Sementes int    `json:"sementes,omitempty"`
	Passos   int    `json:"passos,omitempty"`
	// Saida: pasta (padrão: a do PNG) ou, com uma semente só, o caminho de um arquivo .png.
	Saida string `json:"saida,omitempty"`
	// Prefixo do nome dos arquivos gravados numa pasta (padrão: o nome do PNG de origem).
	Prefixo string `json:"prefixo,omitempty"`
	// Recortar grava a saída recortada pela caixa do alfa, em escala nativa (comportamento até a v0.2.0). O padrão
	// devolve a saída no tamanho, na escala e na posição da entrada, com os pés na mesma linha.
	Recortar bool `json:"recortar,omitempty"`
	// Espelhar (G8): com --para esquerda ou direita, grava também a lateral oposta espelhada horizontalmente.
	Espelhar bool `json:"espelhar,omitempty"`
	// CFG: escala de Classifier-Free Guidance (<= 0 usa o padrão do modelo; 1.0 desliga CFG).
	CFG float32 `json:"cfg,omitempty"`
}

// SaidaGerada descreve um PNG gravado pelo gerador.
type SaidaGerada struct {
	Arquivo string `json:"arquivo"`
	Semente int    `json:"semente"`
	Espelho bool   `json:"espelho,omitempty"`
	// Tamanho [W, H] do PNG e Caixa [x0, y0, x1, y1) da silhueta dentro dele.
	Tamanho [2]int `json:"tamanho"`
	Caixa   []int  `json:"caixa_xyxy"`
	Cores   int    `json:"cores"`
	// Altura da silhueta em escala nativa e a razão contra a altura da entrada.
	Altura      int     `json:"altura"`
	RazaoAltura float64 `json:"razao_altura"`
	// ForaDoQuadro: pixels (escala nativa) gerados fora do quadro da entrada e descartados ao restaurar.
	ForaDoQuadro int `json:"fora_do_quadro,omitempty"`
	// Campos de ordenação de sementes (G9, preenchidos quando Sementes > 1 e o crítico está disponível):
	Rank                int      `json:"rank,omitempty"`
	Limpo               *float64 `json:"limpo,omitempty"`
	DefeitosConfirmados int      `json:"defeitos_confirmados,omitempty"`
	Isolados            int      `json:"isolados,omitempty"`
}

// RespostaGeracao lista os PNGs gerados e o que há em cada um.
type RespostaGeracao struct {
	Arquivos      []string      `json:"arquivos"`
	Cache         bool          `json:"cache"`
	Saidas        []SaidaGerada `json:"saidas"`
	AlturaEntrada int           `json:"altura_entrada"`
	Segundos      float64       `json:"segundos"`
	Sobrescritos  []string      `json:"sobrescritos,omitempty"`
	Avisos        []string      `json:"avisos,omitempty"`
}

func ehArquivoPNG(caminho string) bool { return strings.EqualFold(filepath.Ext(caminho), ".png") }

// nomesGeracao decide os caminhos de saída: um arquivo .png (uma semente) ou <pasta>/<prefixo>_<sufixo>_s<i>.png.
func nomesGeracao(q PedidoGeracao) ([]string, error) {
	if ehArquivoPNG(q.Saida) {
		if q.Sementes != 1 {
			return nil, fmt.Errorf("saida %q é um arquivo .png: use uma semente só, ou passe uma pasta", q.Saida)
		}
		if q.Prefixo != "" {
			return nil, fmt.Errorf("prefixo só vale com saida numa pasta")
		}
		return []string{q.Saida}, nil
	}
	pasta := q.Saida
	if pasta == "" {
		pasta = filepath.Dir(q.PNG)
	}
	base := q.Prefixo
	if base == "" {
		base = strings.TrimSuffix(filepath.Base(q.PNG), filepath.Ext(q.PNG))
	}
	sufixo := q.Para
	if q.Tarefa == "proximo_quadro" {
		sufixo = "proximo"
	}
	nomes := make([]string, q.Sementes)
	for s := range nomes {
		nomes[s] = filepath.Join(pasta, fmt.Sprintf("%s_%s_s%d.png", base, sufixo, s))
	}
	return nomes, nil
}

// descrever lê um PNG gerado e mede tamanho, caixa, cores e altura nativa (altura da caixa / escala).
func descrever(caminho string, semente, escala, alturaEntrada int) (SaidaGerada, error) {
	img, err := imagem.Ler(caminho)
	if err != nil {
		return SaidaGerada{}, err
	}
	s := SaidaGerada{Arquivo: caminho, Semente: semente, Tamanho: [2]int{img.W, img.H}, Caixa: []int{}}
	cores := map[[3]uint8]bool{}
	for p := 0; p < img.H*img.W; p++ {
		if img.Pix[p*4+3] > 0 {
			cores[[3]uint8{img.Pix[p*4], img.Pix[p*4+1], img.Pix[p*4+2]}] = true
		}
	}
	s.Cores = len(cores)
	if y0, x0, y1, x1, ok := img.CaixaAlfa(); ok {
		s.Caixa = []int{x0, y0, x1, y1}
		s.Altura = (y1 - y0) / max(escala, 1)
	}
	if alturaEntrada > 0 {
		s.RazaoAltura = math.Round(float64(s.Altura)/float64(alturaEntrada)*1000) / 1000
	}
	return s, nil
}

func ladoGerador() int {
	if m, err := models.Metadados(); err == nil && m.Gerador.Lado > 0 {
		return m.Gerador.Lado
	}
	return gerador.Lado
}

// Gerar produz uma variante por semente. Por padrão cada saída volta no tamanho e na posição da entrada; com
// Recortar, sai recortada em escala nativa.
func (e *Engine) Gerar(q PedidoGeracao) (*RespostaGeracao, error) {
	inicio := time.Now()
	if q.Tarefa == "" {
		q.Tarefa = "direcao"
	}
	if q.Tarefa == "direcao" && q.De != "" && q.De == q.Para {
		return nil, fmt.Errorf("de e para são iguais (%s): o gerador só foi treinado para trocar a direção, e pedir a "+
			"mesma direção não devolve a entrada; para animar, use a tarefa proximo_quadro", q.De)
	}
	if q.Espelhar {
		if _, ok := gerador.DirecaoOposta(q.Para); q.Tarefa != "direcao" || !ok {
			return nil, fmt.Errorf("espelhar só vale na tarefa direcao com --para lateral ou diagonal simétrica")
		}
	}
	if q.Sementes <= 0 {
		q.Sementes = 1
	}
	if q.Sementes > 16 {
		return nil, fmt.Errorf("sementes: no máximo 16")
	}
	if q.Passos <= 0 {
		q.Passos = gerador.PassosPadrao
	}
	nomes, err := nomesGeracao(q)
	if err != nil {
		return nil, err
	}
	var nomesEsp []string
	if q.Espelhar {
		nomesEsp = make([]string, len(nomes))
		for i, n := range nomes {
			nomesEsp[i] = nomeEspelho(n, q.Para)
		}
	}
	todosNomes := append(append([]string(nil), nomes...), nomesEsp...)
	img, err := imagem.Ler(q.PNG)
	if err != nil {
		return nil, fmt.Errorf("ler %s: %w", q.PNG, err)
	}
	lado := ladoGerador()
	src, pos, err := gerador.PrepararPosicaoLado(img, lado)
	if err != nil {
		return nil, err
	}
	escala := pos.Escala
	if q.Recortar {
		escala = 1
	}
	resp := &RespostaGeracao{Arquivos: todosNomes, AlturaEntrada: pos.Altura}
	if pos.Altura < AlturaMinimaTreino {
		resp.Avisos = append(resp.Avisos, fmt.Sprintf("altura nativa de %d px, abaixo de %d: fora da faixa de treino "+
			"do gerador (%d a %d px); a saída tende a sair mais ruidosa", pos.Altura, AlturaMinimaTreino,
			AlturaMinimaTreino, lado-2))
	}
	k := cache.Chave(img.Pix, img.H, img.W, "gerar", q.De, q.Para, q.Tarefa, q.Sementes, q.Passos, q.CFG, todosNomes, q.Recortar,
		q.Espelhar, versao(models.Gerador))
	fora := make([]int, len(nomes))
	emCache := false
	if e.Cache != nil {
		if b, ok := e.Cache.Pegar(k); ok && todosExistem(todosNomes) {
			emCache = true
			json.Unmarshal(b, &fora) // entradas antigas guardavam os nomes: aí fora fica zerado
			if len(fora) != len(nomes) {
				fora = make([]int, len(nomes))
			}
		}
	}
	if !emCache {
		for _, n := range todosNomes {
			if _, err := os.Stat(n); err == nil {
				resp.Sobrescritos = append(resp.Sobrescritos, n)
			}
		}
		g, err := e.gerador()
		if err != nil {
			return nil, err
		}
		if g.Lado() != lado {
			lado = g.Lado()
			src, pos, err = gerador.PrepararPosicaoLado(img, lado)
			if err != nil {
				return nil, err
			}
		}
		if err := os.MkdirAll(filepath.Dir(nomes[0]), 0o755); err != nil {
			return nil, err
		}
		for s, nome := range nomes {
			out, err := g.GerarCanvasCFG(src, q.De, q.Para, q.Tarefa, q.Passos, q.CFG, gerador.RuidoLado(uint64(s), lado))
			if err != nil {
				return nil, err
			}
			if q.Recortar {
				if y0, x0, y1, x1, ok := out.CaixaAlfa(); ok {
					out = out.Recorte(y0, x0, y1, x1)
				}
			} else {
				out, fora[s] = gerador.Restaurar(out, pos)
			}
			if err := out.Gravar(nome); err != nil {
				return nil, err
			}
			if q.Espelhar {
				if err := out.Espelho().Gravar(nomesEsp[s]); err != nil {
					return nil, err
				}
			}
		}
		if e.Cache != nil {
			b, _ := json.Marshal(fora)
			e.Cache.Por(k, b)
		}
	}
	resp.Cache = emCache
	for s, nome := range nomes {
		d, err := descrever(nome, s, escala, pos.Altura)
		if err != nil {
			return nil, err
		}
		d.ForaDoQuadro = fora[s]
		resp.Saidas = append(resp.Saidas, d)
	}
	// G9: com mais de uma semente, pontua e ordena pelo crítico e pelos pixels isolados.
	if q.Sementes > 1 {
		e.ordenarSementes(resp.Saidas)
	}
	if q.Espelhar {
		// Anexa cada lateral espelhada seguindo a ordem (já ranqueada) das sementes.
		porSemente := map[int]string{}
		for s, n := range nomesEsp {
			porSemente[s] = n
		}
		primarias := append([]SaidaGerada(nil), resp.Saidas...)
		for _, p := range primarias {
			ne := porSemente[p.Semente]
			d, err := descrever(ne, p.Semente, escala, pos.Altura)
			if err != nil {
				return nil, err
			}
			d.Espelho = true
			d.ForaDoQuadro = p.ForaDoQuadro
			resp.Saidas = append(resp.Saidas, d)
		}
	}
	resp.Arquivos = make([]string, len(resp.Saidas))
	for i, s := range resp.Saidas {
		resp.Arquivos[i] = s.Arquivo
	}
	resp.Segundos = math.Round(time.Since(inicio).Seconds()*1000) / 1000
	return resp, nil
}

func todosExistem(ps []string) bool {
	for _, p := range ps {
		if _, err := os.Stat(p); err != nil {
			return false
		}
	}
	return true
}

func conferirPaleta(img *imagem.RGBA, pal *imagem.PaletaLab) *checar.RelatorioPaleta {
	cores, _, cont := imagem.Unicas(img, func(p int) bool { return img.Pix[p*4+3] > 0 })
	nOp := 0
	for _, n := range cont {
		nOp += n
	}
	rp := &checar.RelatorioPaleta{TotalPaleta: len(pal.Cores)}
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
		rp.ForaFrac = math.Round(float64(rp.ForaPixels)/float64(nOp)*10000) / 10000
	}
	rp.Conforme = rp.ForaPixels == 0
	return rp
}

// Checar roda os checks determinísticos da §8 (sprite, cena ou spritesheet), sem ONNX nem Python.
func (e *Engine) Checar(q checar.Pedido) (*checar.Relatorio, error) {
	return checar.Checar(q)
}

// Normalizar recupera a grade (ou encaixa em WxH), binariza o alfa e quantiza em CIELAB sem Python.
func (e *Engine) Normalizar(q normalizar.Pedido) (*normalizar.Relatorio, error) {
	return normalizar.Normalizar(q)
}

// PedidoKeyframes interpola quadros intermediários entre dois keyframes (inicio e fim) na mesma direção.
type PedidoKeyframes struct {
	Inicio   string  `json:"inicio"`
	Fim      string  `json:"fim"`
	Direcao  string  `json:"direcao"`
	Pos      float32 `json:"pos,omitempty"`     // posição relativa em (0, 1); padrão 0.5 quando Quadros <= 1
	Quadros  int     `json:"quadros,omitempty"` // se > 1, gera Quadros intermediários igualmente espaçados
	Sementes int     `json:"sementes,omitempty"`
	Passos   int     `json:"passos,omitempty"`
	Saida    string  `json:"saida,omitempty"`
	Prefixo  string  `json:"prefixo,omitempty"`
	Recortar bool    `json:"recortar,omitempty"`
	CFG      float32 `json:"cfg,omitempty"`
}

// InterpolarKeyframes gera quadros intermediários entre Inicio e Fim (exige modelo v2 com keyframes).
func (e *Engine) InterpolarKeyframes(q PedidoKeyframes) (*RespostaGeracao, error) {
	inicioTempo := time.Now()
	if q.Inicio == "" || q.Fim == "" {
		return nil, fmt.Errorf("informe inicio e fim")
	}
	if q.Direcao == "" {
		q.Direcao = "frente"
	}
	if q.Sementes <= 0 {
		q.Sementes = 1
	}
	if q.Sementes > 16 {
		return nil, fmt.Errorf("sementes: no máximo 16")
	}
	if q.Passos <= 0 {
		q.Passos = gerador.PassosPadrao
	}
	var posicoes []float32
	if q.Quadros > 1 {
		if q.Quadros > 16 {
			return nil, fmt.Errorf("quadros: no máximo 16")
		}
		posicoes = make([]float32, q.Quadros)
		for i := 0; i < q.Quadros; i++ {
			posicoes[i] = float32(i+1) / float32(q.Quadros+1)
		}
	} else {
		p := q.Pos
		if p <= 0 {
			p = 0.5
		}
		if p >= 1 {
			return nil, fmt.Errorf("pos=%.3f fora de (0, 1)", p)
		}
		posicoes = []float32{p}
	}
	g, err := e.gerador()
	if err != nil {
		return nil, err
	}
	if !g.SuportaKeyframes() {
		return nil, fmt.Errorf("o modelo embutido não suporta interpolar_keyframes")
	}
	lado := g.Lado()
	imgIni, err := imagem.Ler(q.Inicio)
	if err != nil {
		return nil, fmt.Errorf("ler %s: %w", q.Inicio, err)
	}
	imgFim, err := imagem.Ler(q.Fim)
	if err != nil {
		return nil, fmt.Errorf("ler %s: %w", q.Fim, err)
	}
	srcIni, pos, err := gerador.PrepararPosicaoLado(imgIni, lado)
	if err != nil {
		return nil, err
	}
	srcFim, _, err := gerador.PrepararPosicaoLado(imgFim, lado)
	if err != nil {
		return nil, err
	}
	escala := pos.Escala
	if q.Recortar {
		escala = 1
	}
	pasta := q.Saida
	if pasta == "" {
		pasta = filepath.Dir(q.Inicio)
	}
	base := q.Prefixo
	if base == "" {
		base = strings.TrimSuffix(filepath.Base(q.Inicio), filepath.Ext(q.Inicio))
	}
	var nomes []string
	var posParaNome []float32
	var semParaNome []int
	if ehArquivoPNG(q.Saida) {
		if len(posicoes) != 1 || q.Sementes != 1 {
			return nil, fmt.Errorf("saida %q é um arquivo .png: use 1 quadro e 1 semente, ou passe uma pasta", q.Saida)
		}
		nomes = []string{q.Saida}
		posParaNome = []float32{posicoes[0]}
		semParaNome = []int{0}
	} else {
		for qi, p := range posicoes {
			for s := 0; s < q.Sementes; s++ {
				nomes = append(nomes, filepath.Join(pasta, fmt.Sprintf("%s_kf%02d_s%d.png", base, qi+1, s)))
				posParaNome = append(posParaNome, p)
				semParaNome = append(semParaNome, s)
			}
		}
	}
	if err := os.MkdirAll(filepath.Dir(nomes[0]), 0o755); err != nil {
		return nil, err
	}
	resp := &RespostaGeracao{Arquivos: nomes, AlturaEntrada: pos.Altura}
	for i, nome := range nomes {
		if _, err := os.Stat(nome); err == nil {
			resp.Sobrescritos = append(resp.Sobrescritos, nome)
		}
		out, err := g.InterpolarKeyframesCanvasCFG(srcIni, srcFim, q.Direcao, posParaNome[i], q.Passos, q.CFG, gerador.RuidoLado(uint64(semParaNome[i]), lado))
		if err != nil {
			return nil, err
		}
		fora := 0
		if q.Recortar {
			if y0, x0, y1, x1, ok := out.CaixaAlfa(); ok {
				out = out.Recorte(y0, x0, y1, x1)
			}
		} else {
			out, fora = gerador.Restaurar(out, pos)
		}
		if err := out.Gravar(nome); err != nil {
			return nil, err
		}
		d, err := descrever(nome, semParaNome[i], escala, pos.Altura)
		if err != nil {
			return nil, err
		}
		d.ForaDoQuadro = fora
		resp.Saidas = append(resp.Saidas, d)
	}
	resp.Segundos = math.Round(time.Since(inicioTempo).Seconds()*1000) / 1000
	return resp, nil
}

func nomeEspelho(caminho, para string) string {
	oposta, ok := gerador.DirecaoOposta(para)
	if !ok {
		oposta = "esquerda"
	}
	dir := filepath.Dir(caminho)
	ext := filepath.Ext(caminho)
	base := strings.TrimSuffix(filepath.Base(caminho), ext)
	alvo := "_" + para + "_"
	if strings.Contains(base, alvo) {
		base = strings.Replace(base, alvo, "_"+oposta+"_espelho_", 1)
	} else {
		base = base + "_" + oposta
	}
	return filepath.Join(dir, base+ext)
}

func (e *Engine) ordenarSementes(saidas []SaidaGerada) {
	for i := range saidas {
		if r, err := e.Revisar(PedidoRevisao{PNG: saidas[i].Arquivo}); err == nil {
			v := r.LimpoAntes
			saidas[i].Limpo = &v
			conf := 0
			for _, d := range r.Defeitos {
				if d.Estado == "confirmada" {
					conf++
				}
			}
			saidas[i].DefeitosConfirmados = conf
		}
		if ch, err := checar.Checar(checar.Pedido{PNG: saidas[i].Arquivo}); err == nil {
			saidas[i].Isolados = ch.Isolados
		}
	}
	sort.SliceStable(saidas, func(i, j int) bool {
		a, b := saidas[i], saidas[j]
		if a.DefeitosConfirmados != b.DefeitosConfirmados {
			return a.DefeitosConfirmados < b.DefeitosConfirmados
		}
		la, lb := 0.0, 0.0
		if a.Limpo != nil {
			la = *a.Limpo
		}
		if b.Limpo != nil {
			lb = *b.Limpo
		}
		if math.Abs(la-lb) > 0.01 {
			return la > lb
		}
		if a.Isolados != b.Isolados {
			return a.Isolados < b.Isolados
		}
		return math.Abs(a.RazaoAltura-1.0) < math.Abs(b.RazaoAltura-1.0)
	})
	for i := range saidas {
		saidas[i].Rank = i + 1
	}
}

func listarImagensRef(caminho string) ([]string, error) {
	st, err := os.Stat(caminho)
	if err != nil {
		return nil, fmt.Errorf("ref %s: %w", caminho, err)
	}
	if !st.IsDir() {
		return []string{caminho}, nil
	}
	ents, err := os.ReadDir(caminho)
	if err != nil {
		return nil, err
	}
	var out []string
	for _, ent := range ents {
		if ent.IsDir() {
			continue
		}
		ext := strings.ToLower(filepath.Ext(ent.Name()))
		if ext == ".png" || ext == ".jpg" || ext == ".jpeg" {
			out = append(out, filepath.Join(caminho, ent.Name()))
		}
	}
	sort.Strings(out)
	if len(out) == 0 {
		return nil, fmt.Errorf("nenhuma imagem em ref %s", caminho)
	}
	return out, nil
}

func (e *Engine) compararComReferencias(alvo *revisor.Relatorio, refPath, real string) (*ComparacaoRef, error) {
	arqs, err := listarImagensRef(refPath)
	if err != nil {
		return nil, err
	}
	refMax := map[string]float64{}
	var limpos []float64
	for _, a := range arqs {
		r, err := e.Revisar(PedidoRevisao{PNG: a, Realismo: real})
		if err != nil {
			return nil, fmt.Errorf("revisar ref %s: %w", a, err)
		}
		limpos = append(limpos, r.LimpoAntes)
		for def, p := range r.Probabilidades {
			if p > refMax[def] {
				refMax[def] = p
			}
		}
	}
	sort.Float64s(limpos)
	med := limpos[len(limpos)/2]
	if len(limpos)%2 == 0 {
		med = 0.5 * (limpos[len(limpos)/2-1] + limpos[len(limpos)/2])
	}
	deltas := map[string]float64{}
	var acima []string
	for def, p := range alvo.Probabilidades {
		rm := refMax[def]
		deltas[def] = math.Round((p-rm)*1000) / 1000
		if p >= 0.15 && p > math.Max(rm*1.10, rm+0.05) {
			acima = append(acima, def)
		}
	}
	sort.Strings(acima)
	return &ComparacaoRef{
		Referencias:     arqs,
		LimpoRefMediana: math.Round(med*1000) / 1000,
		RefMax:          refMax,
		Deltas:          deltas,
		AcimaDaRef:      acima,
	}, nil
}
