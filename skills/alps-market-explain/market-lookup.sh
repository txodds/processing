#!/usr/bin/env bash
set -euo pipefail

skill_dir=$(cd -P -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
exec python3 "$skill_dir/../_shared/alps_market_lookup.py" "$@"
