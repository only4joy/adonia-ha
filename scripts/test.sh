#!/bin/sh
# Alle Tests. Die Kartentests laufen ohne das Home-Assistant-Testplugin.
set -e
cd "$(dirname "$0")/.."
pytest tests/integration -q "$@"
pytest tests/card -q -p no:homeassistant "$@"
