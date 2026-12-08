#!/bin/sh
set -eu

package=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
export UV_TOOL_DIR="$1/environments" UV_TOOL_BIN_DIR="$1/bin" SAM2_BUILD_CUDA=0
uv tool install --managed-python --python 3.13 --reinstall-package cine3-openroto \
  --overrides "$package/overrides.txt" "$package"
