//go:build !linux

package ort

// carregarEmbutida extrai a biblioteca no cache do usuário (fora do Linux não há memfd).
func carregarEmbutida(b []byte) (string, error) { return extrairNoCache(b) }
