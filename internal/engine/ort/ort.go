// Package ort inicializa o ONNX Runtime (via github.com/yalue/onnxruntime_go) e roda as sessões do pixely.
//
// A biblioteca nativa vem, em ordem: da variável PIXELY_ORT_LIB; da cópia embutida (lib/libonnxruntime.so.zst,
// colocada por `make ort`), carregada por memfd no Linux, sem tocar o disco, ou extraída no cache do usuário nos
// outros sistemas; de caminhos comuns do sistema.
package ort

import (
	"crypto/sha256"
	"embed"
	"encoding/hex"
	"fmt"
	"os"
	"path/filepath"
	"runtime"
	"sync"

	ortgo "github.com/yalue/onnxruntime_go"

	"github.com/leonardo-moraes360/pixel-artist-skill/internal/models"
)

//go:embed lib
var lib embed.FS

var (
	iniUma  sync.Once
	iniErro error
	// Threads usadas por sessão (intra-op).
	Threads = 4
)

func nomeLib() string {
	switch runtime.GOOS {
	case "darwin":
		return "libonnxruntime.dylib"
	case "windows":
		return "onnxruntime.dll"
	}
	return "libonnxruntime.so"
}

// Iniciar prepara o ambiente do ONNX Runtime uma única vez.
func Iniciar() error {
	iniUma.Do(func() { iniErro = iniciar() })
	return iniErro
}

func iniciar() error {
	caminho := os.Getenv("PIXELY_ORT_LIB")
	if caminho == "" {
		if z, err := lib.ReadFile("lib/" + nomeLib() + ".zst"); err == nil {
			b, err := models.Descomprimir(z)
			if err != nil {
				return fmt.Errorf("descomprimir ONNX Runtime embutido: %w", err)
			}
			if caminho, err = carregarEmbutida(b); err != nil {
				return err
			}
		}
	}
	if caminho == "" {
		caminho = procurarNoSistema()
	}
	if caminho == "" {
		return fmt.Errorf("ONNX Runtime não encontrado: use um binário de release, rode `make ort` ou defina PIXELY_ORT_LIB")
	}
	ortgo.SetSharedLibraryPath(caminho)
	if err := ortgo.InitializeEnvironment(ortgo.WithLogLevelError()); err != nil {
		return fmt.Errorf("iniciar ONNX Runtime (%s): %w", caminho, err)
	}
	return nil
}

// extrairNoCache grava a biblioteca no cache do usuário (nome com o sha256) e confere o conteúdo a cada uso.
func extrairNoCache(b []byte) (string, error) {
	soma := sha256.Sum256(b)
	h := hex.EncodeToString(soma[:8])
	dir, err := os.UserCacheDir()
	if err != nil {
		dir = os.TempDir()
	}
	dir = filepath.Join(dir, "pixely", "ort-"+h)
	alvo := filepath.Join(dir, nomeLib())
	if atual, err := os.ReadFile(alvo); err == nil && sha256.Sum256(atual) == soma {
		return alvo, nil
	}
	if err := os.MkdirAll(dir, 0o700); err != nil {
		return "", err
	}
	tmp := alvo + ".tmp"
	if err := os.WriteFile(tmp, b, 0o600); err != nil {
		return "", err
	}
	return alvo, os.Rename(tmp, alvo)
}

func procurarNoSistema() string {
	padroes := []string{"/usr/lib/x86_64-linux-gnu/libonnxruntime.so*", "/usr/lib/aarch64-linux-gnu/libonnxruntime.so*",
		"/usr/local/lib/libonnxruntime.so*", "/usr/lib/libonnxruntime.so*", "/opt/homebrew/lib/libonnxruntime*.dylib",
		"/usr/local/lib/libonnxruntime*.dylib"}
	for _, p := range padroes {
		if m, _ := filepath.Glob(p); len(m) > 0 {
			return m[len(m)-1]
		}
	}
	return ""
}

// Sessao é uma sessão ONNX com nomes de entrada e saída fixos.
type Sessao struct {
	s        *ortgo.DynamicAdvancedSession
	entradas []string
	saidas   []string
	mu       sync.Mutex
}

// NovaSessao cria uma sessão a partir dos bytes do modelo.
func NovaSessao(modelo []byte, entradas, saidas []string) (*Sessao, error) {
	if err := Iniciar(); err != nil {
		return nil, err
	}
	op, err := ortgo.NewSessionOptions()
	if err != nil {
		return nil, err
	}
	defer op.Destroy()
	if err := op.SetIntraOpNumThreads(Threads); err != nil {
		return nil, err
	}
	if err := op.SetInterOpNumThreads(1); err != nil {
		return nil, err
	}
	s, err := ortgo.NewDynamicAdvancedSessionWithONNXData(modelo, entradas, saidas, op)
	if err != nil {
		return nil, err
	}
	return &Sessao{s: s, entradas: entradas, saidas: saidas}, nil
}

// Entrada é um tensor de entrada: float32 ou int64, com forma.
type Entrada struct {
	F32   []float32
	I64   []int64
	Forma []int64
}

// Saida é um tensor de saída float32.
type Saida struct {
	Dados []float32
	Forma []int64
}

// Rodar executa a sessão. As saídas são copiadas para memória Go.
func (s *Sessao) Rodar(ents ...Entrada) ([]Saida, error) {
	if len(ents) != len(s.entradas) {
		return nil, fmt.Errorf("esperava %d entradas, recebeu %d", len(s.entradas), len(ents))
	}
	vals := make([]ortgo.Value, len(ents))
	defer func() {
		for _, v := range vals {
			if v != nil {
				v.Destroy()
			}
		}
	}()
	for i, e := range ents {
		var err error
		if e.F32 != nil {
			vals[i], err = ortgo.NewTensor(ortgo.NewShape(e.Forma...), e.F32)
		} else {
			vals[i], err = ortgo.NewTensor(ortgo.NewShape(e.Forma...), e.I64)
		}
		if err != nil {
			return nil, fmt.Errorf("entrada %s: %w", s.entradas[i], err)
		}
	}
	outs := make([]ortgo.Value, len(s.saidas))
	s.mu.Lock()
	err := s.s.Run(vals, outs)
	s.mu.Unlock()
	defer func() {
		for _, v := range outs {
			if v != nil {
				v.Destroy()
			}
		}
	}()
	if err != nil {
		return nil, err
	}
	res := make([]Saida, len(outs))
	for i, v := range outs {
		t, ok := v.(*ortgo.Tensor[float32])
		if !ok {
			return nil, fmt.Errorf("saída %s não é float32", s.saidas[i])
		}
		d := t.GetData()
		res[i] = Saida{Dados: append([]float32(nil), d...), Forma: t.GetShape()}
	}
	return res, nil
}

// Fechar libera a sessão.
func (s *Sessao) Fechar() error { return s.s.Destroy() }
