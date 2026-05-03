#!/usr/bin/env bash
set -e

cd "$(dirname "$0")"

echo
echo "========================================"
echo " JobFit AI - quick start"
echo "========================================"
echo

PYTHON_BIN="${PYTHON_BIN:-python3}"

if ! command -v "$PYTHON_BIN" >/dev/null 2>&1; then
  echo "Python 3.10+ is required. Please install Python first."
  exit 1
fi

if [ ! -f "backend/.env" ]; then
  echo "Creating backend/.env ..."
  cp "backend/.env.example" "backend/.env"
fi

if [ ! -f "backend/.venv/bin/python" ]; then
  echo "Creating virtual environment ..."
  "$PYTHON_BIN" -m venv "backend/.venv"
fi

source "backend/.venv/bin/activate"

echo "Installing dependencies ..."
python -m pip install --upgrade pip
pip install -r "backend/requirements.txt"

URL="http://127.0.0.1:8000"
echo
echo "Starting server: $URL"
echo "Press Ctrl+C to stop."
echo

if command -v open >/dev/null 2>&1; then
  open "$URL" >/dev/null 2>&1 || true
elif command -v xdg-open >/dev/null 2>&1; then
  xdg-open "$URL" >/dev/null 2>&1 || true
fi

cd backend
exec python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
