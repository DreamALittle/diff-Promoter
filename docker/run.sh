#!/usr/bin/env bash
set -euo pipefail

script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
project_root="$(cd "$script_dir/.." && pwd)"
image="${PRODIFF_ONTOLOGY_IMAGE:-prodiff-ontology:latest}"
build="${PRODIFF_ONTOLOGY_BUILD:-0}"

show_usage() {
  cat <<'EOF'
Usage:
  ./docker/run.sh build
  ./docker/run.sh help
  ./docker/run.sh generate <enzyme_name> [num_samples]
  ./docker/run.sh class <class_id> [num_samples]
  ./docker/run.sh score [input_file]

Examples:
  ./docker/run.sh build
  ./docker/run.sh generate MIOX 20
  ./docker/run.sh class 2 10
  ./docker/run.sh score generated_MIOX_20.txt

Environment:
  PRODIFF_ONTOLOGY_IMAGE   Docker image name (default: prodiff-ontology:latest)
  PRODIFF_ONTOLOGY_BUILD   Set to 1 to build before running
EOF
}

if [ "${1:-}" = "help" ] || [ "${1:-}" = "-h" ] || [ "${1:-}" = "--help" ]; then
  show_usage
  exit 0
fi

if [ "${1:-}" = "build" ]; then
  docker build -f "$script_dir/Dockerfile" -t "$image" "$project_root"
  exit 0
fi

if [ "$build" = "1" ]; then
  docker build -f "$script_dir/Dockerfile" -t "$image" "$project_root"
fi

docker run --rm -it \
  -v "$project_root:/app" \
  -w /app \
  "$image" \
  python main.py \
  "$@"
