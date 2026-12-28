#!/bin/sh
set -eu
project_root=$(CDPATH= cd -- "$(dirname -- "$0")/../../.." && pwd)
cd "$project_root"
. .venv/bin/activate
exec uv run python docs/v2/html/serve.py "$@"
