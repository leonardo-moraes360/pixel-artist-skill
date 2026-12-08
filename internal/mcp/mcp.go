// Package mcp implementa o servidor MCP do pixely por stdio (JSON-RPC 2.0, uma mensagem por linha), no formato do
// MCP mínimo de experiments/gosto. Expõe as ferramentas do engine, a skill como recurso e como prompt.
package mcp

import (
	"bufio"
	"encoding/json"
	"fmt"
	"io"
	"log"
	"sync"

	"github.com/leonardo-moraes360/pixel-artist-skill/internal/engine"
	"github.com/leonardo-moraes360/pixel-artist-skill/internal/engine/checar"
	"github.com/leonardo-moraes360/pixel-artist-skill/internal/engine/gerador"
	"github.com/leonardo-moraes360/pixel-artist-skill/internal/engine/normalizar"
	"github.com/leonardo-moraes360/pixel-artist-skill/internal/models"
)

// VersaoProtocolo padrão (ecoa a do cliente quando ele envia uma).
const VersaoProtocolo = "2025-06-18"

const uriSkill = "skill://pixel-artist/SKILL.md"

// Servidor responde às mensagens do cliente.
type Servidor struct {
	Engine *engine.Engine
	Versao string
	Log    *log.Logger
	mu     sync.Mutex
	saida  *json.Encoder
}

type mensagem struct {
	JSONRPC string          `json:"jsonrpc"`
	ID      json.RawMessage `json:"id,omitempty"`
	Method  string          `json:"method"`
	Params  json.RawMessage `json:"params,omitempty"`
}

type erroRPC struct {
	Code    int    `json:"code"`
	Message string `json:"message"`
}

// Servir lê mensagens de r até EOF e escreve as respostas em w.
func (s *Servidor) Servir(r io.Reader, w io.Writer) error {
	s.saida = json.NewEncoder(w)
	sc := bufio.NewScanner(r)
	sc.Buffer(make([]byte, 1<<20), 64<<20)
	for sc.Scan() {
		linha := sc.Bytes()
		if len(linha) == 0 {
			continue
		}
		var m mensagem
		if err := json.Unmarshal(linha, &m); err != nil {
			s.responder(json.RawMessage("null"), nil, &erroRPC{-32700, "JSON inválido"})
			continue
		}
		if m.Method == "" {
			if len(m.ID) > 0 {
				s.responder(m.ID, nil, &erroRPC{-32600, "requisição inválida"})
			}
			continue
		}
		if len(m.ID) == 0 { // notificação: sem resposta
			continue
		}
		res, e := s.tratar(m)
		s.responder(m.ID, res, e)
	}
	return sc.Err()
}

func (s *Servidor) responder(id json.RawMessage, res any, e *erroRPC) {
	s.mu.Lock()
	defer s.mu.Unlock()
	msg := map[string]any{"jsonrpc": "2.0", "id": id}
	if e != nil {
		msg["error"] = e
	} else {
		msg["result"] = res
	}
	if err := s.saida.Encode(msg); err != nil && s.Log != nil {
		s.Log.Printf("escrever resposta: %v", err)
	}
}

func (s *Servidor) tratar(m mensagem) (any, *erroRPC) {
	switch m.Method {
	case "initialize":
		var p struct {
			ProtocolVersion string `json:"protocolVersion"`
		}
		if len(m.Params) > 0 {
			if err := json.Unmarshal(m.Params, &p); err != nil {
				return nil, &erroRPC{-32602, "parâmetros inválidos"}
			}
		}
		v := p.ProtocolVersion
		if v == "" {
			v = VersaoProtocolo
		}
		return map[string]any{
			"protocolVersion": v,
			"capabilities":    map[string]any{"tools": map[string]any{}, "resources": map[string]any{}, "prompts": map[string]any{}},
			"serverInfo":      map[string]any{"name": "pixely", "version": s.Versao},
			"instructions": "pixely: crítico e revisor de pixel art e gerador de direções/quadros. Use revisar_sprite em cada " +
				"asset da skill pixel-artist e siga a regra de cada defeito confirmado. A skill completa está no recurso " + uriSkill + ".",
		}, nil
	case "ping":
		return map[string]any{}, nil
	case "tools/list":
		return map[string]any{"tools": ferramentas()}, nil
	case "tools/call":
		var p struct {
			Name      string          `json:"name"`
			Arguments json.RawMessage `json:"arguments"`
		}
		if err := json.Unmarshal(m.Params, &p); err != nil {
			return nil, &erroRPC{-32602, "parâmetros inválidos"}
		}
		return s.chamar(p.Name, p.Arguments), nil
	case "resources/list":
		return map[string]any{"resources": []map[string]any{{"uri": uriSkill, "name": "pixel-artist (SKILL.md)",
			"description": "A skill pixel-artist completa", "mimeType": "text/markdown"}}}, nil
	case "resources/read":
		var p struct {
			URI string `json:"uri"`
		}
		if err := json.Unmarshal(m.Params, &p); err != nil {
			return nil, &erroRPC{-32602, "parâmetros inválidos"}
		}
		if p.URI != uriSkill {
			return nil, &erroRPC{-32002, "recurso não encontrado: " + p.URI}
		}
		t, err := models.Texto("SKILL.md")
		if err != nil {
			return nil, &erroRPC{-32603, err.Error()}
		}
		return map[string]any{"contents": []map[string]any{{"uri": uriSkill, "mimeType": "text/markdown", "text": t}}}, nil
	case "prompts/list":
		return map[string]any{"prompts": []map[string]any{{"name": "pixel-artist",
			"description": "Carrega a skill pixel-artist (pixel art para jogos) na conversa"}}}, nil
	case "prompts/get":
		t, err := models.Texto("SKILL.md")
		if err != nil {
			return nil, &erroRPC{-32603, err.Error()}
		}
		return map[string]any{"description": "Skill pixel-artist", "messages": []map[string]any{
			{"role": "user", "content": map[string]any{"type": "text", "text": t}}}}, nil
	}
	return nil, &erroRPC{-32601, "método desconhecido: " + m.Method}
}

func texto(v any, erro bool) map[string]any {
	var t string
	if s, ok := v.(string); ok {
		t = s
	} else {
		b, _ := json.MarshalIndent(v, "", " ")
		t = string(b)
	}
	return map[string]any{"content": []map[string]any{{"type": "text", "text": t}}, "isError": erro}
}

func (s *Servidor) chamar(nome string, args json.RawMessage) map[string]any {
	falha := func(err error) map[string]any { return texto(fmt.Sprintf("erro: %v", err), true) }
	if len(args) == 0 {
		args = json.RawMessage("{}")
	}
	switch nome {
	case "revisar_sprite":
		var q engine.PedidoRevisao
		if err := json.Unmarshal(args, &q); err != nil {
			return falha(err)
		}
		r, err := s.Engine.Revisar(q)
		if err != nil {
			return falha(err)
		}
		return texto(r, false)
	case "gerar_direcao", "proximo_quadro":
		var q engine.PedidoGeracao
		var extra struct {
			Direcao string `json:"direcao"`
		}
		if err := json.Unmarshal(args, &q); err != nil {
			return falha(err)
		}
		if err := json.Unmarshal(args, &extra); err != nil {
			return falha(err)
		}
		if nome == "proximo_quadro" {
			q.Tarefa, q.De, q.Para = "proximo_quadro", extra.Direcao, extra.Direcao
		} else {
			q.Tarefa = "direcao"
		}
		r, err := s.Engine.Gerar(q)
		if err != nil {
			return falha(err)
		}
		return texto(r, false)
	case "interpolar_keyframes":
		var q engine.PedidoKeyframes
		if err := json.Unmarshal(args, &q); err != nil {
			return falha(err)
		}
		r, err := s.Engine.InterpolarKeyframes(q)
		if err != nil {
			return falha(err)
		}
		return texto(r, false)
	case "checar_sprite":
		var q checar.Pedido
		if err := json.Unmarshal(args, &q); err != nil {
			return falha(err)
		}
		r, err := s.Engine.Checar(q)
		if err != nil {
			return falha(err)
		}
		return texto(r, false)
	case "normalizar_sprite":
		var q normalizar.Pedido
		if err := json.Unmarshal(args, &q); err != nil {
			return falha(err)
		}
		r, err := s.Engine.Normalizar(q)
		if err != nil {
			return falha(err)
		}
		return texto(r, false)
	case "licencas":
		var partes []string
		for _, n := range []string{"LICENCAS.md", "MODEL_CARD.md", "ATRIBUICOES.md"} {
			if t, err := models.Texto(n); err == nil {
				partes = append(partes, t)
			}
		}
		if len(partes) == 0 {
			return falha(models.ErrSemModelos)
		}
		out := ""
		for _, p := range partes {
			out += p + "\n\n"
		}
		return texto(out, false)
	}
	return texto("ferramenta desconhecida: "+nome, true)
}

func ferramentas() []map[string]any {
	lado := gerador.Lado
	dirs := gerador.Direcoes
	temKeyframes := false
	if m, err := models.Metadados(); err == nil && m != nil {
		if m.Gerador.Lado > 0 {
			lado = m.Gerador.Lado
		}
		if m.Gerador.NDirs >= len(gerador.Direcoes8) {
			dirs = gerador.Direcoes8
		}
		temKeyframes = m.Gerador.Keyframes
	}
	str := func(desc string) map[string]any { return map[string]any{"type": "string", "description": desc} }
	inteiro := func(desc string, min, max int) map[string]any {
		return map[string]any{"type": "integer", "description": desc, "minimum": min, "maximum": max}
	}
	enum := func(desc string, vals []string) map[string]any {
		return map[string]any{"type": "string", "description": desc, "enum": vals}
	}
	lista := []map[string]any{
		{
			"name": "revisar_sprite",
			"description": "Revisa um sprite com o crítico do pixely (12 defeitos, mapa por pixel) em 3 camadas: hipóteses, " +
				"correção contrafactual na região e invariância. Devolve só defeitos confirmados ou estáveis, com região, " +
				"evidência e a regra da skill. Corrija os 'confirmada'; trate 'apenas_modelo' como dica; ignore 'invalidada' e 'instavel'. " +
				"'limpo_antes' (0 a 1) mede higiene, não qualidade: não use como nota nem compare entre estilos. " +
				"'probabilidades' e 'abaixo_do_limiar' mostram onde o crítico desconfia sem afirmar defeito; " +
				"'categoria' e 'modo' são informativos (ver 'confianca') e não mudam a revisão.",
			"inputSchema": map[string]any{"type": "object", "required": []string{"png"}, "properties": map[string]any{
				"png":       str("caminho absoluto da imagem (PNG ou JPEG)"),
				"realismo":  enum("nível de realismo pedido à skill (hiper-realista e hiper_realista são o mesmo)", engine.RealismosAceitos),
				"paleta":    str("opcional: paleta mestre (.gpl, .hex, .txt, .json, .png ou hex separados por vírgula) para medir conformidade de cores"),
				"ref":       str("opcional: imagem ou pasta de referências aprovadas para leitura relativa (§8, devolve comparacao_ref)"),
				"corrigido": str("opcional: caminho para gravar a imagem com as correções confirmadas"),
				"painel":    str("opcional: caminho para gravar o painel original | mapa | corrigida"),
			}},
		},
		{
			"name": "checar_sprite",
			"description": "Roda os checks determinísticos da §8 da skill pixel-artist sem precisar de Python: alfa binário " +
				"(com modo permitir_alfa_sombra para sombras de pés), buracos internos (e fechamento raio 2), cantos em L, " +
				"isolados, borda cortada, aderência à paleta mestre (.gpl/.hex/.json/.png), painel cor | silhueta | cinza, " +
				"checks de cena (tipo='cena'), spritesheet/quadros (sheet='WxH' ou quadros='pasta/') com auditoria temporal " +
				"(flicker_paleta, estabilidade_area, estabilidade_altura, deriva_pivo e fechamento_loop com loop=true) e " +
				"auditoria modular (tipo='peca', camadas, normal_map OpenGL, mascara e rampas_isoladas para palette swap).",
			"inputSchema": map[string]any{"type": "object", "properties": map[string]any{
				"png":                  str("caminho absoluto da imagem (PNG ou JPEG); opcional se quadros for informado"),
				"tipo":                 enum("tipo de asset ('peca' para peça modular isolada: dispensa piso de 10% e checa 4–12 cores)", []string{"sprite", "cena", "tile", "prop", "efeito", "peca"}),
				"realismo":             enum("nível de realismo (usado nas faixas de detalhe de cena)", engine.RealismosAceitos),
				"paleta":               str("opcional: paleta mestre (.gpl, .hex, .txt, .json, .png ou hex separados por vírgula)"),
				"painel":               str("opcional: caminho para gravar o painel cor | silhueta | cinza"),
				"zoom":                 inteiro("fator de ampliação nearest neighbor do painel (padrão 4)", 1, 16),
				"frente":               str("cena: faixa vertical 'y0,y1' do primeiro plano"),
				"fundo":                str("cena: caixa 'x0,y0,x1,y1' do plano distante"),
				"foco":                 str("cena: caixa 'x0,y0,x1,y1' do ponto focal"),
				"perfil":               map[string]any{"type": "boolean", "description": "cena: mede detalhe por faixa horizontal e maior salto em log2"},
				"faixas":               inteiro("cena: número de faixas do perfil (padrão 12)", 2, 64),
				"sheet":                str("spritesheet: tamanho de cada quadro na grade, 'WxH' (ex.: 128x128); ativa auditoria temporal"),
				"quadros":              str("animação: pasta com quadros PNG/JPEG ordenados para checar pivô, paleta e auditoria temporal"),
				"loop":                 map[string]any{"type": "boolean", "description": "animação: verifica fechamento de loop (quadro_N -> quadro_0) junto com sheet ou quadros"},
				"permitir_alfa_sombra": map[string]any{"type": "boolean", "description": "permite alfa parcial nos 20% inferiores da silhueta (sombra de contato)"},
				"camadas":              map[string]any{"type": "array", "items": map[string]any{"type": "string"}, "description": "opcional: caminhos absolutos das camadas sobrepostas ao png base (auditoria inter-camadas)"},
				"normal_map":           str("opcional: caminho do mapa normal OpenGL (_n.png) para validar dimensões, alfa 1:1 e +Y up / Z>0.5"),
				"mascara":              str("opcional: caminho da máscara auxiliar (_pc.png / _m.png) para validar contenção no albedo"),
				"rampas_isoladas":      str("opcional: paleta ou lista hex de cores reservadas para palette swap"),
				"mascara_rampa":        str("opcional: máscara PNG onde cores de rampas_isoladas são permitidas (sem ela, acusa qualquer ocorrência)"),
			}},
		},
		{
			"name": "normalizar_sprite",
			"description": "Recupera a grade de pixel de uma imagem (PNG ou JPEG) com pixels falsos (difusão, upscale, JPEG) " +
				"ou encaixa no tamanho alvo (WxH), com mediana do miolo, alfa binário, chroma-key opcional, quantização " +
				"perceptual CIELAB (ou paleta mestre conjunta em OKLab para spritesheets com sheet='WxH'), composição " +
				"opcional de camadas antes do contorno seletivo e enquadramento pré-animação 1:1 sem reamostrar " +
				"(enquadrar, devolvendo offset_x/offset_y), sem depender de Python.",
			"inputSchema": map[string]any{"type": "object", "required": []string{"entrada", "saida"}, "properties": map[string]any{
				"entrada":                 str("caminho absoluto da imagem de entrada (PNG ou JPEG)"),
				"saida":                   str("caminho absoluto do PNG nativo de saída"),
				"paleta":                  str("opcional: paleta mestre (.gpl, .hex, .txt, .json, .png ou hex separados por vírgula)"),
				"cores":                   inteiro("limite máximo de cores quando não houver paleta", 2, 256),
				"limiar":                  map[string]any{"type": "number", "description": "limiar ΔE76 de agrupamento sem paleta (padrão 6.0)"},
				"periodo":                 str("opcional: período explícito 'px' ou 'px,py'"),
				"tamanho":                 str("opcional: tamanho alvo explícito 'WxH' (pula detecção de período)"),
				"chroma_key":              str("opcional: cor hex de fundo a remover a partir das bordas (ex.: '#ff00ff')"),
				"chroma_tol":              map[string]any{"type": "number", "description": "tolerância ΔE76 do chroma-key (padrão 28.0)"},
				"limpar_furos":            map[string]any{"type": "boolean", "description": "fecha buracos internos de 1 px e remove órfãos isolados"},
				"contorno_seletivo":       str("opcional: cor hex para aplicar contorno seletivo nas bordas de sombra (baixo/direita)"),
				"compor":                  map[string]any{"type": "array", "items": map[string]any{"type": "string"}, "description": "opcional: camadas PNG alinhadas compostas sobre a entrada antes de limpar/contornar"},
				"sheet":                   str("opcional: tamanho de cada quadro 'WxH' para extrair paleta mestre unificada em OKLab sobre toda a folha (e enquadrar por quadro)"),
				"enquadrar":               map[string]any{"type": "boolean", "description": "ativa enquadramento pré-animação (reframe) em escala nativa 1:1 sem reamostrar, devolvendo offset_x/offset_y"},
				"enquadrar_escala":        map[string]any{"type": "number", "description": "fator de expansão do enquadrar (1.0 a 3.0; padrão 1.5)", "minimum": 1.0, "maximum": 3.0},
				"enquadrar_ancora":        enum("âncora do enquadrar (padrão centro; base para pulo; esquerda/direita oposto ao golpe)", []string{"centro", "base", "esquerda", "direita", "topo"}),
				"enquadrar_preenchimento": str("preenchimento do enquadrar: 'transparente' (padrão), 'solido:#rrggbb' ou 'estender-borda'"),
				"previa":                  str("opcional: caminho para gravar prévia ampliada nearest neighbor"),
			}},
		},
		{
			"name": "gerar_direcao",
			"description": fmt.Sprintf("Gera outra direção do mesmo sprite, na paleta da entrada. Só aceita sprites de até %dx%d em escala "+
				"nativa e funciona melhor com 48 a %d px de altura; não reduza um sprite maior para caber. Treinado em LPC + "+
				"sprites de jogos abertos: fora desse estilo o resultado ainda é fraco; revise antes de usar. A saída volta "+
				"no tamanho e na posição da entrada (recortar=true para a saída recortada) e o JSON descreve cada arquivo.", lado, lado, lado-2),
			"inputSchema": map[string]any{"type": "object", "required": []string{"png", "de", "para"}, "properties": map[string]any{
				"png":      str("caminho absoluto do PNG de origem"),
				"de":       enum("direção do sprite de origem", dirs),
				"para":     enum("direção a gerar", dirs),
				"sementes": inteiro("variantes a gerar (uma por semente)", 1, 16),
				"passos":   inteiro("passos de amostragem (padrão 8, medido; mais passos não melhoram)", 1, 64),
				"saida":    str("pasta de saída (padrão: a do PNG) ou, com uma semente, um arquivo .png"),
				"prefixo":  str("opcional: prefixo dos nomes na pasta (padrão: o nome do PNG de origem)"),
				"recortar": map[string]any{"type": "boolean", "description": "grava a saída recortada pela silhueta, em escala nativa"},
				"espelhar": map[string]any{"type": "boolean", "description": "com para lateral ou diagonal simétrica, grava também a direção oposta espelhada"},
				"cfg":      map[string]any{"type": "number", "description": "escala opcional de Classifier-Free Guidance (0 = padrão do modelo; 1 = desligado)"},
			}},
		},
		{
			"name":        "proximo_quadro",
			"description": fmt.Sprintf("Gera o próximo quadro de animação do sprite, na mesma direção e paleta (mesmos limites de gerar_direcao: até %dx%d em escala nativa).", lado, lado),
			"inputSchema": map[string]any{"type": "object", "required": []string{"png", "direcao"}, "properties": map[string]any{
				"png":      str("caminho absoluto do PNG do quadro atual"),
				"direcao":  enum("direção do sprite", dirs),
				"sementes": inteiro("variantes a gerar", 1, 16),
				"passos":   inteiro("passos de amostragem (padrão 8, medido; mais passos não melhoram)", 1, 64),
				"saida":    str("pasta de saída (padrão: a do PNG) ou, com uma semente, um arquivo .png"),
				"prefixo":  str("opcional: prefixo dos nomes na pasta (padrão: o nome do PNG de origem)"),
				"recortar": map[string]any{"type": "boolean", "description": "grava a saída recortada pela silhueta, em escala nativa"},
				"cfg":      map[string]any{"type": "number", "description": "escala opcional de Classifier-Free Guidance (0 = padrão do modelo; 1 = desligado)"},
			}},
		},
		{
			"name":        "licencas",
			"description": "Licenças, atribuições dos datasets e model card dos modelos embutidos.",
			"inputSchema": map[string]any{"type": "object", "properties": map[string]any{}},
		},
	}
	if temKeyframes {
		lista = append(lista, map[string]any{
			"name":        "interpolar_keyframes",
			"description": fmt.Sprintf("Gera quadros intermediários entre dois keyframes (inicio e fim) na mesma direção e paleta unida (até %dx%d em escala nativa).", lado, lado),
			"inputSchema": map[string]any{"type": "object", "required": []string{"inicio", "fim", "direcao"}, "properties": map[string]any{
				"inicio":   str("caminho absoluto do PNG do keyframe inicial (t=0)"),
				"fim":      str("caminho absoluto do PNG do keyframe final (t=1; passe igual a inicio para fechar loop)"),
				"direcao":  enum("direção do sprite", dirs),
				"pos":      map[string]any{"type": "number", "description": "posição relativa em (0, 1) quando quadros <= 1 (padrão 0.5)"},
				"quadros":  inteiro("quantidade de quadros intermediários igualmente espaçados (1 a 16)", 1, 16),
				"sementes": inteiro("variantes a gerar por quadro", 1, 16),
				"passos":   inteiro("passos de amostragem (padrão 8)", 1, 64),
				"saida":    str("pasta de saída (padrão: a do keyframe inicial) ou arquivo .png (com 1 quadro e 1 semente)"),
				"prefixo":  str("opcional: prefixo dos nomes na pasta"),
				"recortar": map[string]any{"type": "boolean", "description": "grava a saída recortada pela silhueta, em escala nativa"},
				"cfg":      map[string]any{"type": "number", "description": "escala opcional de Classifier-Free Guidance (0 = padrão do modelo; 1 = desligado)"},
			}},
		})
	}
	return lista
}
