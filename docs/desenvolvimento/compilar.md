# Compilar o `pixely` a partir do fonte

As Releases trazem o binário pronto para **linux/amd64**, **linux/arm64** e **darwin/arm64**. Em Windows ou outra arquitetura, compile como abaixo. O
binário final embute os modelos e a biblioteca do ONNX Runtime da plataforma, então não depende de nada instalado.

## Requisitos

- Go na versão do `go.mod` (1.25 ou mais nova), com **cgo** (`CGO_ENABLED=1`) e um compilador C (gcc ou clang).
- `make`, `curl`, `unzip`, `tar`, `zstd` e `sha256sum` (no macOS o `Makefile` usa `shasum -a 256` automaticamente).

## Passo a passo (na própria máquina)

```bash
git clone https://github.com/leonardo-moraes360/pixel-artist-skill && cd pixel-artist-skill
make modelos      # pacote ONNX da Release pixely-v0.9, sha256 conferido (internal/models/MANIFESTO)
make ort          # ONNX Runtime da plataforma (wheel oficial do PyPI), sha256 conferido (internal/engine/ort/MANIFESTO)
make test         # testes, inclusive a paridade com os goldens
make build        # gera bin/pixely
./bin/pixely versao
```

`make ort` detecta a plataforma por `go env GOOS GOARCH`. Plataformas com ONNX Runtime fixado no manifesto:

| GOOS/GOARCH | wheel do ONNX Runtime 1.32.0 | biblioteca extraída |
|---|---|---|
| linux/amd64 | `manylinux_2_28_x86_64` | `libonnxruntime.so` |
| linux/arm64 | `manylinux_2_28_aarch64` | `libonnxruntime.so` |
| darwin/arm64 | `macosx_14_0_arm64` | `libonnxruntime.dylib` |
| windows/amd64 | `win_amd64` | `onnxruntime.dll` |

Para outra plataforma, inclua a linha do wheel em `internal/engine/ort/MANIFESTO` (sha256 publicado em
`https://pypi.org/pypi/onnxruntime/<versão>/json`) e o nome em `ORT_WHEEL_<os>_<arch>` no `Makefile`. A versão mínima
é a 1.31 (API 31, pedida pelo `onnxruntime_go`).

- **macOS:** instale o `zstd` (`brew install zstd`); o `Makefile` já detecta `shasum -a 256` automaticamente quando `sha256sum` não existe.
- **Windows:** use o MSYS2 (UCRT64) com `make`, `zstd` e `unzip`, ou rode os passos à mão. O `go build` precisa do
  gcc do MinGW-w64.

## Compilação cruzada

O cgo exige um compilador C para o alvo. O jeito mais simples é o `zig cc`:

```bash
# linux/arm64 a partir de linux/amd64
GOOS=linux GOARCH=arm64 make ort
CC="zig cc -target aarch64-linux-gnu" GOOS=linux GOARCH=arm64 make build BIN=bin/pixely-linux-arm64

# windows/amd64
GOOS=windows GOARCH=amd64 make ort
CC="zig cc -target x86_64-windows-gnu" GOOS=windows GOARCH=amd64 make build BIN=bin/pixely.exe
```

Para macOS, compile num Mac. A compilação cruzada para darwin precisa do SDK da Apple, que não pode ser
redistribuído. Só uma biblioteca do ONNX Runtime é embutida por vez: rode `make ort` com o `GOOS/GOARCH` do alvo
antes de cada build.

## Onde a biblioteca nativa vai parar

- **Linux:** vai para um arquivo anônimo em memória (`memfd_create`) e é carregada de `/proc/self/fd/N`. Nada vai
  para o disco.
- **macOS e Windows:** é extraída uma vez em `<cache do usuário>/pixely/ort-<sha>/`. O conteúdo é conferido pelo
  sha256 a cada execução.
- Para usar uma biblioteca já instalada (ou testar outra versão), defina `PIXELY_ORT_LIB=/caminho/libonnxruntime.so`.

## Sem os modelos

`go build ./...` funciona sem `make modelos`. Nesse caso, as ferramentas que usam modelo respondem com um erro que
manda rodar `make modelos`, e os testes de paridade são pulados.
