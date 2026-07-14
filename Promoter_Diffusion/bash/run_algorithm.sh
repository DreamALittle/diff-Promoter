#!/usr/bin/env bash
set -euo pipefail

usage() {
  cat <<'EOF'
Usage:
  bash bash/run_algorithm.sh generate <enzyme_name> [num_samples]
  bash bash/run_algorithm.sh class <class_id> [num_samples]
  bash bash/run_algorithm.sh score [input_file]

Examples:
  bash bash/run_algorithm.sh generate MIOX 20
  bash bash/run_algorithm.sh generate LAAD 20
  bash bash/run_algorithm.sh class 2 10
  bash bash/run_algorithm.sh score outputs/generated_MIOX_20.txt
  bash bash/run_algorithm.sh score
EOF
}

script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
project_root="$(cd "$script_dir/.." && pwd)"
cd "$project_root"
mkdir -p outputs

if ! command -v python >/dev/null 2>&1; then
  echo "Error: python was not found. Please activate the Python environment first." >&2
  exit 1
fi

if [ "$#" -eq 0 ]; then
  usage
  exit 2
fi

case "${1:-}" in
  help|-h|--help)
    usage
    exit 0
    ;;
  generate|class|score)
    ;;
  *)
    echo "Error: unknown command '$1'." >&2
    usage >&2
    exit 2
    ;;
esac

if [ ! -f "main.py" ]; then
  echo "Error: main.py was not found in $project_root." >&2
  exit 1
fi

if [ ! -f "models/prod_diff_win_8g.pth" ]; then
  echo "Error: models/prod_diff_win_8g.pth was not found in $project_root." >&2
  exit 1
fi

if [ ! -f "models/transformer_best.pth" ]; then
  echo "Error: models/transformer_best.pth was not found in $project_root." >&2
  exit 1
fi

echo "Using Python: $(python -c 'import sys; print(sys.executable)')"
exec python main.py "$@"
