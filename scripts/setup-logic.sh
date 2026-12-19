#!/bin/bash
# Copyright 2026 The rattle-markdown authors
# SPDX-License-Identifier: Apache-2.0
# Hashes and checks the logic that proofs use, as bazel/BUILD.bazel's `checked_logic` and
# `checked_linux_logic` do. Writes $LOGIC/{logic,linux}.hashes, {logic,linux}_roots.txt and the checked
# caches $LOGIC/checked-logic and $LOGIC/checked-linux. Takes a few minutes.
set -euo pipefail
source "$(dirname "$0")/common.sh"
mkdir -p "$LOGIC"
cd "$RATTLE_SRC"
# Each library of the three logics, in order, as "FOLDER NAME", with the folders that bootstrap.sh generates.
libraries() {
  sed -En "/name = \"(compiler|stated)_logic\"/,/^\)/ s|.*\"//(.*)\": \"(.*)\",|\1 \2|p; /^    name = \"$1\",/,/^\)/ s|.*\"//(.*)\": \"(.*)\",|\1 \2|p" bazel/BUILD.bazel | grep . |
    sed 's|^antt:std|antt/lib|; s|^antt:native|antt/lib/native|; s|^antt:reals|antt/lib/reals|; s|^antt:text|antt/lib/native-text|; s|^antt:|antt/port/|' |
    sed 's|^logic/linux/table|build/call-table|'
}
hash_all() { # NAME of the last logic, OUTPUT stem
  : > "$LOGIC/$2.hashes"; : > "$LOGIC/$2_roots.txt"
  libraries "$1" | while read -r folder library; do
    files=$(find -L "$folder/src" -name '*.antt' -printf '%P\n' | sort)
    [ -n "$files" ] || { echo "no files in $folder" >&2; exit 1; }
    bash bazel/hash_library.sh "$library" "$folder/src" $files >> "$LOGIC/$2.hashes"
    echo "$library $PWD/$folder/src" >> "$LOGIC/$2_roots.txt"
  done
}
hash_all logic logic
cp "$LOGIC/logic.hashes" "$LOGIC/linux.hashes"; cp "$LOGIC/logic_roots.txt" "$LOGIC/linux_roots.txt"
files=$(find -L logic/linux/host/src -name '*.antt' -printf '%P\n' | sort)
bash bazel/hash_library.sh RattleLinuxHost logic/linux/host/src $files >> "$LOGIC/linux.hashes"
echo "RattleLinuxHost $PWD/logic/linux/host/src" >> "$LOGIC/linux_roots.txt"
echo "$RATTLE_SRC" > "$LOGIC/source-path"
echo "[$(date -u +%T)] checking the logic"
rm -rf "$LOGIC/checked-logic" "$LOGIC/checked-linux"
"$RATTLE" logic --crate-name logic --output "$LOGIC/checked-logic" --threads "$THREADS" --logic-hashes "$LOGIC/logic.hashes" $(logic_args "$LOGIC/logic_roots.txt")
cp -R "$LOGIC/checked-logic" "$LOGIC/checked-linux"
"$RATTLE" logic --crate-name logic --output "$LOGIC/checked-linux" --threads "$THREADS" --logic-hashes "$LOGIC/linux.hashes" $(logic_args "$LOGIC/linux_roots.txt")
echo "[$(date -u +%T)] logic checked"
