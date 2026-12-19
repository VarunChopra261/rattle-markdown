# Building and testing

## The toolchain

You need Linux on x86-64, a built Rattle compiler and its proved standard library, from Rattle commit
`3237c1496bb7566637d2bacf51c67d8c984d4e56`. Rattle's own build uses Bazel; the scripts in `scripts/` run the
same steps with the `rattle` command line. `TOOLCHAIN` names a folder that holds the compiler as
`bin/rattle` and Rattle's source tree (its `rattle/` folder, after its bootstrap) as `src/rattle`; the
scripts add `logic/` and `rlib/`:

```sh
export TOOLCHAIN=/path/to/rattle-toolchain
# Once, after building the compiler with Rattle's bootstrap.sh (see its README; hours on 4 cores):
scripts/setup-logic.sh      # checks the logic the proofs use (minutes)
scripts/build-library.sh    # compiles the standard library (seconds)
scripts/prove-library.sh    # proves it (about 10 minutes on 4 cores)
```

## The converter

With the same `TOOLCHAIN`:

```sh
scripts/prove-program.sh markdown markdown out   # proves everything; writes the verified executable out/markdown
scripts/theorem-only.sh markdown markdown out --trial   # lists any goal that isn't proved yet
scripts/build-unproved.sh markdown markdown out/markdown-dev   # a quick build with no proofs
```

## Tests

Get CommonMark 0.31.2's `spec.txt`, then:

```sh
curl -LO https://raw.githubusercontent.com/commonmark/commonmark-spec/0.31.2/spec.txt
python3 tests/spec_examples.py spec.txt tests/spec.json
python3 tests/run_spec.py out/markdown tests/spec.json
python3 tests/run_attacks.py out/markdown 5000   # inputs in tests/attacks/cases.json, made by tests/make_attacks.py
python3 tests/pathological.py out/markdown 300000
```

## Layout

| Path | What it holds |
|---|---|
| `markdown/src/html.rt` | The writer: the only code that adds bytes to the output, with the safety invariant |
| `markdown/src/md.rt` | The parser and renderer, which can only write through the writer |
| `markdown/src/main.rt` | `convert`, and `main`, whose contract is what the verdict claims |
| `markdown/src/cli.rt` | Reading standard input and writing standard output, adapted from Rattle's zlib example |
| `markdown/specs/` | The safety promise (`Lib.antt`), lemmas about it (`Facts.antt`, `Tags.antt`), examples (`Examples.antt`) and the claim about system calls (`Filter.antt`) |
| `markdown/proofs/` | The proofs and the loops' invariants |
| `tests/` | CommonMark's examples, the attack inputs, the safety checker and the speed tests |
| `examples/` | Sample inputs, the HTML the verified build wrote for them, and pictures of both |
| `demo/` | The demo film and the scripts that draw it and the example pictures |
| `scripts/` | The build steps, without Bazel |
| `native/` | The Windows and Mac build: standard Rust that `tools/to_rust.py` generates from `markdown/src` |
| `Dockerfile` | Runs the proved Linux program in Docker |
| `CLAUDE.md`, `.claude/` | Notes, a proof-checking hook and two ask rules for Claude Code |
| `results/RESULTS.md` | The output of the verified build and of each test run |

## Native builds

```sh
python3 tools/to_rust.py                                  # regenerate native/src from markdown/src
cargo build --release --manifest-path native/Cargo.toml   # native/target/release/markdown
python3 tests/compare.py native/target/release/markdown tests/spec.json   # same output as the proved program?
```

`.github/workflows/native.yml` does this on Windows, Mac and Linux for every push, and attaches the programs to
each published release.
