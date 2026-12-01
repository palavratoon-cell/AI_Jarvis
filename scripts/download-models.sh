#!/usr/bin/env bash
# Baixa os modelos do perfil (idempotente) e cria os pacotes por segmento.
# Uso: scripts/download-models.sh [--profile P] [--dry-run] [--skip-packs]
set -euo pipefail
. "$(dirname "$0")/lib/nexus-common.sh"
import_env
DRY=0; SKIP=0
while [ $# -gt 0 ]; do
  case "$1" in
    --profile) export NEXUS_INSTALL_PROFILE="$2"; shift 2 ;;
    --dry-run) DRY=1; shift ;;
    --skip-packs) SKIP=1; shift ;;
    *) fail "argumento desconhecido: $1"; exit 2 ;;
  esac
done
start_ollama
if [ "$DRY" -eq 1 ]; then nexus_cli pull; exit 0; fi
nexus_cli pull --yes
[ "$SKIP" -eq 1 ] || { step "Criando pacotes de inteligencia por segmento"; nexus_cli packs build; }
