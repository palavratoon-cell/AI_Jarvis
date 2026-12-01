#!/usr/bin/env bash
# Instala/inicia o Ollama.   Uso: scripts/install-ollama.sh [--method docker|native] [--version X.Y.Z] [--yes]
#   docker  (preferido): sobe o servico 'ollama' do docker/docker-compose.yml (imagem oficial ollama/ollama, versao fixada).
#   native : baixa o tarball oficial do release do GitHub, VERIFICA o SHA-256 e extrai em ~/.local/nexus-ollama (sem root).
# NAO executa scripts remotos (curl | sh) e NAO instala drivers.
set -euo pipefail
. "$(dirname "$0")/lib/nexus-common.sh"
import_env

METHOD=""; VERSION=""; YES=0
while [ $# -gt 0 ]; do
  case "$1" in
    --method) METHOD="$2"; shift 2 ;;
    --version) VERSION="$2"; shift 2 ;;
    --yes) YES=1; shift ;;
    *) fail "argumento desconhecido: $1"; exit 2 ;;
  esac
done

pinned="$(python3 - <<PY 2>/dev/null || true
import json;print(json.load(open("$NEXUS_ROOT/ollama/model-registry/models.json"))["ollama"]["pinned_version"])
PY
)"
VERSION="${VERSION:-${OLLAMA_VERSION:-$pinned}}"
[ -n "$VERSION" ] || { fail "versao do Ollama indefinida (use --version ou OLLAMA_VERSION)"; exit 2; }
VERSION="${VERSION#v}"

if [ -z "$METHOD" ]; then
  if command -v docker >/dev/null 2>&1 && docker compose version >/dev/null 2>&1; then METHOD=docker; else METHOD=native; fi
fi

if [ "$METHOD" = docker ]; then
  step "Subindo o servico ollama via Docker Compose (ollama/ollama:$VERSION)"
  OLLAMA_VERSION="$VERSION" docker compose -f "$NEXUS_ROOT/docker/docker-compose.yml" up -d ollama
  start_ollama
  exit 0
fi

# ---- native (Linux) ----
if [ "$(uname -s)" != "Linux" ]; then fail "instalacao nativa por este script so no Linux; no macOS use https://ollama.com/download"; exit 2; fi
case "$(uname -m)" in x86_64|amd64) asset="ollama-linux-amd64.tar.zst" ;; aarch64|arm64) asset="ollama-linux-arm64.tar.zst" ;; *) fail "arquitetura nao suportada"; exit 2 ;; esac
dest="$HOME/.local/nexus-ollama"
if [ -x "$dest/bin/ollama" ] && "$dest/bin/ollama" --version 2>&1 | grep -q "$VERSION"; then echo "Ollama $VERSION ja instalado (nada a fazer)."; exit 0; fi
command -v zstd >/dev/null 2>&1 || { fail "zstd necessario para extrair o tarball oficial (instale via gerenciador de pacotes)"; exit 2; }
if [ "$YES" -ne 1 ]; then read -r -p "Baixar e instalar Ollama $VERSION em $dest? (s/N) " a; case "$a" in s|S|y|Y) ;; *) echo "Cancelado."; exit 0 ;; esac; fi

meta="$(curl -fsS -H 'User-Agent: nexus-ai' "https://api.github.com/repos/ollama/ollama/releases/tags/v$VERSION")"
read -r url size digest < <(printf '%s' "$meta" | python3 -c "
import sys,json
r=json.load(sys.stdin)
a=next((x for x in r['assets'] if x['name']=='$asset'),None)
print(a['browser_download_url'],a['size'],(a.get('digest') or '').replace('sha256:','')) if a else sys.exit(3)")
[ "${#digest}" -eq 64 ] || { fail "release sem SHA-256: abortando"; exit 3; }
free_kb="$(df -Pk "$HOME" | awk 'NR==2{print $4}')"
need_kb=$(( size / 1024 * 23 / 10 + 1048576 ))
[ "$free_kb" -ge "$need_kb" ] || { fail "espaco insuficiente (livre ${free_kb} kB, necessario ~${need_kb} kB)"; exit 4; }

tmp="$(mktemp -d)"; trap 'rm -rf "$tmp"' EXIT
step "Baixando $asset"
curl -fL -C - --retry 5 -o "$tmp/$asset" "$url"
step "Verificando SHA-256"
echo "$digest  $tmp/$asset" | sha256sum -c - || { fail "hash divergente; arquivo descartado"; exit 6; }
mkdir -p "$dest"
zstd -dc "$tmp/$asset" | tar -x -C "$dest"
"$dest/bin/ollama" --version | grep -q "$VERSION" || { fail "binario nao reporta a versao $VERSION"; exit 8; }
echo "Ollama $VERSION instalado em $dest"
