#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

PYTHON_BIN="${PYTHON_BIN:-python3}"
VENV_DIR=".venv"

echo "Step 1/4 - Checking Python..."
if ! command -v "$PYTHON_BIN" >/dev/null 2>&1; then
  echo "Error: '$PYTHON_BIN' not found."
  echo "Install Python 3, then run this script again."
  exit 1
fi

echo "Step 2/4 - Creating virtual environment in $VENV_DIR..."
"$PYTHON_BIN" -m venv "$VENV_DIR"

echo "Step 3/4 - Activating virtual environment..."
# shellcheck disable=SC1091
source "$VENV_DIR/bin/activate"

echo "Step 4/4 - Installing required packages..."
python -m pip install --upgrade pip
python -m pip install -r requirements.txt

deactivate

echo
echo "Setup complete."
echo "To start scraping, run:"
echo "  ./run_scraping.sh"
