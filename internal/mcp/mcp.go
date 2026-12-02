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
		json.Unmarshal(m.Params, &p)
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
		json.Unmarshal(m.Params, &p)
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
		json.Unmarshal(args, &extra)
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
	dirs := []string{"costas", "esquerda", "frente", "direita"}
	str := func(desc string) map[string]any { return map[string]any{"type": "string", "description": desc} }
	inteiro := func(desc string, min, max int) map[string]any {
		return map[string]any{"type": "integer", "description": desc, "minimum": min, "maximum": max}
	}
	enum := func(desc string, vals []string) map[string]any {
		return map[string]any{"type": "string", "description": desc, "enum": vals}
	}
	return []map[string]any{
		{
			"name": "revisar_sprite",
			"description": "Revisa um sprite com o crítico do pixely (12 defeitos, mapa por pixel) em 3 camadas: hipóteses, " +
				"correção contrafactual na região e invariância. Devolve só defeitos confirmados ou estáveis, com região, " +
				"evidência e a regra da skill. Corrija os 'confirmada'; trate 'apenas_modelo' como dica; ignore 'invalidada' e 'instavel'. " +
				"'limpo_antes' (0 a 1) mede higiene, não qualidade: não use como nota nem compare entre estilos. " +
				"'probabilidades' e 'abaixo_do_limiar' mostram onde o crítico desconfia sem afirmar defeito; " +
				"'categoria' e 'modo' são informativos (ver 'confianca') e não mudam a revisão.",
			"inputSchema": map[string]any{"type": "object", "required": []string{"png"}, "properties": map[string]any{
				"png":       str("caminho absoluto do PNG"),
				"realismo":  enum("nível de realismo pedido à skill (hiper-realista e hiper_realista são o mesmo)", engine.RealismosAceitos),
				"corrigido": str("opcional: caminho para gravar a imagem com as correções confirmadas"),
				"painel":    str("opcional: caminho para gravar o painel original | mapa | corrigida"),
			}},
		},
		{
			"name": "gerar_direcao",
			"description": "Gera outra direção do mesmo sprite, na paleta da entrada. Só aceita sprites de até 64x64 em escala " +
				"nativa e funciona melhor com 48 a 62 px de altura; não reduza um sprite maior para caber. Treinado em LPC + " +
				"sprites de jogos abertos: fora desse estilo o resultado ainda é fraco; revise antes de usar. A saída volta " +
				"no tamanho e na posição da entrada (recortar=true para a saída recortada) e o JSON descreve cada arquivo.",
			"inputSchema": map[string]any{"type": "object", "required": []string{"png", "de", "para"}, "properties": map[string]any{
				"png":      str("caminho absoluto do PNG de origem"),
				"de":       enum("direção do sprite de origem", dirs),
				"para":     enum("direção a gerar", dirs),
				"sementes": inteiro("variantes a gerar (uma por semente)", 1, 16),
				"passos":   inteiro("passos de amostragem (padrão 8, medido; mais passos não melhoram)", 1, 64),
				"saida":    str("pasta de saída (padrão: a do PNG) ou, com uma semente, um arquivo .png"),
				"prefixo":  str("opcional: prefixo dos nomes na pasta (padrão: o nome do PNG de origem)"),
				"recortar": map[string]any{"type": "boolean", "description": "grava a saída recortada pela silhueta, em escala nativa"},
			}},
		},
		{
			"name":        "proximo_quadro",
			"description": "Gera o próximo quadro de animação do sprite, na mesma direção e paleta (mesmos limites de gerar_direcao: até 64x64 em escala nativa).",
			"inputSchema": map[string]any{"type": "object", "required": []string{"png", "direcao"}, "properties": map[string]any{
				"png":      str("caminho absoluto do PNG do quadro atual"),
				"direcao":  enum("direção do sprite", dirs),
				"sementes": inteiro("variantes a gerar", 1, 16),
				"passos":   inteiro("passos de amostragem (padrão 8, medido; mais passos não melhoram)", 1, 64),
				"saida":    str("pasta de saída (padrão: a do PNG) ou, com uma semente, um arquivo .png"),
				"prefixo":  str("opcional: prefixo dos nomes na pasta (padrão: o nome do PNG de origem)"),
				"recortar": map[string]any{"type": "boolean", "description": "grava a saída recortada pela silhueta, em escala nativa"},
			}},
		},
		{
			"name":        "licencas",
			"description": "Licenças, atribuições dos datasets e model card dos modelos embutidos.",
			"inputSchema": map[string]any{"type": "object", "properties": map[string]any{}},
		},
	}
}
