// Package models embute os modelos ONNX do pixely (crítico, categoria e gerador), os metadados, as atribuições, o
// model card e o SKILL.md da skill. Os arquivos de `dados/` não são versionados: `make modelos` os baixa da Release
// (sha256 em MANIFESTO) e o build os embute. Sem eles, o binário compila, mas as ferramentas de modelo dão erro claro.
package models

import (
	"bytes"
	"embed"
	"encoding/json"
	"fmt"
	"io"
	"io/fs"
	"sync"

	"github.com/klauspost/compress/zstd"
)

//go:embed dados
var dados embed.FS

// Meta é o meta.json do pacote exportado por `exportar.py`.
type Meta struct {
	Critico struct {
		Defeitos     []string `json:"defeitos"`
		Condicoes    []string `json:"condicoes"`
		Mapa         bool     `json:"mapa"`
		CriticCanvas int      `json:"critic_canvas"`
		Versao       string   `json:"versao"`
	} `json:"critico"`
	Categoria struct {
		Categorias []string `json:"categorias"`
		Modos      []string `json:"modos"`
		CatCanvas  int      `json:"cat_canvas"`
	} `json:"categoria"`
	// Gerador: Paleta = saída por índice da paleta da origem (g04 em diante), com as entradas `pal` e `pm`.
	// CFG = modelo treinado com dropout de condição (g08 em diante), com a entrada `dc`.
	// Lado = lado do canvas (padrão 64; v2: 96 ou 128); NDirs = 4 ou 8; Keyframes = modo interpolar_keyframes (`src2`, `pos`).
	Gerador struct {
		Paleta    bool     `json:"paleta"`
		CFG       bool     `json:"cfg"`
		CFGPadrao float32  `json:"cfg_padrao"`
		Lado      int      `json:"lado"`
		NDirs     int      `json:"n_dirs"`
		Escala    int      `json:"escala"`
		Keyframes bool     `json:"keyframes"`
		Entradas  []string `json:"entradas"`
	} `json:"gerador"`
	Formatos map[string]string `json:"formatos"`
	Versao   map[string]string `json:"versao"`
}

// Nomes dos modelos no pacote.
const (
	Critico   = "critico"
	Categoria = "categoria"
	Gerador   = "gerador"
)

var (
	metaUma  sync.Once
	meta     *Meta
	metaErro error
)

// ErrSemModelos indica um binário compilado sem os dados (rode `make modelos` antes do build).
var ErrSemModelos = fmt.Errorf("binário sem modelos embutidos: rode `make modelos` e compile de novo")

// Disponivel diz se os modelos foram embutidos.
func Disponivel() bool {
	_, err := fs.Stat(dados, "dados/meta.json")
	return err == nil
}

// Metadados devolve o meta.json.
func Metadados() (*Meta, error) {
	metaUma.Do(func() {
		b, err := dados.ReadFile("dados/meta.json")
		if err != nil {
			metaErro = ErrSemModelos
			return
		}
		meta = &Meta{}
		metaErro = json.Unmarshal(b, meta)
	})
	return meta, metaErro
}

// ONNX devolve os bytes do modelo (descomprime `<nome>.onnx.zst`, ou lê `<nome>.onnx`).
func ONNX(nome string) ([]byte, error) {
	if b, err := dados.ReadFile("dados/" + nome + ".onnx"); err == nil {
		return b, nil
	}
	z, err := dados.ReadFile("dados/" + nome + ".onnx.zst")
	if err != nil {
		return nil, ErrSemModelos
	}
	return Descomprimir(z)
}

// Descomprimir descomprime zstd em memória.
func Descomprimir(z []byte) ([]byte, error) {
	d, err := zstd.NewReader(bytes.NewReader(z))
	if err != nil {
		return nil, err
	}
	defer d.Close()
	return io.ReadAll(d)
}

// Texto devolve um arquivo de texto embutido (ATRIBUICOES.md, MODEL_CARD.md, SKILL.md, LICENCAS.md).
func Texto(nome string) (string, error) {
	if b, err := dados.ReadFile("dados/" + nome); err == nil {
		return string(b), nil
	}
	z, err := dados.ReadFile("dados/" + nome + ".zst")
	if err != nil {
		return "", fmt.Errorf("%s não embutido: %w", nome, ErrSemModelos)
	}
	b, err := Descomprimir(z)
	return string(b), err
}
