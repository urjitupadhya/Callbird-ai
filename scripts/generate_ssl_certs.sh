#!/usr/bin/env bash
# Generate self-signed SSL certificates for Callbird Voice AI OS (Nginx local & staging deployment)
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(dirname "$SCRIPT_DIR")"
SSL_DIR="$ROOT_DIR/nginx/ssl"

mkdir -p "$SSL_DIR"

if [[ -f "$SSL_DIR/cert.pem" && -f "$SSL_DIR/key.pem" ]]; then
    echo "SSL certificates already exist at $SSL_DIR"
    exit 0
fi

echo "Generating self-signed SSL certificate for Callbird local / staging..."
openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
    -keyout "$SSL_DIR/key.pem" \
    -out "$SSL_DIR/cert.pem" \
    -subj "/C=US/ST=California/L=SanFrancisco/O=Callbird/OU=Engineering/CN=localhost"

chmod 600 "$SSL_DIR/key.pem"
chmod 644 "$SSL_DIR/cert.pem"

echo "SSL certificates successfully generated in $SSL_DIR:"
ls -lh "$SSL_DIR"

