#!/bin/sh
# Supervisor only sends the app folder as Docker build context.
set -eu
mkdir -p grocy-ica/bridge
cp bridge/*.py grocy-ica/bridge/
cp requirements.txt grocy-ica/
