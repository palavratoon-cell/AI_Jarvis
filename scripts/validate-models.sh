#!/usr/bin/env bash
# Valida a inteligencia local com testes reais. Uso: scripts/validate-models.sh [--packs]
# Evidencias: ollama/bootstrap/validation-report.json. Codigo != 0 se algum teste FALHAR.
set -euo pipefail
. "$(dirname "$0")/lib/nexus-common.sh"
import_env
start_ollama
nexus_cli validate "$@"
