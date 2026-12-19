#!/bin/bash
# Copyright 2026 The rattle-markdown authors
# SPDX-License-Identifier: Apache-2.0
# Checks the contracts of the standard library's crates (bazel/proofs.bzl's `contracts` step), into
# $RLIB/NAME.contracts, then their theorems, into $RLIB/NAME.untyped, which a verdict links.
# Takes about 2 minutes for the contracts and 8 for the theorems on 4 cores.
set -euo pipefail
source "$(dirname "$0")/common.sh"
cd "$RATTLE_SRC"
mapfile -t logic < <(logic_args "$LOGIC/logic_roots.txt")
declare -A depth=([core]=2 [os]=1 [access]=0 [heap]=4 [global]=-1 [alloc]=6 [std]=9)
step_args() { # CRATE: sets opts, lc, td for that crate
  local c=$1 b d
  below=(); for b in "${ORDER[@]}"; do [ "$b" = "$c" ] && break; below+=("$b"); done
  local deps=$( (echo library/core; sed -En 's|^ *(deps = \[)?"//([^"]*).*|\2|p' library/$c/BUILD.bazel) | sed 's|library/||' | sort -u)
  opts=(); for d in $deps; do [ "$d" = "$c" ] || opts+=(--interface "$RLIB/$d.rti" --codegen-interface "$RLIB/$d.rtc"); done
  lc=$(IFS=,; echo "${below[*]:+${below[*]},}$c")
  td=(); if [ "${depth[$c]}" -ge 0 ]; then td=(--max-type-depth "${depth[$c]}"); fi
}
for c in "${ORDER[@]}"; do
  step_args $c
  for b in "${below[@]}"; do opts+=(--contracts "$RLIB/$b.contracts"); done
  files=(); while read -r f; do
    case $f in specs/*) name=${f#specs/};; lemmas/*) name=Lemmas/${f#lemmas/};; *) name=../$f;; esac
    files+=(--antt "$name=$PWD/library/$c/$f")
  done < <(cd library/$c && { find specs lemmas -name '*.antt' 2>/dev/null || true; find proofs -path 'proofs/Impls*' -name '*.antt' 2>/dev/null; })
  echo "[$(date -u +%T)] $c: contracts"
  "$RATTLE" contracts --crate-name $c --library-crates "$lc" --output "$RLIB/$c.contracts" --threads "$THREADS" \
    --checked-logic "$LOGIC/checked-logic" --logic-hashes "$LOGIC/logic.hashes" "${logic[@]}" "${td[@]}" "${opts[@]}" "${files[@]}" --untracked library/$c/src/lib.rt
done
for c in "${ORDER[@]}"; do
  step_args $c
  for b in "${below[@]}" $c; do opts+=(--contracts "$RLIB/$b.contracts"); done
  files=(); while read -r f; do files+=(--antt "${f#proofs/}=$PWD/library/$c/$f"); done < <(cd library/$c && find proofs -name '*.antt')
  unp=(); while read -r m; do [ -n "$m" ] && unp+=(--unproved-module "$m"); done < <(sed -n '/unproved = \[/,/\]/p' library/$c/BUILD.bazel | grep -o '"[^"]*"' | tr -d '"')
  echo "[$(date -u +%T)] $c: theorem (${#unp[@]} modules left unproved by its BUILD file)"
  "$RATTLE" theorem --crate-name $c --library-crates "$lc" --output "$RLIB/$c.untyped" --threads "$THREADS" --checked-logic "$LOGIC/checked-logic" \
    --logic-hashes "$LOGIC/logic.hashes" "${logic[@]}" "${td[@]}" "${opts[@]}" "${unp[@]}" "${files[@]}" --sliced --untracked library/$c/src/lib.rt
done
echo "[$(date -u +%T)] library proofs done"
