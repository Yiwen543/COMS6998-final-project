#!/usr/bin/env bash
set -euo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
ROOT="$(cd "$HERE/../../.." && pwd)"

MPLCONFIGDIR=/tmp/mplconfig "$ROOT/.venv/bin/python" "$HERE/make_poster_figures.py"
/opt/homebrew/bin/python3 "$HERE/build_poster_html.py"
"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" \
  --headless --disable-gpu --no-pdf-header-footer \
  --print-to-pdf="$HERE/COMS6998_B5_Poster.pdf" \
  "file://$HERE/poster.html"
sips -s format png "$HERE/COMS6998_B5_Poster.pdf" --out "$HERE/COMS6998_B5_Poster_preview.png" >/dev/null
echo "Built $HERE/COMS6998_B5_Poster.pdf and $HERE/COMS6998_B5_Poster.md"
