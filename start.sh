#!/usr/bin/env sh
set -eu
cd "$(dirname "$0")"
python3 tools/serve_market.py --open
