#!/bin/bash
# Validate the fixed VM200 download mount. Preview unless explicitly confirmed.
set -euo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
exec /usr/bin/python3 -I -B media_clean.py "$@"
