// pixely: MCP e CLI do pixel-artist (crítico, revisor, checagem, normalização e gerador de pixel art, com modelos embutidos).
//
//	pixely mcp                                   servidor MCP por stdio
//	pixely revisar sprite.png [--realismo chibi] [--paleta pal.gpl] [--corrigido c.png] [--painel p.png]
//	pixely checar sprite.png [--tipo sprite|cena] [--realismo realista] [--paleta pal.gpl] [--painel p.png]
//	              [--sheet WxH | --quadros pasta/] [--loop]
//	pixely normalizar entrada.jpg saida.png [--paleta pal.gpl] [--tamanho WxH] [--chroma-key #ff00ff]
//	                  [--limpar-furos] [--contorno-seletivo #17100f] [--sheet WxH]
//	                  [--enquadrar --escala 1.5 --ancora base --preenchimento transparente] [--previa prev.png]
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
	"strings"

	"github.com/leonardo-moraes360/pixel-artist-skill/internal/cache"
	"github.com/leonardo-moraes360/pixel-artist-skill/internal/engine"
	"github.com/leonardo-moraes360/pixel-artist-skill/internal/engine/checar"
	"github.com/leonardo-moraes360/pixel-artist-skill/internal/engine/normalizar"
	"github.com/leonardo-moraes360/pixel-artist-skill/internal/engine/ort"
	"github.com/leonardo-moraes360/pixel-artist-skill/internal/mcp"
	"github.com/leonardo-moraes360/pixel-artist-skill/internal/models"
)

// versao é injetada no build: -ldflags "-X main.versao=v0.1.0".
var versao = "dev"

const uso = `pixely %s: crítico, revisor e gerador de pixel art (MCP da skill pixel-artist)

Uso:
  pixely mcp                              servidor MCP por stdio (registre com: claude mcp add pixely -- pixely mcp)
  pixely revisar <img> [opções]           revisa um sprite (PNG/JPEG) e imprime o relatório JSON
  pixely checar [<img>] [opções]          roda os checks determinísticos da §8 (sprite, cena, paleta, spritesheet)
  pixely normalizar <in> <out.png> [op.]  recupera grade (ou encaixa WxH), binariza alfa e quantiza em CIELAB
  pixely gerar <png> --de D --para D      gera outra direção (ou --tarefa proximo_quadro)
  pixely licencas                         licenças, atribuições e model card dos modelos
  pixely versao                           versão do binário e dos modelos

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
		paleta := fs.String("paleta", "", "paleta mestre (.gpl, .hex, .txt, .json, .png ou hex) para medir conformidade")
		ref := fs.String("ref", "", "imagem ou pasta de referências aprovadas para leitura relativa (§8)")
		corr := fs.String("corrigido", "", "grava a imagem com as correções confirmadas")
		painel := fs.String("painel", "", "grava o painel original | mapa | corrigida")
		png := posicional(fs, os.Args[2:])
		r, err := e.Revisar(engine.PedidoRevisao{PNG: png, Realismo: *real, Paleta: *paleta, Ref: *ref, Corrigido: *corr, Painel: *painel})
		sair(r, err)
	case "checar":
		fs := flag.NewFlagSet("checar", flag.ExitOnError)
		tipo := fs.String("tipo", "sprite", "sprite | cena | tile | prop | efeito | peca")
		real := fs.String("realismo", "estilizado", "chibi | estilizado | realista | hiper-realista")
		paleta := fs.String("paleta", "", "paleta mestre (.gpl, .hex, .txt, .json, .png ou hex)")
		painel := fs.String("painel", "", "grava o painel cor | silhueta | cinza")
		zoom := fs.Int("zoom", 4, "ampliação nearest neighbor do painel")
		frente := fs.String("frente", "", "cena: faixa vertical y0,y1 do primeiro plano")
		fundo := fs.String("fundo", "", "cena: caixa x0,y0,x1,y1 do plano distante")
		foco := fs.String("foco", "", "cena: caixa x0,y0,x1,y1 do ponto focal")
		perfil := fs.Bool("perfil", false, "cena: detalhe por faixa horizontal")
		faixas := fs.Int("faixas", 12, "cena: número de faixas do perfil")
		sheet := fs.String("sheet", "", "spritesheet: tamanho do quadro WxH (ex.: 128x128)")
		quadros := fs.String("quadros", "", "pasta com quadros PNG/JPEG ordenados")
		loop := fs.Bool("loop", false, "animação: verifica fechamento de loop (quadro_N -> quadro_0) na auditoria temporal")
		alfaSombra := fs.Bool("permitir-alfa-sombra", false, "permite alfa parcial nos 20% inferiores (sombra de contato)")
		camadas := fs.String("camadas", "", "overlays PNG separados por vírgula empilhados sobre a base")
		normalMap := fs.String("normal-map", "", "mapa normal OpenGL (_n.png) para validar alfa 1:1 e +Y up / Z>0.5")
		mascara := fs.String("mascara", "", "máscara auxiliar (_pc.png / _m.png) para validar contenção no albedo")
		rampas := fs.String("rampas-isoladas", "", "paleta ou lista hex de cores reservadas para palette swap")
		mascaraRampa := fs.String("mascara-rampa", "", "máscara PNG onde as cores de --rampas-isoladas são permitidas")
		png := posicionalOpcional(fs, os.Args[2:])
		if png == "" && *quadros == "" {
			log.Fatal("informe a imagem ou --quadros <pasta>")
		}
		r, err := e.Checar(checar.Pedido{
			PNG: png, Tipo: *tipo, Realismo: *real, Paleta: *paleta, Painel: *painel, Zoom: *zoom,
			Frente: *frente, Fundo: *fundo, Foco: *foco, Perfil: *perfil, Faixas: *faixas,
			Sheet: *sheet, Quadros: *quadros, Loop: *loop,
			PermitirAlfaSombra: *alfaSombra, Camadas: listaCSV(*camadas),
			NormalMap: *normalMap, Mascara: *mascara,
			RampasIsoladas: *rampas, MascaraRampa: *mascaraRampa,
		})
		sair(r, err)
	case "normalizar":
		fs := flag.NewFlagSet("normalizar", flag.ExitOnError)
		paleta := fs.String("paleta", "", "paleta mestre (.gpl, .hex, .txt, .json, .png ou hex)")
		cores := fs.Int("cores", 0, "limite máximo de cores sem --paleta")
		limiar := fs.Float64("limiar", 6.0, "limiar ΔE76 de agrupamento sem --paleta")
		periodo := fs.String("periodo", "", "período explícito px ou px,py")
		tamanho := fs.String("tamanho", "", "tamanho alvo explícito WxH (pula detecção de período)")
		chromaKey := fs.String("chroma-key", "", "cor hex de fundo a remover a partir das bordas (ex.: #ff00ff)")
		chromaTol := fs.Float64("chroma-tol", 28.0, "tolerância ΔE76 do chroma-key")
		limpar := fs.Bool("limpar-furos", false, "fecha buracos internos de 1 px e remove órfãos")
		contorno := fs.String("contorno-seletivo", "", "cor hex do contorno seletivo nas bordas de sombra")
		compor := fs.String("compor", "", "camadas PNG separadas por vírgula compostas sobre a entrada antes do contorno")
		sheet := fs.String("sheet", "", "spritesheet: tamanho do quadro WxH para quantização conjunta em OKLab (e enquadramento por quadro)")
		enquadrar := fs.Bool("enquadrar", false, "expande canvas pré-animação em escala 1:1 (reframe; nunca reamostra)")
		escala := fs.Float64("escala", 0, "fator de escala do --enquadrar (1.0–3.0; padrão 1.5)")
		ancora := fs.String("ancora", "", "âncora do --enquadrar: centro | base | esquerda | direita | topo (padrão centro)")
		preench := fs.String("preenchimento", "", "preenchimento do --enquadrar: transparente | solido:#rrggbb | estender-borda (padrão transparente)")
		previa := fs.String("previa", "", "grava prévia ampliada nearest neighbor")
		in, out := doisPosicionais(fs, os.Args[2:])
		r, err := e.Normalizar(normalizar.Pedido{
			Entrada: in, Saida: out, Paleta: *paleta, Cores: *cores, Limiar: *limiar,
			Periodo: *periodo, Tamanho: *tamanho, ChromaKey: *chromaKey, ChromaTol: *chromaTol,
			LimparFuros: *limpar, ContornoSeletivo: *contorno, Compor: listaCSV(*compor),
			Sheet: *sheet, Enquadrar: *enquadrar, EnquadrarEscala: *escala,
			EnquadrarAncora: *ancora, EnquadrarPreenchimento: *preench, Previa: *previa,
		})
		sair(r, err)
	case "gerar":
		fs := flag.NewFlagSet("gerar", flag.ExitOnError)
		de := fs.String("de", "frente", "direção de origem (4 ou 8 direções conforme o modelo: costas, esquerda, frente, direita, costas_direita, frente_direita, frente_esquerda, costas_esquerda)")
		para := fs.String("para", "costas", "direção a gerar")
		tarefa := fs.String("tarefa", "direcao", "direcao | proximo_quadro | interpolar_keyframes")
		fim := fs.String("fim", "", "keyframe final (para --tarefa interpolar_keyframes)")
		pos := fs.Float64("pos", 0.5, "posição relativa em (0, 1) para interpolar_keyframes quando --quadros <= 1")
		quadros := fs.Int("quadros", 1, "quantidade de quadros intermediários em interpolar_keyframes")
		sementes := fs.Int("sementes", 1, "variantes (uma por semente)")
		passos := fs.Int("passos", 8, "passos de amostragem (8 é o padrão medido; mais passos não melhoram)")
		saida := fs.String("saida", "", "pasta de saída (padrão: a do PNG) ou, com uma semente, um arquivo .png")
		prefixo := fs.String("prefixo", "", "prefixo dos nomes na pasta (padrão: o nome do PNG)")
		recortar := fs.Bool("recortar", false, "grava a saída recortada pela silhueta, em escala nativa")
		espelhar := fs.Bool("espelhar", false, "com --para lateral ou diagonal simétrica, grava também a direção oposta espelhada")
		cfg := fs.Float64("cfg", 0, "escala de Classifier-Free Guidance (0 = padrão do modelo; 1 = desligado)")
		png := posicional(fs, os.Args[2:])
		if *tarefa == "interpolar_keyframes" || *fim != "" {
			r, err := e.InterpolarKeyframes(engine.PedidoKeyframes{Inicio: png, Fim: *fim, Direcao: *de, Pos: float32(*pos),
				Quadros: *quadros, Sementes: *sementes, Passos: *passos, Saida: *saida, Prefixo: *prefixo, Recortar: *recortar, CFG: float32(*cfg)})
			sair(r, err)
			return
		}
		r, err := e.Gerar(engine.PedidoGeracao{PNG: png, De: *de, Para: *para, Tarefa: *tarefa, Sementes: *sementes,
			Passos: *passos, Saida: *saida, Prefixo: *prefixo, Recortar: *recortar, Espelhar: *espelhar, CFG: float32(*cfg)})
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
	png := posicionalOpcional(fs, args)
	if png == "" {
		log.Fatal("informe o PNG")
	}
	return png
}

func posicionalOpcional(fs *flag.FlagSet, args []string) string {
	var png string
	if len(args) > 0 && len(args[0]) > 0 && args[0][0] != '-' {
		png, args = args[0], args[1:]
	}
	fs.Parse(args)
	if png == "" && fs.NArg() > 0 {
		png = fs.Arg(0)
	}
	return png
}

func doisPosicionais(fs *flag.FlagSet, args []string) (string, string) {
	var pos []string
	for len(args) > 0 && len(args[0]) > 0 && args[0][0] != '-' && len(pos) < 2 {
		pos = append(pos, args[0])
		args = args[1:]
	}
	fs.Parse(args)
	for i := 0; i < fs.NArg() && len(pos) < 2; i++ {
		pos = append(pos, fs.Arg(i))
	}
	if len(pos) < 2 {
		log.Fatal("informe entrada e saída (ex.: pixely normalizar entrada.jpg saida.png)")
	}
	return pos[0], pos[1]
}

func listaCSV(s string) []string {
	if strings.TrimSpace(s) == "" {
		return nil
	}
	var out []string
	for _, p := range strings.Split(s, ",") {
		if p = strings.TrimSpace(p); p != "" {
			out = append(out, p)
		}
	}
	return out
}

func sair(v any, err error) {
	if err != nil {
		log.Fatal(err)
	}
	b, _ := json.MarshalIndent(v, "", " ")
	fmt.Println(string(b))
}
