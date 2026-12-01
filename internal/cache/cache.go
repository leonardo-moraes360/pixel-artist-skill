// Package cache guarda resultados do pixely por chave de conteúdo: LRU em memória e, opcionalmente, em disco.
// A chave inclui o hash dos pixels, a operação, os parâmetros e a versão dos modelos, então modelo novo invalida tudo
// sozinho e o mesmo sprite salvo de outro jeito (outra compressão, metadados) acerta.
package cache

import (
	"container/list"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"os"
	"path/filepath"
	"sync"
)

// Cache é seguro para uso concorrente.
type Cache struct {
	mu      sync.Mutex
	n       int
	ll      *list.List
	itens   map[string]*list.Element
	pasta   string
	Acertos int
	Faltas  int
}

type item struct {
	chave string
	valor []byte
}

// Novo cria um cache com até n itens em memória; pasta vazia desliga o disco.
func Novo(n int, pasta string) *Cache {
	if pasta != "" {
		if err := os.MkdirAll(pasta, 0o700); err != nil {
			pasta = ""
		}
	}
	return &Cache{n: n, ll: list.New(), itens: map[string]*list.Element{}, pasta: pasta}
}

// PastaPadrao é <cache do usuário>/pixely/resultados.
func PastaPadrao() string {
	d, err := os.UserCacheDir()
	if err != nil {
		return ""
	}
	return filepath.Join(d, "pixely", "resultados")
}

// Chave combina os pixels (com a forma) e os parâmetros JSON-serializáveis.
func Chave(pixels []byte, h, w int, partes ...any) string {
	s := sha256.New()
	s.Write(pixels)
	b, _ := json.Marshal(append([]any{h, w}, partes...))
	s.Write(b)
	return hex.EncodeToString(s.Sum(nil))
}

// Pegar devolve o valor e se achou.
func (c *Cache) Pegar(k string) ([]byte, bool) {
	c.mu.Lock()
	defer c.mu.Unlock()
	if e, ok := c.itens[k]; ok {
		c.ll.MoveToFront(e)
		c.Acertos++
		return e.Value.(*item).valor, true
	}
	if c.pasta != "" {
		if b, err := os.ReadFile(filepath.Join(c.pasta, k+".json")); err == nil {
			c.porMem(k, b)
			c.Acertos++
			return b, true
		}
	}
	c.Faltas++
	return nil, false
}

// Por grava o valor.
func (c *Cache) Por(k string, v []byte) {
	c.mu.Lock()
	defer c.mu.Unlock()
	c.porMem(k, v)
	if c.pasta != "" {
		tmp := filepath.Join(c.pasta, k+".tmp")
		if os.WriteFile(tmp, v, 0o600) == nil {
			os.Rename(tmp, filepath.Join(c.pasta, k+".json"))
		}
	}
}

func (c *Cache) porMem(k string, v []byte) {
	if e, ok := c.itens[k]; ok {
		e.Value.(*item).valor = v
		c.ll.MoveToFront(e)
		return
	}
	c.itens[k] = c.ll.PushFront(&item{k, v})
	for c.ll.Len() > c.n {
		e := c.ll.Back()
		c.ll.Remove(e)
		delete(c.itens, e.Value.(*item).chave)
	}
}

// Tamanho é o número de itens em memória.
func (c *Cache) Tamanho() int {
	c.mu.Lock()
	defer c.mu.Unlock()
	return c.ll.Len()
}
