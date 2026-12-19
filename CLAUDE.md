# Commands
- Every script needs `TOOLCHAIN` set to a built Rattle toolchain (Rattle commit 3237c14, see docs/BUILDING.md).
- The check that counts: `scripts/prove-program.sh markdown markdown out`. It fails unless every proof checks,
  prints each open goal with what is known there, and writes the verified `out/markdown`. Takes seconds.
- Open goals only: `scripts/theorem-only.sh markdown markdown out --trial`
- Quick build with no proofs: `scripts/build-unproved.sh markdown markdown out/markdown-dev`
- Tests (first make `tests/spec.json` from the 0.31.2 tag's `spec.txt`, see docs/BUILDING.md):
  `python3 tests/run_spec.py out/markdown tests/spec.json`, `python3 tests/run_attacks.py out/markdown 5000`,
  `python3 tests/pathological.py out/markdown 300000`. Add `--show all` to run_spec.py to print failures.
- One input: `printf '...' | out/markdown`

# Conventions
- Only `Html` in markdown/src/html.rt writes output bytes; md.rt must go through it. Don't add another path.
- `Safe` and `render` in markdown/specs/Lib.antt and `main`'s contract are the promise. Edits to Lib.antt and
  proofs/Guarantee.antt ask first (.claude/settings.json), and Guarantee.antt fails if `main`'s claim changes.
- Every function in md.rt and html.rt is `#[total]`. A new loop needs an invariant and a measure in
  markdown/proofs/Invariants.antt, under the name `md-FUNCTION` or `html-FUNCTION`.
- In md.rt use `plus`, `minus` and `at` rather than raw `+`, `-` and indexing, so that the overflow and bounds
  goals prove themselves.
- After a change in output, rerun all three test scripts and update the numbers in README.md, docs/PROOFS.md
  and results/RESULTS.md, and regenerate examples/*.html and their pictures (`python3 demo/examples.py`).
- native/src/md.rs and html.rs are generated: after changing markdown/src, run `python3 tools/to_rust.py`,
  then `python3 tests/compare.py out/markdown tests/spec.json --record` with the proved build, and check the
  native build with `cargo build --release --manifest-path native/Cargo.toml` and tests/compare.py.
- New files start with `Copyright 2026 Varun Chopra` and `SPDX-License-Identifier: Apache-2.0`. Files adapted
  from Rattle keep Anthropic's header and are listed in NOTICE.

# Gotchas
- bin/markdown-linux-x86_64 is the proved build that releases ship; replace it after a proved rebuild and update
  its SHA-256 in results/RESULTS.md.
- A Stop hook (.claude/hooks/prove-on-stop.sh) runs the proofs when markdown/ has changes and `TOOLCHAIN` is set.
- CommonMark counts are for the 0.31.2 tag (652 examples); the spec's master branch has 655.
- `normalize` in md.rt expands tabs in a line's prefix before parsing; README.md lists what that costs.
