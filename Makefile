# Binário `pixely` (MCP do pixel-artist). Guia completo: docs/desenvolvimento/compilar.md
#
#   make modelos   baixa o pacote ONNX da Release (sha256 conferido) e prepara internal/models/dados
#   make ort       baixa o ONNX Runtime da plataforma (sha256 conferido) para embutir no binário
#   make build     compila bin/pixely (cgo)
#   make test      testes Go (paridade com os goldens quando há modelos)

VERSAO      ?= $(shell git describe --tags --match 'v*' --always --dirty 2>/dev/null || echo dev)
GOOS        ?= $(shell go env GOOS)
GOARCH      ?= $(shell go env GOARCH)
BIN         ?= bin/pixely

# ONNX Runtime (a API pedida pelo onnxruntime_go v1.38 é a 31: ORT >= 1.31)
ORT_VERSAO  ?= 1.32.0
ORT_PACOTE_linux_amd64   = onnxruntime-linux-x64-$(ORT_VERSAO).tgz
ORT_PACOTE_linux_arm64   = onnxruntime-linux-aarch64-$(ORT_VERSAO).tgz
ORT_PACOTE_darwin_arm64  = onnxruntime-osx-arm64-$(ORT_VERSAO).tgz
ORT_PACOTE_darwin_amd64  = onnxruntime-osx-x86_64-$(ORT_VERSAO).tgz
ORT_PACOTE  = $(ORT_PACOTE_$(GOOS)_$(GOARCH))
ORT_URL     = https://github.com/microsoft/onnxruntime/releases/download/v$(ORT_VERSAO)/$(ORT_PACOTE)

# Modelos: pacote exportado por `python -m pixely.exportar`, publicado na Release pixely-v0.5
MODELOS_TAG ?= pixely-v0.5
MODELOS_ARQ ?= pixely-v0.5-onnx.tar
MODELOS_URL  = https://github.com/leonardo-moraes360/pixel-artist-skill/releases/download/$(MODELOS_TAG)/$(MODELOS_ARQ)
# PACOTE=<pasta> usa um pacote local em vez da Release (desenvolvimento)
PACOTE      ?=

DADOS = internal/models/dados
SKILL = plugins/pixel-artist/skills/pixel-artist/SKILL.md
TMP   = .cache/build

.PHONY: build test modelos ort limpar verificar-sha

build:
	@mkdir -p $(dir $(BIN))
	CGO_ENABLED=1 go build -trimpath -ldflags "-s -w -X main.versao=$(VERSAO)" -o $(BIN) ./cmd/pixely

test:
	go test -race ./...

modelos:
	@mkdir -p $(TMP) $(DADOS)
ifeq ($(PACOTE),)
	curl -fsSL -o $(TMP)/$(MODELOS_ARQ) $(MODELOS_URL)
	cd $(TMP) && grep " $(MODELOS_ARQ)$$" ../../internal/models/MANIFESTO | sha256sum -c -
	rm -rf $(TMP)/pacote && mkdir -p $(TMP)/pacote && tar -xf $(TMP)/$(MODELOS_ARQ) -C $(TMP)/pacote
	$(MAKE) modelos PACOTE=$(TMP)/pacote
else
	for m in critico categoria gerador; do zstd -q -19 -f $(PACOTE)/$$m.onnx -o $(DADOS)/$$m.onnx.zst; done
	cp $(PACOTE)/meta.json $(DADOS)/meta.json
	for t in ATRIBUICOES.md MODEL_CARD.md LICENCAS.md; do \
	  if [ -f $(PACOTE)/$$t ]; then zstd -q -19 -f $(PACOTE)/$$t -o $(DADOS)/$$t.zst; fi; done
	cp $(SKILL) $(DADOS)/SKILL.md
	@echo "modelos prontos em $(DADOS)"
endif

ort:
	@test -n "$(ORT_PACOTE)" || (echo "sem pacote ORT para $(GOOS)/$(GOARCH); ver docs/desenvolvimento/compilar.md" && exit 1)
	@mkdir -p $(TMP)
	curl -fsSL -o $(TMP)/$(ORT_PACOTE) $(ORT_URL)
	cd $(TMP) && grep " $(ORT_PACOTE)$$" ../../internal/engine/ort/MANIFESTO | sha256sum -c -
	tar -xzf $(TMP)/$(ORT_PACOTE) -C $(TMP)
	@lib=$$(ls $(TMP)/$(basename $(ORT_PACOTE))/lib/libonnxruntime.so.$(ORT_VERSAO) $(TMP)/$(basename $(ORT_PACOTE))/lib/libonnxruntime.$(ORT_VERSAO).dylib 2>/dev/null | head -1); \
	  ext=$$(case "$$lib" in *.dylib) echo dylib;; *) echo so;; esac); \
	  zstd -q -19 -f "$$lib" -o internal/engine/ort/lib/libonnxruntime.$$ext.zst && echo "ORT $(ORT_VERSAO) embutido: $$lib"

limpar:
	rm -rf bin $(TMP)
	find $(DADOS) -type f ! -name LEIAME.md -delete
	find internal/engine/ort/lib -type f ! -name LEIAME.md -delete
