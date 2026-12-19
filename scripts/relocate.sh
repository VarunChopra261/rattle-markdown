#!/bin/bash
# Copyright 2026 The rattle-markdown authors
# SPDX-License-Identifier: Apache-2.0
# After the toolchain is copied to another folder: points the lists of the logic's libraries at its src/.
set -euo pipefail
source "$(dirname "$0")/common.sh"
old=$(cat "$LOGIC/source-path")
for f in "$LOGIC"/logic_roots.txt "$LOGIC"/linux_roots.txt; do
  sed -i "s|$old|$RATTLE_SRC|" "$f"
done
echo "$RATTLE_SRC" > "$LOGIC/source-path"
echo "the logic's libraries are now read from $RATTLE_SRC"
