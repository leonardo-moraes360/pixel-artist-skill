// pixely: MCP e CLI do pixel-artist (crítico, revisor e gerador de pixel art, com os modelos embutidos).
//
//	pixely mcp                                   servidor MCP por stdio
//	pixely revisar sprite.png [--realismo chibi] [--corrigido c.png] [--painel p.png]
//	pixely gerar sprite.png --de frente --para costas [--tarefa direcao|proximo_quadro] [--sementes 1] [--passos 8]
//	pixely licencas | versao
package main

import (
	"encoding/json"
	"flag"
	"fmt"
	"log"
	"os"
	"runtime"

	"github.com/leonardo-moraes360/pixel-artist-skill/internal/cache"
	"github.com/leonardo-moraes360/pixel-artist-skill/internal/engine"
	"github.com/leonardo-moraes360/pixel-artist-skill/internal/engine/ort"
	"github.com/leonardo-moraes360/pixel-artist-skill/internal/mcp"
	"github.com/leonardo-moraes360/pixel-artist-skill/internal/models"
)

// versao é injetada no build: -ldflags "-X main.versao=v0.1.0".
var versao = "dev"

const uso = `pixely %s: crítico, revisor e gerador de pixel art (MCP da skill pixel-artist)

Uso:
  pixely mcp                         servidor MCP por stdio (registre com: claude mcp add pixely -- pixely mcp)
  pixely revisar <png> [opções]      revisa um sprite e imprime o relatório JSON
  pixely gerar <png> --de D --para D gera outra direção (ou --tarefa proximo_quadro)
  pixely licencas                    licenças, atribuições e model card dos modelos
  pixely versao                      versão do binário e dos modelos

Variáveis: PIXELY_THREADS (threads por sessão, padrão 4), PIXELY_CACHE (pasta do cache; "off" desliga),
PIXELY_ORT_LIB (biblioteca do ONNX Runtime fora da embutida).
`

func main() {
	log.SetFlags(0)
	log.SetPrefix("pixely: ")
	if len(os.Args) < 2 {
		fmt.Fprintf(os.Stderr, uso, versao)
		os.Exit(2)
	}
	if n := os.Getenv("PIXELY_THREADS"); n != "" {
		fmt.Sscan(n, &ort.Threads)
	}
	pastaCache := cache.PastaPadrao()
	if v, ok := os.LookupEnv("PIXELY_CACHE"); ok {
		pastaCache = v
	}
	var c *cache.Cache
	if pastaCache != "off" {
		c = cache.Novo(512, pastaCache)
	}
	e := engine.Novo(c)
	switch os.Args[1] {
	case "mcp":
		s := &mcp.Servidor{Engine: e, Versao: versao, Log: log.New(os.Stderr, "pixely: ", 0)}
		if err := s.Servir(os.Stdin, os.Stdout); err != nil {
			log.Fatal(err)
		}
	case "revisar":
		fs := flag.NewFlagSet("revisar", flag.ExitOnError)
		real := fs.String("realismo", "desconhecido", "chibi | estilizado | realista | hiper_realista | desconhecido")
		corr := fs.String("corrigido", "", "grava a imagem com as correções confirmadas")
		painel := fs.String("painel", "", "grava o painel original | mapa | corrigida")
		png := posicional(fs, os.Args[2:])
		r, err := e.Revisar(engine.PedidoRevisao{PNG: png, Realismo: *real, Corrigido: *corr, Painel: *painel})
		sair(r, err)
	case "gerar":
		fs := flag.NewFlagSet("gerar", flag.ExitOnError)
		de := fs.String("de", "frente", "direção de origem: costas | esquerda | frente | direita")
		para := fs.String("para", "costas", "direção a gerar")
		tarefa := fs.String("tarefa", "direcao", "direcao | proximo_quadro")
		sementes := fs.Int("sementes", 1, "variantes (uma por semente)")
		passos := fs.Int("passos", 8, "passos de amostragem")
		saida := fs.String("saida", "", "pasta de saída (padrão: a do PNG)")
		png := posicional(fs, os.Args[2:])
		r, err := e.Gerar(engine.PedidoGeracao{PNG: png, De: *de, Para: *para, Tarefa: *tarefa, Sementes: *sementes,
			Passos: *passos, Saida: *saida})
		sair(r, err)
	case "licencas":
		for _, n := range []string{"LICENCAS.md", "MODEL_CARD.md", "ATRIBUICOES.md"} {
			if t, err := models.Texto(n); err == nil {
				fmt.Println(t)
			}
		}
	case "versao", "--version", "-v":
		info := map[string]any{"pixely": versao, "go": runtime.Version(), "os": runtime.GOOS + "/" + runtime.GOARCH,
			"modelos_embutidos": models.Disponivel()}
		if m, err := models.Metadados(); err == nil {
			info["modelos"] = m.Versao
			info["formatos"] = m.Formatos
		}
		sair(info, nil)
	case "ajuda", "-h", "--help", "help":
		fmt.Printf(uso, versao)
	default:
		fmt.Fprintf(os.Stderr, uso, versao)
		os.Exit(2)
	}
}

// posicional aceita o PNG antes ou depois das opções.
func posicional(fs *flag.FlagSet, args []string) string {
	var png string
	if len(args) > 0 && len(args[0]) > 0 && args[0][0] != '-' {
		png, args = args[0], args[1:]
	}
	fs.Parse(args)
	if png == "" && fs.NArg() > 0 {
		png = fs.Arg(0)
	}
	if png == "" {
		log.Fatal("informe o PNG")
	}
	return png
}

func sair(v any, err error) {
	if err != nil {
		log.Fatal(err)
	}
	b, _ := json.MarshalIndent(v, "", " ")
	fmt.Println(string(b))
}
