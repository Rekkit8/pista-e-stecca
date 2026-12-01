#!/bin/bash
# Avvia in locale il server Django e il server di sviluppo Next.js insieme.
set -u

ROOT_DIR="$(cd "$(dirname "$0")" && pwd)"
BACKEND_DIR="$ROOT_DIR/backend"
FRONTEND_DIR="$ROOT_DIR/frontend"

if [ ! -x "$BACKEND_DIR/.venv/bin/python" ]; then
  echo "Ambiente Python mancante: crea prima backend/.venv e installa requirements.txt."
  exit 1
fi
if [ ! -d "$FRONTEND_DIR/node_modules" ]; then
  echo "Dipendenze Next.js mancanti: esegui npm ci nella cartella frontend."
  exit 1
fi

echo "Avvio Django e Next.js. Premi Ctrl+C per fermarli entrambi."
echo "Sito: http://localhost:3000"
echo "Admin Django: http://localhost:8000/admin/"

(
  cd "$BACKEND_DIR" || exit 1
  exec "$BACKEND_DIR/.venv/bin/python" manage.py runserver 127.0.0.1:8000
) &
BACKEND_PID=$!

(
  cd "$FRONTEND_DIR" || exit 1
  exec npm run dev
) &
FRONTEND_PID=$!

stop_servers() {
  trap - INT TERM
  kill "$BACKEND_PID" "$FRONTEND_PID" 2>/dev/null || true
  wait "$BACKEND_PID" "$FRONTEND_PID" 2>/dev/null || true
}
trap stop_servers INT TERM

wait
stop_servers
