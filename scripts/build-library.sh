#!/bin/bash
# Copyright 2026 The rattle-markdown authors
# SPDX-License-Identifier: Apache-2.0
# Compiles Rattle's standard library (core .. std) without Bazel, into $RLIB: for each crate NAME.rti,
# .rtc, .rtg, .rtb and the O3 object .rto, as bazel/rules.bzl does for a library. Takes about 15 s.
set -euo pipefail
source "$(dirname "$0")/common.sh"
mkdir -p "$RLIB"
cd "$RATTLE_SRC"
declare -A deps
for c in "${ORDER[@]}"; do
  deps[$c]=$( (echo library/core; sed -En 's|^ *(deps = \[)?"//([^"]*).*|\2|p' library/$c/BUILD.bazel) | sed 's|library/||' | sort -u | tr '\n' ' ')
done
below=()
for c in "${ORDER[@]}"; do
  opts=()
  for d in ${deps[$c]}; do [ "$d" = "$c" ] || opts+=(--interface "$RLIB/$d.rti" --codegen-interface "$RLIB/$d.rtc"); done
  common=(--library-crates $LIBS --crate-name $c)
  root=library/$c/src/lib.rt
  echo "[$(date -u +%T)] $c"
  "$RATTLE" interface "${common[@]}" --output "$RLIB/$c.rti" --codegen-output "$RLIB/$c.rtc" "${opts[@]}" "$root"
  "$RATTLE" bodies "${common[@]}" --output "$RLIB/$c.rtb" --export-output "$RLIB/$c.rtg" "${opts[@]}" "$root"
  "$RATTLE" object "${common[@]}" --output "$RLIB/$c.rto" -O3 "$RLIB/$c.rtb" "${below[@]}"
  ln -sf "$c.rto" "$RLIB/$c.rts"
  below+=("$RLIB/$c.rtb")
done
echo "[$(date -u +%T)] library done in $RLIB"
