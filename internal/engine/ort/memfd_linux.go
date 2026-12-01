//go:build linux

package ort

import (
	"fmt"

	"golang.org/x/sys/unix"
)

// carregarEmbutida grava a biblioteca num arquivo anônimo em memória (memfd) e devolve o caminho em /proc, que o
// dlopen aceita. Nada vai para o disco.
func carregarEmbutida(b []byte) (string, error) {
	fd, err := unix.MemfdCreate("libonnxruntime", 0)
	if err != nil {
		return extrairNoCache(b)
	}
	for escrito := 0; escrito < len(b); {
		n, err := unix.Write(fd, b[escrito:])
		if err != nil {
			unix.Close(fd)
			return "", fmt.Errorf("memfd: %w", err)
		}
		escrito += n
	}
	// o descritor fica aberto durante toda a vida do processo
	return fmt.Sprintf("/proc/self/fd/%d", fd), nil
}
