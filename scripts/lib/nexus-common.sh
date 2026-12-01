#!/usr/bin/env bash
# Funcoes comuns dos scripts NEXUS (bash). Fonte unica de logica: python -m nexus_ai.ollama.cli
set -euo pipefail

NEXUS_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
STATE_FILE="$NEXUS_ROOT/ollama/bootstrap/state.json"

step() { printf '\033[36m==> %s\033[0m\n' "$*"; }
warn() { printf '\033[33mAVISO: %s\033[0m\n' "$*" >&2; }
fail() { printf '\033[31mERRO: %s\033[0m\n' "$*" >&2; }

import_env() {
  # Carrega KEY=VALUE de .env sem sobrescrever variaveis ja definidas e sem executar o conteudo.
  local file="$NEXUS_ROOT/.env" line key val
  [ -f "$file" ] || return 0
  while IFS= read -r line || [ -n "$line" ]; do
    line="${line#"${line%%[![:space:]]*}"}"
    case "$line" in ''|'#'*) continue ;; esac
    key="${line%%=*}"; val="${line#*=}"; val="${val%\"}"; val="${val#\"}"
    if [[ "$key" =~ ^[A-Z0-9_]+$ ]] && [ -z "${!key:-}" ] && [ -n "$val" ]; then export "$key=$val"; fi
  done < "$file"
}

ollama_url() { printf '%s' "${OLLAMA_BASE_URL:-http://127.0.0.1:11434}"; }

ollama_up() { curl -fsS --max-time 3 "$(ollama_url)/api/version" 2>/dev/null; }

ollama_bin() {
  if command -v ollama >/dev/null 2>&1; then command -v ollama; return 0; fi
  [ -x "$HOME/.local/nexus-ollama/bin/ollama" ] && { echo "$HOME/.local/nexus-ollama/bin/ollama"; return 0; }
  return 1
}

start_ollama() {
  if ollama_up >/dev/null; then echo "Ollama ja esta em execucao em $(ollama_url)"; return 0; fi
  if docker ps --format '{{.Names}}' 2>/dev/null | grep -qx 'nexus-ollama'; then :; else
    local bin; bin="$(ollama_bin)" || { fail "Ollama nao instalado. Execute scripts/install-ollama.sh"; return 1; }
    export OLLAMA_HOST="${OLLAMA_HOST:-127.0.0.1:11434}"   # nunca expor a 11434 na internet
    mkdir -p "$NEXUS_ROOT/ollama/bootstrap/logs"
    step "Iniciando $bin serve"
    nohup "$bin" serve >"$NEXUS_ROOT/ollama/bootstrap/logs/ollama.out.log" 2>&1 &
  fi
  local i
  for i in $(seq 1 60); do
    if v="$(ollama_up)"; then echo "API disponivel: $v"; return 0; fi
    sleep 1
  done
  fail "API nao respondeu em 60s."; return 1
}

nexus_python() {
  local venv="$NEXUS_ROOT/ai-core/.venv/bin/python"
  if [ ! -x "$venv" ]; then
    step "Criando ambiente Python do ai-core (.venv)"
    command -v python3 >/dev/null || { fail "python3 (>=3.11) nao encontrado"; return 1; }
    python3 -m venv "$NEXUS_ROOT/ai-core/.venv"
    "$venv" -m pip install --quiet -r "$NEXUS_ROOT/ai-core/requirements.txt"
  fi
  printf '%s' "$venv"
}

nexus_cli() {
  local py; py="$(nexus_python)"
  local g=(--base-url "$(ollama_url)")
  if [ -n "${NEXUS_INSTALL_PROFILE:-}" ] && [ "${NEXUS_INSTALL_PROFILE}" != "AUTO" ]; then g+=(--profile "$NEXUS_INSTALL_PROFILE"); fi
  ( cd "$NEXUS_ROOT/ai-core" && PYTHONUTF8=1 "$py" -m nexus_ai.ollama.cli "${g[@]}" "$@" )
}
