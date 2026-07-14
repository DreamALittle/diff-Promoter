#!/usr/bin/env bash
set -euo pipefail

script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
project_root="$(cd "$script_dir/.." && pwd)"
cd "$project_root"

if ! command -v python >/dev/null 2>&1; then
  echo "Error: python was not found. Please activate the Python environment first." >&2
  exit 1
fi

if [ ! -f "requirements.txt" ]; then
  echo "Error: requirements.txt was not found in $project_root." >&2
  exit 1
fi

echo "Using Python: $(python -c 'import sys; print(sys.executable)')"
python -m pip install -r requirements.txt
