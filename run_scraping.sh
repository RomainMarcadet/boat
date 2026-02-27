#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

if [ ! -d ".venv" ]; then
  echo "Error: .venv not found."
  echo "Run this first:"
  echo "  ./setup_scraping_env.sh"
  exit 1
fi

if [ ! -f "scrape_bateaux_ecoles.py" ]; then
  echo "Error: scrape_bateaux_ecoles.py not found in this folder."
  exit 1
fi

# shellcheck disable=SC1091
source ".venv/bin/activate"

if [ "$#" -eq 0 ]; then
  set -- -o "bateaux_ecoles_france.csv"
fi

OUTPUT_FILE="bateaux_ecoles_france.csv"
ARGS=("$@")
SHOWING_HELP="false"
for ((i = 0; i < ${#ARGS[@]}; i++)); do
  if [ "${ARGS[$i]}" = "-h" ] || [ "${ARGS[$i]}" = "--help" ]; then
    SHOWING_HELP="true"
  fi
  if [ "${ARGS[$i]}" = "-o" ] || [ "${ARGS[$i]}" = "--output" ]; then
    if [ $((i + 1)) -lt ${#ARGS[@]} ]; then
      OUTPUT_FILE="${ARGS[$((i + 1))]}"
    fi
  fi
done

python scrape_bateaux_ecoles.py "$@"

deactivate

if [ "$SHOWING_HELP" = "true" ]; then
  exit 0
fi

echo
echo "Scraping finished."
if [[ "$OUTPUT_FILE" = /* ]]; then
  echo "Output file: $OUTPUT_FILE"
else
  echo "Output file: $SCRIPT_DIR/$OUTPUT_FILE"
fi
