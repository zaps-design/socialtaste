#!/usr/bin/env bash
# Regenerate several examples, three at a time: tools/run_examples.sh examples/01-* examples/02-*
set -euo pipefail
cd "$(dirname "$0")/.."
printf '%s\n' "$@" | xargs -P "${ST_PARALLEL:-3}" -I{} tools/run_example.sh {}
echo ALL_EXAMPLES_DONE
