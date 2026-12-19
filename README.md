# rattle-markdown

A Markdown to HTML converter written in [Rattle](https://github.com/anthropics/rattle), with a machine-checked
proof that its HTML can't run a script. You can give it text from anyone, such as a comment box, a forum post
or a chat message, and put what it writes straight into a web page.

```sh
$ printf '# Hi\n\n[click](javascript:alert(1)) <script>alert(1)</script> *ok*\n' | ./markdown
<h1>Hi</h1>
<p><a href="">click</a> &lt;script&gt;alert(1)&lt;/script&gt; <em>ok</em></p>
```

## The safety promise

Every byte that the converter writes comes from this list, and from nothing else:

- **Tags from a fixed list.** `<p>`, `<h1>`–`<h6>`, `<em>`, `<strong>`, `<code>`, `<pre>`, `<blockquote>`, `<ul>`,
  `<ol>`, `<li>`, `<hr />`, `<br />`, `<a>` and `<img>`, and their closing tags. Never `<script>`, `<style>`,
  `<iframe>` or any other tag.
- **Text, escaped.** Each `&`, `<`, `>` and `"` of the reader's text is written as `&amp;`, `&lt;`, `&gt;` or `&quot;`,
  so text can't start a tag or leave an attribute.
- **Only these attributes:** `href` and `title` on links, `src`, `alt` and `title` on images, `class="language-…"`
  on code blocks and `start` on numbered lists. Never `onclick`, `onerror`, `style` or any other. Every value is
  in double quotes and escaped.
- **Only safe links.** A URL is written only if a browser would read it as relative, or with the scheme
  `http:`, `https:` or `mailto:`, in any case. Anything else, such as `javascript:`, `vbscript:`, `data:` or
  `file:`, becomes `href=""`. Bytes outside a short safe set are written as `%` and two hex digits, so the
  browser reads the same scheme that the check saw.

`markdown/specs/Lib.antt` states this as a definition, `Safe`: the output is a list of pieces, each written by
the function `render`. That file is the part to read and review: the proofs only have to convince the
checker, but the definition has to say what you mean.

## What is proved, and what is tested

**Proved by Rattle.** The verified build fails unless every proof checks, and the executable comes out of
that build.

| Property | Where |
|---|---|
| Whatever the program writes to standard output is, at every moment, the start of a `Safe` output; when it exits with 0, it read all its input and the whole output is `Safe` | `main`'s contract in `markdown/src/main.rt`, which is what the verdict states; `markdown/proofs/Guarantee.antt` spells the claim out |
| Every result of `convert` is `Safe` | `convert`'s contract, and the invariant of `Html` in `markdown/src/html.rt` |
| The program never panics: no index out of bounds, no arithmetic overflow | `#![never_panics]` in `main.rt` |
| Converting always ends, for any input | every function of `md.rt` and `html.rt` is `#[total]`; the loops' measures are in `markdown/proofs/Invariants.antt` |
| No undefined behaviour, for any input | the verdict of the executable |
| Text and attribute values can't contain `<`, `>` or `"` | `text_plain`, `href_clean` in `markdown/specs/Facts.antt` |
| A browser decoding a link's `href` finds the same scheme as the check, or none | `href_is_entities`, `safe_url_percent` in `markdown/specs/Facts.antt` |
| In any `Safe` output, every `<` starts an allowed tag | `safe_tags_ok` in `markdown/specs/Tags.antt` |

What the proofs assume: Rattle's trusted base (its proof checker, front end, models of x86 and Linux, and
standard library contracts; see Rattle's `docs/THREAT_MODEL.md`), and that a browser parses HTML as the
standard says. The program can still be stopped by running out of memory, as any program can. Reading
standard input ends when the input does, so a pipe that never closes keeps it waiting.

**Tested only.** These are claims about behaviour that no proof covers.

| Property | How | Result |
|---|---|---|
| The HTML is what CommonMark says | the examples of CommonMark 0.31.2 that use only the supported features (`tests/run_spec.py`) | 464 of 465 pass; the one failure is a tab inside a list item. Of the 190 out-of-scope examples, 24 happen to pass too |
| No unsafe output, checked a second way | 187 known XSS strings and 5,000 random inputs, checked by an HTML parser against the allowlist (`tests/run_attacks.py`) | 0 unsafe outputs, 0 crashes |
| It stays fast on hostile input | 19 inputs built to be slow, 0.3 to 9 MB each (`tests/pathological.py`) | slowest 0.7 s, for 9 MB of nested lists |

## Supported Markdown

A subset of [CommonMark 0.31.2](https://spec.commonmark.org/0.31.2/):

- Paragraphs, ATX (`#`) and setext (`===`) headings, thematic breaks, indented and fenced code blocks, block
  quotes, bullet and numbered lists (tight and loose), hard and soft line breaks.
- Emphasis and strong emphasis, code spans, backslash escapes, inline links and images with titles, and
  autolinks (`<https://…>`, `<name@example.com>`).

Not supported, on purpose or for now:

- **Raw HTML** is shown as text. That is the point of a safe converter.
- **Link reference definitions** (`[name]: /url`) and **entity references** (`&copy;`) are left as text.
- **Links with other schemes**, such as `irc:` or `ftp:`, get `href=""`.
- Block quotes and lists nest at most 16 deep; deeper markers are read as text.
- Some Unicode punctuation is treated as letters when deciding emphasis.

## Building

You need a built Rattle compiler and its proved standard library. Rattle's own build uses Bazel; the scripts in
`scripts/` run the same steps with the `rattle` command line (built from Rattle commit
`3237c1496bb7566637d2bacf51c67d8c984d4e56`).

```sh
export TOOLCHAIN=/path/to/rattle-toolchain   # holds bin/rattle, rlib/, logic/ and src/
scripts/prove-program.sh markdown markdown out   # proves everything; writes the verified executable out/markdown
scripts/theorem-only.sh markdown markdown out --trial   # lists any goal that isn't proved yet
scripts/build-unproved.sh markdown markdown out/markdown-dev   # a quick build with no proofs
```

To run the tests, get CommonMark's `spec.txt` (from github.com/commonmark/commonmark-spec), then:

```sh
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
| `scripts/` | The build steps, without Bazel |
| `results/RESULTS.md` | The output of the verified build and of each test run |

## License

Apache-2.0. `markdown/src/cli.rt`, `markdown/specs/Filter.antt`, `markdown/proofs/Cli.antt` and
`markdown/proofs/Events.antt` are adapted from Rattle's examples (Copyright 2026 Anthropic PBC, Apache-2.0).
