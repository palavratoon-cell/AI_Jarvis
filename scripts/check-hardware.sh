#!/usr/bin/env bash
# Diagnostico de hardware e recomendacao de perfil NEXUS.   Uso: scripts/check-hardware.sh [--json]
set -euo pipefail
. "$(dirname "$0")/lib/nexus-common.sh"
import_env
nexus_cli check "$@"
