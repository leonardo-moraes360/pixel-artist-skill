// pixely: MCP e CLI do pixel-artist (crítico, revisor e gerador de pixel art, com os modelos embutidos).
//
//	pixely mcp                                   servidor MCP por stdio
//	pixely revisar sprite.png [--realismo chibi] [--corrigido c.png] [--painel p.png]
//	pixely gerar sprite.png --de frente --para costas [--tarefa direcao|proximo_quadro] [--sementes 1] [--passos 8]
//	             [--saida pasta|arquivo.png] [--prefixo nome] [--recortar]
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

revisar:
  --realismo chibi | estilizado | realista | hiper-realista | desconhecido (hiper_realista também vale)
  limpo_antes vai de 0 a 1 e mede higiene (ausência dos 12 defeitos), não qualidade: arte rica e texturizada
  costuma ficar mais baixa. Não use como nota nem compare sprites de estilos diferentes. "defeitos" só lista
  hipóteses com P >= 0,35; "probabilidades" e "abaixo_do_limiar" mostram onde o crítico desconfia sem afirmar
  defeito. "categoria" e "modo" são informativos ("confianca" traz as probabilidades) e não mudam a revisão; o
  "modo" detectado só conhece chibi, realista e hiper_realista e não é o realismo pedido.

gerar:
  Só aceita sprites de até 64x64 em escala nativa e funciona melhor com 48 a 62 px de altura. Não reduza um
  sprite maior para caber: a redução perde contorno e detalhe antes do gerador. Fora do estilo LPC o resultado
  é fraco (docs/resultados/gerador.md). A saída volta no tamanho e na posição da entrada (--recortar grava a
  silhueta recortada em escala nativa). --saida aceita uma pasta ou, com uma semente, um arquivo .png. O padrão
  de 8 passos foi medido: 16 ou 32 não melhoram. --de e --para iguais é recusado (use --tarefa proximo_quadro).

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
		real := fs.String("realismo", "desconhecido", "chibi | estilizado | realista | hiper-realista | desconhecido")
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
		passos := fs.Int("passos", 8, "passos de amostragem (8 é o padrão medido; mais passos não melhoram)")
		saida := fs.String("saida", "", "pasta de saída (padrão: a do PNG) ou, com uma semente, um arquivo .png")
		prefixo := fs.String("prefixo", "", "prefixo dos nomes na pasta (padrão: o nome do PNG)")
		recortar := fs.Bool("recortar", false, "grava a saída recortada pela silhueta, em escala nativa")
		png := posicional(fs, os.Args[2:])
		r, err := e.Gerar(engine.PedidoGeracao{PNG: png, De: *de, Para: *para, Tarefa: *tarefa, Sementes: *sementes,
			Passos: *passos, Saida: *saida, Prefixo: *prefixo, Recortar: *recortar})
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
