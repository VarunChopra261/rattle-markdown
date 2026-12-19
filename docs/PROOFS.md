# What is proved, and what is tested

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

## Proofs and tests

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
| The HTML is what CommonMark says | the examples of CommonMark 0.31.2 that use only the supported features (`tests/run_spec.py`) | all 465 pass. Of the 187 out-of-scope examples, 23 happen to pass too |
| No unsafe output, checked a second way | 187 known XSS strings and 5,000 random inputs, checked by an HTML parser against the allowlist (`tests/run_attacks.py`) | 0 unsafe outputs, 0 crashes |
| It stays fast on hostile input | 31 inputs built to be slow, 0.3 to 9 MB each (`tests/pathological.py`) | slowest 0.6 s, for 9 MB of nested lists |

The output of the latest verified build and of each test run is in [`results/RESULTS.md`](../results/RESULTS.md).

## Supported Markdown, exactly

A subset of [CommonMark 0.31.2](https://spec.commonmark.org/0.31.2/):

- Paragraphs, ATX (`#`) and setext (`===`) headings, thematic breaks, indented and fenced code blocks, block
  quotes, bullet and numbered lists (tight and loose), hard and soft line breaks.
- Emphasis and strong emphasis, code spans, backslash escapes, inline links and images with titles, and
  autolinks (`<https://…>`, `<name@example.com>`).

The README lists what is left out.
