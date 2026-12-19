#!/bin/bash
# Copyright 2026 Varun Chopra
# SPDX-License-Identifier: Apache-2.0
# Claude Code Stop hook: before Claude finishes, check every proof if the converter's source changed.
# Exit 2 sends the failing goals back to Claude. Without a toolchain it only warns.
cd "${CLAUDE_PROJECT_DIR:-.}" || exit 0
[ -z "$(git status --porcelain -- markdown)" ] && exit 0
if [ -z "${TOOLCHAIN:-}" ] || [ ! -x "$TOOLCHAIN/bin/rattle" ]; then
  echo "markdown/ changed, but TOOLCHAIN isn't set, so the proofs weren't checked" >&2
  exit 0
fi
scripts/prove-program.sh markdown markdown out 1>&2 || exit 2
