#!/bin/bash
set -e

IP="${1:-}"
DOMAIN="${2:-}"
PORT="${3:-8030}"
HOSTS_FILE="/etc/hosts"

if [ -z "$IP" ]; then
    read -r -p "Informe o IP do servidor: " IP
fi
if [ -z "$DOMAIN" ]; then
    read -r -p "Informe o dominio do servidor: " DOMAIN
fi
if [ -z "$IP" ] || [ -z "$DOMAIN" ] || ! [[ "$PORT" =~ ^[0-9]+$ ]] || [ "$PORT" -lt 1 ] || [ "$PORT" -gt 65535 ]; then
    echo "Informe IP, dominio e porta validos."
    exit 1
fi

echo "Configurando o dominio local no Mac/Linux..."

if ! grep -qE "^[[:space:]]*$IP[[:space:]]+$DOMAIN([[:space:]]|$)" "$HOSTS_FILE"; then
    echo -e "\n$IP\t$DOMAIN" | sudo tee -a "$HOSTS_FILE" > /dev/null
    echo "Dominio '$DOMAIN' adicionado ao /etc/hosts."
else
    echo "Dominio '$DOMAIN' ja esta configurado neste computador."
fi

echo "Acesse: https://$DOMAIN:$PORT"
