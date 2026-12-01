// Package engine é a fachada de inferência do pixely: carrega os modelos sob demanda (o binário sobe rápido mesmo
// sem uso) e aplica o cache por conteúdo em cima do revisor e do gerador. MCP e CLI só falam com este pacote.
package engine

import (
	"encoding/json"
	"fmt"
	"os"
	"path/filepath"
	"runtime/debug"
	"strings"
	"sync"

	"github.com/leonardo-moraes360/pixel-artist-skill/internal/cache"
	"github.com/leonardo-moraes360/pixel-artist-skill/internal/engine/gerador"
	"github.com/leonardo-moraes360/pixel-artist-skill/internal/engine/imagem"
	"github.com/leonardo-moraes360/pixel-artist-skill/internal/engine/revisor"
	"github.com/leonardo-moraes360/pixel-artist-skill/internal/models"
)

// Realismos aceitos pelo crítico.
var Realismos = []string{"desconhecido", "chibi", "estilizado", "realista", "hiper_realista"}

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

// PedidoRevisao: caminho do PNG, realismo e saídas opcionais (imagem corrigida e painel).
type PedidoRevisao struct {
	PNG       string `json:"png"`
	Realismo  string `json:"realismo,omitempty"`
	Corrigido string `json:"corrigido,omitempty"`
	Painel    string `json:"painel,omitempty"`
}

// RespostaRevisao: o relatório do revisor e se veio do cache.
type RespostaRevisao struct {
	*revisor.Relatorio
	Cache    bool     `json:"cache"`
	Arquivos []string `json:"arquivos,omitempty"`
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
	k := cache.Chave(img.Pix, img.H, img.W, "revisar", real, versao(models.Critico), versao(models.Categoria))
	usaCache := e.Cache != nil && q.Corrigido == "" && q.Painel == ""
	if usaCache {
		if b, ok := e.Cache.Pegar(k); ok {
			var rel revisor.Relatorio
			if json.Unmarshal(b, &rel) == nil {
				return &RespostaRevisao{Relatorio: &rel, Cache: true}, nil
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
	out := &RespostaRevisao{Relatorio: res.Relatorio}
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

// PedidoGeracao: sprite de origem, direções, tarefa, sementes, passos e pasta de saída.
type PedidoGeracao struct {
	PNG      string `json:"png"`
	De       string `json:"de"`
	Para     string `json:"para"`
	Tarefa   string `json:"tarefa,omitempty"`
	Sementes int    `json:"sementes,omitempty"`
	Passos   int    `json:"passos,omitempty"`
	Saida    string `json:"saida,omitempty"`
}

// RespostaGeracao lista os PNGs gerados.
type RespostaGeracao struct {
	Arquivos []string `json:"arquivos"`
	Cache    bool     `json:"cache"`
}

// Gerar produz uma variante por semente: <saida>/<nome>_<para>_s<i>.png (ou _proximo_s<i>.png).
func (e *Engine) Gerar(q PedidoGeracao) (*RespostaGeracao, error) {
	if q.Tarefa == "" {
		q.Tarefa = "direcao"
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
	if q.Saida == "" {
		q.Saida = filepath.Dir(q.PNG)
	}
	img, err := imagem.Ler(q.PNG)
	if err != nil {
		return nil, fmt.Errorf("ler %s: %w", q.PNG, err)
	}
	base := strings.TrimSuffix(filepath.Base(q.PNG), filepath.Ext(q.PNG))
	sufixo := q.Para
	if q.Tarefa == "proximo_quadro" {
		sufixo = "proximo"
	}
	nomes := make([]string, q.Sementes)
	for s := range nomes {
		nomes[s] = filepath.Join(q.Saida, fmt.Sprintf("%s_%s_s%d.png", base, sufixo, s))
	}
	k := cache.Chave(img.Pix, img.H, img.W, "gerar", q.De, q.Para, q.Tarefa, q.Sementes, q.Passos, nomes, versao(models.Gerador))
	if e.Cache != nil {
		if _, ok := e.Cache.Pegar(k); ok && todosExistem(nomes) {
			return &RespostaGeracao{Arquivos: nomes, Cache: true}, nil
		}
	}
	g, err := e.gerador()
	if err != nil {
		return nil, err
	}
	src, err := gerador.Preparar(img)
	if err != nil {
		return nil, err
	}
	if err := os.MkdirAll(q.Saida, 0o755); err != nil {
		return nil, err
	}
	for s, nome := range nomes {
		out, err := g.Gerar(src, q.De, q.Para, q.Tarefa, q.Passos, gerador.Ruido(uint64(s)))
		if err != nil {
			return nil, err
		}
		if err := out.Gravar(nome); err != nil {
			return nil, err
		}
	}
	if e.Cache != nil {
		b, _ := json.Marshal(nomes)
		e.Cache.Por(k, b)
	}
	return &RespostaGeracao{Arquivos: nomes}, nil
}

func todosExistem(ps []string) bool {
	for _, p := range ps {
		if _, err := os.Stat(p); err != nil {
			return false
		}
	}
	return true
}
