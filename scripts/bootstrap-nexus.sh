#!/usr/bin/env bash
# Implantacao: diagnostico -> instalar Ollama -> modelos -> pacotes -> validacao -> gateway.
# Uso: scripts/bootstrap-nexus.sh [--profile P] [--method docker|native] [--yes] [--skip-packs]
set -euo pipefail
. "$(dirname "$0")/lib/nexus-common.sh"
import_env
YES=0; METHOD=""; SKIP=""
while [ $# -gt 0 ]; do
  case "$1" in
    --profile) export NEXUS_INSTALL_PROFILE="$2"; shift 2 ;;
    --method) METHOD="$2"; shift 2 ;;
    --yes) YES=1; shift ;;
    --skip-packs) SKIP="--skip-packs"; shift ;;
    *) fail "argumento desconhecido: $1"; exit 2 ;;
  esac
done
here="$(dirname "$0")"

step "1/6 Diagnostico de hardware"
"$here/check-hardware.sh" || { fail "Hardware abaixo do minimo de qualquer perfil."; exit 2; }

step "2/6 Plano de instalacao"
nexus_cli plan || true
if [ "$YES" -ne 1 ]; then read -r -p "Baixar/instalar o que foi planejado? (s/N) " a; case "$a" in s|S|y|Y) ;; *) echo "Cancelado. Nada foi alterado."; exit 0 ;; esac; fi

step "3/6 Instalar/iniciar Ollama"
if ollama_up >/dev/null || ollama_bin >/dev/null 2>&1; then echo "Ollama ja disponivel."; else
  "$here/install-ollama.sh" --yes ${METHOD:+--method "$METHOD"}
fi

step "4/6 Modelos e pacotes"
"$here/download-models.sh" $SKIP

step "5/6 Validacao real (inferencia + embeddings)"
rc=0; "$here/validate-models.sh" || rc=$?

step "6/6 Configuracao do Model Gateway (ai-core/config/models.json)"
nexus_cli gen-config --output config/models.json
[ "$rc" -eq 0 ] || { fail "Validacao FALHOU: veja ollama/bootstrap/validation-report.json"; exit "$rc"; }
echo "NEXUS: inteligencia local instalada e validada."
