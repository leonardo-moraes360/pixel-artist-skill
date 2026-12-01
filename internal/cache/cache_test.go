package cache

import (
	"testing"
)

func TestLRUEDisco(t *testing.T) {
	dir := t.TempDir()
	c := Novo(2, dir)
	k1 := Chave([]byte{1, 2, 3, 4}, 1, 1, "revisar", "chibi", "v1")
	k2 := Chave([]byte{1, 2, 3, 4}, 1, 1, "revisar", "chibi", "v2")
	if k1 == k2 {
		t.Fatal("versão do modelo deveria mudar a chave")
	}
	c.Por(k1, []byte(`{"a":1}`))
	c.Por(k2, []byte(`{"a":2}`))
	c.Por("k3", []byte(`{"a":3}`))
	if c.Tamanho() != 2 {
		t.Fatalf("LRU com %d itens", c.Tamanho())
	}
	// k1 saiu da memória, mas está no disco
	if v, ok := c.Pegar(k1); !ok || string(v) != `{"a":1}` {
		t.Fatalf("disco: %q %v", v, ok)
	}
	d := Novo(4, dir)
	if _, ok := d.Pegar(k2); !ok {
		t.Fatal("cache em disco não sobreviveu a um novo processo")
	}
	if _, ok := d.Pegar("inexistente"); ok || d.Faltas != 1 {
		t.Fatal("falta não contada")
	}
}
