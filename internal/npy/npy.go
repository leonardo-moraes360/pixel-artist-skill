// Package npy lê arquivos .npy e .npz do numpy (versões 1.0/2.0, little-endian, C-order). Usado pelos testes de
// paridade contra os goldens gerados em Python.
package npy

import (
	"archive/zip"
	"bytes"
	"encoding/binary"
	"fmt"
	"io"
	"math"
	"os"
	"regexp"
	"strconv"
	"strings"
)

// Array é um array numpy lido como float64 (ou int64 em Int), com a forma original.
type Array struct {
	Forma []int
	Tipo  string
	F     []float64
	Int   []int64
}

var reDescr = regexp.MustCompile(`'descr':\s*'([^']+)'`)
var reForma = regexp.MustCompile(`'shape':\s*\(([^)]*)\)`)

// Ler decodifica um .npy.
func Ler(r io.Reader) (*Array, error) {
	b, err := io.ReadAll(r)
	if err != nil {
		return nil, err
	}
	if len(b) < 10 || string(b[1:6]) != "NUMPY" {
		return nil, fmt.Errorf("não é .npy")
	}
	var hl, ini int
	if b[6] == 1 {
		hl, ini = int(binary.LittleEndian.Uint16(b[8:10])), 10
	} else {
		hl, ini = int(binary.LittleEndian.Uint32(b[8:12])), 12
	}
	cab := string(b[ini : ini+hl])
	if strings.Contains(cab, "'fortran_order': True") {
		return nil, fmt.Errorf("fortran_order não suportado")
	}
	d := reDescr.FindStringSubmatch(cab)
	f := reForma.FindStringSubmatch(cab)
	if d == nil || f == nil {
		return nil, fmt.Errorf("cabeçalho inválido: %s", cab)
	}
	a := &Array{Tipo: d[1]}
	n := 1
	for _, s := range strings.Split(f[1], ",") {
		if s = strings.TrimSpace(s); s != "" {
			v, _ := strconv.Atoi(s)
			a.Forma = append(a.Forma, v)
			n *= v
		}
	}
	dados := b[ini+hl:]
	switch a.Tipo {
	case "<f4":
		a.F = make([]float64, n)
		for i := range a.F {
			a.F[i] = float64(math.Float32frombits(binary.LittleEndian.Uint32(dados[i*4:])))
		}
	case "<f8":
		a.F = make([]float64, n)
		for i := range a.F {
			a.F[i] = math.Float64frombits(binary.LittleEndian.Uint64(dados[i*8:]))
		}
	case "<i8":
		a.Int = make([]int64, n)
		for i := range a.Int {
			a.Int[i] = int64(binary.LittleEndian.Uint64(dados[i*8:]))
		}
	case "|u1":
		a.Int = make([]int64, n)
		for i := range a.Int {
			a.Int[i] = int64(dados[i])
		}
	default:
		return nil, fmt.Errorf("tipo %s não suportado", a.Tipo)
	}
	return a, nil
}

// LerArquivo lê um .npy do disco.
func LerArquivo(caminho string) (*Array, error) {
	b, err := os.ReadFile(caminho)
	if err != nil {
		return nil, err
	}
	return Ler(bytes.NewReader(b))
}

// LerNpz lê todos os arrays de um .npz (nome sem a extensão .npy).
func LerNpz(caminho string) (map[string]*Array, error) {
	z, err := zip.OpenReader(caminho)
	if err != nil {
		return nil, err
	}
	defer z.Close()
	out := map[string]*Array{}
	for _, f := range z.File {
		r, err := f.Open()
		if err != nil {
			return nil, err
		}
		a, err := Ler(r)
		r.Close()
		if err != nil {
			return nil, fmt.Errorf("%s: %w", f.Name, err)
		}
		out[strings.TrimSuffix(f.Name, ".npy")] = a
	}
	return out, nil
}
