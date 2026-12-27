#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -p "case_*.py" -v
# second pass with a non-UTF-8 locale: files must still be read as UTF-8
LC_ALL=C LANG=C PYTHONUTF8=0 PYTHONDONTWRITEBYTECODE=1 python3 -X utf8=0 -m unittest discover -s tests -p "case_*.py"
