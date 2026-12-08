package mcp

import (
	"bytes"
	"encoding/json"
	"fmt"
	"path/filepath"
	"strings"
	"testing"

	"github.com/leonardo-moraes360/pixel-artist-skill/internal/engine"
	"github.com/leonardo-moraes360/pixel-artist-skill/internal/engine/imagem"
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
	if n := len(r[1]["result"].(map[string]any)["tools"].([]any)); n != 6 {
		t.Errorf("esperava 6 ferramentas, veio %d", n)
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

func TestFerramentasChecarENormalizar(t *testing.T) {
	dir := t.TempDir()
	img := imagem.Nova(16, 16)
	for y := 4; y < 12; y++ {
		for x := 4; x < 12; x++ {
			p := img.I(y, x)
			img.Pix[p], img.Pix[p+1], img.Pix[p+2], img.Pix[p+3] = 200, 140, 90, 255
		}
	}
	inPath := filepath.Join(dir, "in.png")
	outPath := filepath.Join(dir, "out.png")
	if err := img.Gravar(inPath); err != nil {
		t.Fatal(err)
	}
	inJSON, _ := json.Marshal(inPath)
	outJSON, _ := json.Marshal(outPath)
	r := conversa(t,
		fmt.Sprintf(`{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"checar_sprite","arguments":{"png":%s,"paleta":"#c88c5a"}}}`, inJSON),
		fmt.Sprintf(`{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"normalizar_sprite","arguments":{"entrada":%s,"saida":%s,"tamanho":"8x8","paleta":"#c88c5a"}}}`, inJSON, outJSON),
	)
	if len(r) != 2 {
		t.Fatalf("esperava 2 respostas, veio %d", len(r))
	}
	for i, resp := range r {
		if resp["result"].(map[string]any)["isError"] == true {
			t.Fatalf("chamada %d retornou erro: %v", i, resp)
		}
	}
}

func TestFerramentasAnimacaoFase1MCP(t *testing.T) {
	dir := t.TempDir()
	// Cria spritesheet 2 quadros 16x16 com leve variação de cor para testar normalizar_sprite (sheet + enquadrar)
	// seguido de checar_sprite (sheet + loop).
	sheet := imagem.Nova(16, 32)
	for f := 0; f < 2; f++ {
		ox := f * 16
		for y := 4; y < 14; y++ {
			for x := 4; x < 12; x++ {
				p := sheet.I(y, ox+x)
				sheet.Pix[p], sheet.Pix[p+1], sheet.Pix[p+2], sheet.Pix[p+3] = uint8(190+f*3), 120, 80, 255
			}
		}
	}
	inPath := filepath.Join(dir, "sheet.png")
	outPath := filepath.Join(dir, "sheet_ok.png")
	if err := sheet.Gravar(inPath); err != nil {
		t.Fatal(err)
	}
	inJSON, _ := json.Marshal(inPath)
	outJSON, _ := json.Marshal(outPath)
	r := conversa(t,
		fmt.Sprintf(`{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"normalizar_sprite","arguments":{"entrada":%s,"saida":%s,"sheet":"16x16","cores":1,"enquadrar":true,"enquadrar_escala":1.5,"enquadrar_ancora":"base"}}}`, inJSON, outJSON),
		fmt.Sprintf(`{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"checar_sprite","arguments":{"png":%s,"sheet":"24x24","loop":true}}}`, outJSON),
	)
	if len(r) != 2 {
		t.Fatalf("esperava 2 respostas, veio %d", len(r))
	}
	for i, resp := range r {
		if resp["result"].(map[string]any)["isError"] == true {
			t.Fatalf("chamada %d retornou erro: %v", i, resp)
		}
	}
	txt := r[1]["result"].(map[string]any)["content"].([]any)[0].(map[string]any)["text"].(string)
	if !strings.Contains(txt, `"fechamento_loop"`) || !strings.Contains(txt, `"flicker_paleta"`) {
		t.Errorf("resposta MCP de checar_sprite sem campos temporais/loop: %s", txt)
	}
}
