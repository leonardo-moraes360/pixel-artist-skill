package mcp

import (
	"bytes"
	"encoding/json"
	"strings"
	"testing"

	"github.com/leonardo-moraes360/pixel-artist-skill/internal/engine"
)

func conversa(t *testing.T, msgs ...string) []map[string]any {
	t.Helper()
	s := &Servidor{Engine: engine.Novo(nil), Versao: "teste"}
	var out bytes.Buffer
	if err := s.Servir(strings.NewReader(strings.Join(msgs, "\n")+"\n"), &out); err != nil {
		t.Fatal(err)
	}
	var res []map[string]any
	for _, l := range strings.Split(strings.TrimSpace(out.String()), "\n") {
		var m map[string]any
		if err := json.Unmarshal([]byte(l), &m); err != nil {
			t.Fatalf("resposta inválida %q", l)
		}
		res = append(res, m)
	}
	return res
}

func TestProtocolo(t *testing.T) {
	r := conversa(t,
		`{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-03-26"}}`,
		`{"jsonrpc":"2.0","method":"notifications/initialized"}`,
		`{"jsonrpc":"2.0","id":2,"method":"tools/list"}`,
		`{"jsonrpc":"2.0","id":3,"method":"nao/existe"}`,
		`isto não é json`,
		`{"jsonrpc":"2.0","id":4,"method":"tools/call","params":{"name":"revisar_sprite","arguments":{"png":"/nao/existe.png"}}}`,
		`{"jsonrpc":"2.0","id":5,"method":"prompts/list"}`,
	)
	if len(r) != 6 {
		t.Fatalf("esperava 6 respostas (notificação não responde), veio %d", len(r))
	}
	if v := r[0]["result"].(map[string]any)["protocolVersion"]; v != "2025-03-26" {
		t.Errorf("não ecoou a versão do cliente: %v", v)
	}
	if n := len(r[1]["result"].(map[string]any)["tools"].([]any)); n != 4 {
		t.Errorf("%d ferramentas", n)
	}
	if c := r[2]["error"].(map[string]any)["code"].(float64); c != -32601 {
		t.Errorf("método desconhecido: código %v", c)
	}
	if c := r[3]["error"].(map[string]any)["code"].(float64); c != -32700 {
		t.Errorf("JSON inválido: código %v", c)
	}
	if e := r[4]["result"].(map[string]any)["isError"]; e != true {
		t.Errorf("arquivo inexistente deveria dar isError")
	}
}
