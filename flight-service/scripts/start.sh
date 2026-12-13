#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."

./scripts/migrate.sh
exec uv run python -m app.main
