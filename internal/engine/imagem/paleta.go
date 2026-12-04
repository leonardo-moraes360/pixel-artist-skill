package imagem

import (
	"bufio"
	"encoding/json"
	"fmt"
	"math"
	"os"
	"path/filepath"
	"strconv"
	"strings"
)

// Hex formata uma cor RGB como "#rrggbb".
func Hex(c Cor) string {
	return fmt.Sprintf("#%02x%02x%02x", c[0], c[1], c[2])
}

// ParseHex interpreta "#rrggbb", "rrggbb", "#rgb" ou "rgb".
func ParseHex(s string) (Cor, error) {
	s = strings.TrimSpace(strings.TrimPrefix(strings.TrimSpace(s), "#"))
	if len(s) == 3 {
		s = string([]byte{s[0], s[0], s[1], s[1], s[2], s[2]})
	}
	if len(s) != 6 {
		return Cor{}, fmt.Errorf("cor hex inválida %q", s)
	}
	v, err := strconv.ParseUint(s, 16, 32)
	if err != nil {
		return Cor{}, fmt.Errorf("cor hex inválida %q: %w", s, err)
	}
	return Cor{uint8(v >> 16), uint8((v >> 8) & 0xff), uint8(v & 0xff)}, nil
}

// LerPaleta lê uma paleta a partir de um arquivo (.gpl, .hex, .txt, .json, .png, .jpg/.jpeg) ou de uma lista inline
// separada por vírgula ("#17100f,#e8d5b5,..."). Devolve cores únicas preservando a ordem de entrada.
func LerPaleta(spec string) ([]Cor, error) {
	spec = strings.TrimSpace(spec)
	if spec == "" {
		return nil, fmt.Errorf("paleta vazia")
	}
	if st, err := os.Stat(spec); err == nil && !st.IsDir() {
		ext := strings.ToLower(filepath.Ext(spec))
		switch ext {
		case ".png", ".jpg", ".jpeg":
			img, err := Ler(spec)
			if err != nil {
				return nil, fmt.Errorf("ler paleta %s: %w", spec, err)
			}
			cores, _, _ := Unicas(img, func(p int) bool { return img.Pix[p*4+3] >= 128 })
			if len(cores) == 0 {
				return nil, fmt.Errorf("paleta %s sem pixels opacos", spec)
			}
			return cores, nil
		case ".gpl":
			return lerGPL(spec)
		case ".json":
			return lerPaletaJSON(spec)
		default:
			return lerPaletaTexto(spec)
		}
	}
	// Lista inline de cores hex separadas por vírgula ou espaço.
	partes := strings.FieldsFunc(spec, func(r rune) bool { return r == ',' || r == ';' || r == ' ' || r == '\t' || r == '\n' })
	var out []Cor
	vistos := map[Cor]bool{}
	for _, p := range partes {
		c, err := ParseHex(p)
		if err != nil {
			return nil, fmt.Errorf("paleta %q: arquivo não encontrado e %w", spec, err)
		}
		if !vistos[c] {
			vistos[c] = true
			out = append(out, c)
		}
	}
	if len(out) == 0 {
		return nil, fmt.Errorf("paleta %q sem cores", spec)
	}
	return out, nil
}

func lerGPL(caminho string) ([]Cor, error) {
	f, err := os.Open(caminho)
	if err != nil {
		return nil, err
	}
	defer f.Close()
	var out []Cor
	vistos := map[Cor]bool{}
	sc := bufio.NewScanner(f)
	for sc.Scan() {
		linha := strings.TrimSpace(sc.Text())
		if linha == "" || strings.HasPrefix(linha, "#") ||
			strings.HasPrefix(linha, "GIMP Palette") ||
			strings.HasPrefix(linha, "Name:") ||
			strings.HasPrefix(linha, "Columns:") {
			continue
		}
		campos := strings.Fields(linha)
		if len(campos) < 3 {
			continue
		}
		r, err1 := strconv.Atoi(campos[0])
		g, err2 := strconv.Atoi(campos[1])
		b, err3 := strconv.Atoi(campos[2])
		if err1 != nil || err2 != nil || err3 != nil || r < 0 || r > 255 || g < 0 || g > 255 || b < 0 || b > 255 {
			continue
		}
		c := Cor{uint8(r), uint8(g), uint8(b)}
		if !vistos[c] {
			vistos[c] = true
			out = append(out, c)
		}
	}
	if err := sc.Err(); err != nil {
		return nil, err
	}
	if len(out) == 0 {
		return nil, fmt.Errorf("nenhuma cor encontrada em %s", caminho)
	}
	return out, nil
}

func lerPaletaTexto(caminho string) ([]Cor, error) {
	b, err := os.ReadFile(caminho)
	if err != nil {
		return nil, err
	}
	var out []Cor
	vistos := map[Cor]bool{}
	for _, linha := range strings.Split(string(b), "\n") {
		linha = strings.TrimSpace(linha)
		if i := strings.Index(linha, "//"); i >= 0 {
			linha = strings.TrimSpace(linha[:i])
		}
		if linha == "" {
			continue
		}
		// Permite comentários começando com '#' seguidos de espaço (mas preserva '#rrggbb').
		if strings.HasPrefix(linha, "# ") || linha == "#" {
			continue
		}
		for _, tok := range strings.FieldsFunc(linha, func(r rune) bool { return r == ',' || r == ';' || r == ' ' || r == '\t' }) {
			c, err := ParseHex(tok)
			if err != nil {
				continue
			}
			if !vistos[c] {
				vistos[c] = true
				out = append(out, c)
			}
		}
	}
	if len(out) == 0 {
		return nil, fmt.Errorf("nenhuma cor hex encontrada em %s", caminho)
	}
	return out, nil
}

func lerPaletaJSON(caminho string) ([]Cor, error) {
	b, err := os.ReadFile(caminho)
	if err != nil {
		return nil, err
	}
	var raw any
	if err := json.Unmarshal(b, &raw); err != nil {
		return nil, fmt.Errorf("JSON inválido em %s: %w", caminho, err)
	}
	var out []Cor
	vistos := map[Cor]bool{}
	var coletar func(v any)
	coletar = func(v any) {
		switch x := v.(type) {
		case string:
			if c, err := ParseHex(x); err == nil && !vistos[c] {
				vistos[c] = true
				out = append(out, c)
			}
		case []any:
			// Também aceita tripla [r, g, b].
			if len(x) == 3 {
				r, ok1 := x[0].(float64)
				g, ok2 := x[1].(float64)
				bl, ok3 := x[2].(float64)
				if ok1 && ok2 && ok3 && r >= 0 && r <= 255 && g >= 0 && g <= 255 && bl >= 0 && bl <= 255 {
					c := Cor{uint8(math.Round(r)), uint8(math.Round(g)), uint8(math.Round(bl))}
					if !vistos[c] {
						vistos[c] = true
						out = append(out, c)
					}
					return
				}
			}
			for _, it := range x {
				coletar(it)
			}
		case map[string]any:
			for _, it := range x {
				coletar(it)
			}
		}
	}
	coletar(raw)
	if len(out) == 0 {
		return nil, fmt.Errorf("nenhuma cor encontrada em %s", caminho)
	}
	return out, nil
}

// PaletaLab pré-calcula as coordenadas L*a*b* de uma paleta para quantização perceptual rápida.
type PaletaLab struct {
	Cores []Cor
	Labs  [][3]float64
	Conj  map[Cor]bool
}

// NovaPaletaLab prepara a tabela L*a*b* e o conjunto de pertinência exata.
func NovaPaletaLab(cores []Cor) *PaletaLab {
	p := &PaletaLab{
		Cores: append([]Cor(nil), cores...),
		Labs:  make([][3]float64, len(cores)),
		Conj:  make(map[Cor]bool, len(cores)),
	}
	for i, c := range cores {
		p.Labs[i] = Lab(c)
		p.Conj[c] = true
	}
	return p
}

// MaisProxima devolve a cor da paleta mais próxima em distância euclidiana no espaço CIELAB (D65).
func (p *PaletaLab) MaisProxima(c Cor) Cor {
	if p.Conj[c] {
		return c
	}
	l := Lab(c)
	melhor, dm := 0, math.Inf(1)
	for i, pl := range p.Labs {
		d0, d1, d2 := l[0]-pl[0], l[1]-pl[1], l[2]-pl[2]
		if d := d0*d0 + d1*d1 + d2*d2; d < dm {
			melhor, dm = i, d
		}
	}
	return p.Cores[melhor]
}

// DeltaE2 devolve o quadrado da distância ΔE76 em L*a*b* entre duas cores.
func DeltaE2(a, b [3]float64) float64 {
	d0, d1, d2 := a[0]-b[0], a[1]-b[1], a[2]-b[2]
	return d0*d0 + d1*d1 + d2*d2
}
