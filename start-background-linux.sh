#!/bin/sh
# Compatibility launcher: Adreplacer now runs only with its desktop window open.
set -eu
cd "$(dirname "$0")"
exec .venv/bin/python -m adreplacer.app "$@"
