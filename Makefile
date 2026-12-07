# Binário `pixely` (MCP do pixel-artist). Guia completo: docs/desenvolvimento/compilar.md
#
#   make modelos   baixa o pacote ONNX da Release (sha256 conferido) e prepara internal/models/dados
#   make ort       baixa o ONNX Runtime da plataforma (wheel oficial do PyPI, sha256 conferido) para embutir
#   make build     compila bin/pixely (cgo)
#   make test      testes Go (paridade com os goldens quando há modelos)

VERSAO      ?= $(shell git describe --tags --match 'v*' --always --dirty 2>/dev/null || echo dev)
GOOS        ?= $(shell go env GOOS)
GOARCH      ?= $(shell go env GOARCH)
BIN         ?= bin/pixely

# ONNX Runtime (o onnxruntime_go v1.38 pede a API 31: ORT >= 1.31). Fonte: wheels oficiais do PyPI, com sha256 fixado
# em internal/engine/ort/MANIFESTO; a biblioteca C sai de onnxruntime/capi/ dentro do wheel.
ORT_VERSAO  ?= 1.32.0
ORT_WHEEL_linux_amd64   = manylinux_2_28_x86_64
ORT_WHEEL_linux_arm64   = manylinux_2_28_aarch64
ORT_WHEEL_darwin_arm64  = macosx_14_0_arm64
ORT_WHEEL_windows_amd64 = win_amd64
ORT_WHEEL   = $(ORT_WHEEL_$(GOOS)_$(GOARCH))
ORT_MANIF   = internal/engine/ort/MANIFESTO

# Modelos: pacote exportado por `python -m pixely.exportar`, publicado na Release pixely-v0.8 (sha256 em
# internal/models/MANIFESTO). PACOTE=<pasta> usa um pacote local em vez da Release (desenvolvimento).
MODELOS_TAG ?= pixely-v0.8
MODELOS_ARQ ?= pixely-v0.8-onnx.tar
MODELOS_URL  = https://github.com/leonardo-moraes360/pixel-artist-skill/releases/download/$(MODELOS_TAG)/$(MODELOS_ARQ)
PACOTE      ?=

SHA256      ?= $(shell command -v sha256sum >/dev/null 2>&1 && echo "sha256sum -c -" || echo "shasum -a 256 -c -")

DADOS = internal/models/dados
SKILL = plugins/pixel-artist/skills/pixel-artist/SKILL.md
TMP   = .cache/build

.PHONY: build test modelos ort limpar

build:
	@mkdir -p $(dir $(BIN))
	CGO_ENABLED=1 go build -trimpath -ldflags "-s -w -X main.versao=$(VERSAO)" -o $(BIN) ./cmd/pixely

test:
	go test -race ./cmd/... ./internal/...

modelos:
	@mkdir -p $(TMP)/pacote $(DADOS)
ifeq ($(PACOTE),)
	curl -fsSL -o $(TMP)/$(MODELOS_ARQ) $(MODELOS_URL)
	@sha=$$(grep -v '^#' internal/models/MANIFESTO | grep " $(MODELOS_ARQ)$$" | cut -d' ' -f1); \
	  echo "$$sha  $(TMP)/$(MODELOS_ARQ)" | $(SHA256)
	tar -xf $(TMP)/$(MODELOS_ARQ) -C $(TMP)/pacote
	$(MAKE) modelos PACOTE=$(TMP)/pacote
else
	@mkdir -p $(TMP)/docs
	for m in critico categoria gerador; do zstd -q -19 -f $(PACOTE)/$$m.onnx -o $(DADOS)/$$m.onnx.zst; done
	cp $(PACOTE)/meta.json $(DADOS)/meta.json
	if [ -f $(PACOTE)/ATRIBUICOES.md ]; then \
	  cp $(PACOTE)/ATRIBUICOES.md $(TMP)/docs/ATRIBUICOES.md; \
	  if [ -f datasets/v6s/ATRIBUICOES.md ] && ! grep -q '<!-- v6s -->' $(TMP)/docs/ATRIBUICOES.md; then \
	    printf '\n<!-- v6s -->\n' >> $(TMP)/docs/ATRIBUICOES.md; \
	    cat datasets/v6s/ATRIBUICOES.md >> $(TMP)/docs/ATRIBUICOES.md; \
	  fi; \
	  zstd -q -19 -f $(TMP)/docs/ATRIBUICOES.md -o $(DADOS)/ATRIBUICOES.md.zst; \
	fi
	if [ -f $(PACOTE)/LICENCAS.md ]; then \
	  cp $(PACOTE)/LICENCAS.md $(TMP)/docs/LICENCAS.md; \
	  if ! grep -q 'datasets/v6s' $(TMP)/docs/LICENCAS.md; then \
	    printf '\n- **Pré-treino sintético 3D do gerador (`v6s`)**: `datasets/v6s` (CC0, CC-BY 3.0, CC-BY-SA 3.0 e CC0 + CC-BY 4.0 em `datasets/v6s/ATRIBUICOES.md`).\n' >> $(TMP)/docs/LICENCAS.md; \
	  fi; \
	  zstd -q -19 -f $(TMP)/docs/LICENCAS.md -o $(DADOS)/LICENCAS.md.zst; \
	fi
	if [ -f $(PACOTE)/MODEL_CARD.md ]; then \
	  cp $(PACOTE)/MODEL_CARD.md $(TMP)/docs/MODEL_CARD.md; \
	  zstd -q -19 -f $(TMP)/docs/MODEL_CARD.md -o $(DADOS)/MODEL_CARD.md.zst; \
	fi
	cp $(SKILL) $(DADOS)/SKILL.md
	@echo "modelos prontos em $(DADOS)"
endif

ort:
	@test -n "$(ORT_WHEEL)" || (echo "sem ONNX Runtime para $(GOOS)/$(GOARCH); ver docs/desenvolvimento/compilar.md" && exit 1)
	@mkdir -p $(TMP)
	@linha=$$(grep -v '^#' $(ORT_MANIF) | grep "onnxruntime-$(ORT_VERSAO)-.*-$(ORT_WHEEL).whl"); \
	  sha=$$(echo "$$linha" | cut -d' ' -f1); arq=$$(echo "$$linha" | cut -d' ' -f2); url=$$(echo "$$linha" | cut -d' ' -f3); \
	  curl -fsSL -o $(TMP)/$$arq $$url && echo "$$sha  $(TMP)/$$arq" | $(SHA256) && \
	  lib=$$(unzip -Z1 $(TMP)/$$arq | grep -E '^onnxruntime/capi/(libonnxruntime\.so\.[0-9.]+|libonnxruntime\.[0-9.]+\.dylib|onnxruntime\.dll)$$' | head -1); \
	  case "$$lib" in *.dylib) nome=libonnxruntime.dylib;; *.dll) nome=onnxruntime.dll;; *) nome=libonnxruntime.so;; esac; \
	  unzip -p $(TMP)/$$arq "$$lib" | zstd -q -19 -f -o internal/engine/ort/lib/$$nome.zst && echo "ORT $(ORT_VERSAO) embutido: $$lib"

limpar:
	rm -rf bin $(TMP)
	find $(DADOS) -type f ! -name LEIAME.md -delete
	find internal/engine/ort/lib -type f ! -name LEIAME.md -delete
