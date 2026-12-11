#!/usr/bin/env bash
set -euo pipefail

# Estes marcadores identificam caminhos e endpoints da instalação privada do
# mantenedor. O gate percorre somente arquivos rastreados pelo Git; arquivos
# locais ignorados, como docs/server.md, não entram no repositório público.
private_pattern='/Users/sansquer|/Volumes/Endor|/mnt/endor|sansquer@192\.168\.1\.212|192\.168\.1\.212|GitHub/Sistema FInanceiro'

if matches=$(git grep -n -I -E "$private_pattern" -- \
    AGENTS.md \
    README.md \
    README-deploy.md \
    docs \
    launcher.c \
    adm \
    .github/workflows \
    'Sistema Financeiro - Distribuicao'); then
  echo "Foram encontrados identificadores da instalação privada em arquivos rastreados:" >&2
  printf '%s\n' "$matches" >&2
  exit 1
fi
