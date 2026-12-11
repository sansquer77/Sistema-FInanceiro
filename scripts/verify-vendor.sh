#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(CDPATH= cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(CDPATH= cd -- "$SCRIPT_DIR/.." && pwd)"
VENDOR_ROOT="$REPO_ROOT/web/vendor"
MANIFEST="$VENDOR_ROOT/SHA256SUMS"

if [[ ! -f "$MANIFEST" ]]; then
  echo "Manifesto de integridade nao encontrado: $MANIFEST" >&2
  exit 1
fi

cd "$VENDOR_ROOT"

if command -v sha256sum >/dev/null 2>&1; then
  sha256sum -c "$MANIFEST"
elif command -v shasum >/dev/null 2>&1; then
  shasum -a 256 -c "$MANIFEST"
else
  echo "Necessario instalar sha256sum ou shasum para verificar os vendors." >&2
  exit 1
fi
