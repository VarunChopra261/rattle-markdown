# rattle-markdown

A Markdown to HTML converter written in [Rattle](https://github.com/anthropics/rattle), with a proof that its
HTML can't run a script. You can give it text from anyone, such as a comment box, a forum post or a chat
message, and put what it writes straight into a web page.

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
the function `render`. The contract of `convert` in `markdown/src/main.rt` says that every output is `Safe`.

## What is proved, and what is tested

Proved by Rattle (the build fails unless every proof checks):

| Property | Where |
|---|---|
| Every output of `convert` is `Safe` | `convert`'s contract, and the invariant of `Html` in `markdown/src/html.rt` |
| The whole program has no undefined behaviour | The verdict of the executable |
| Text and attribute values can't contain `<`, `>` or `"` | `text_plain`, `href_clean` in `markdown/specs/Facts.antt` |
| A browser decoding a link's `href` finds the same scheme as the check, or none | `href_is_entities`, `safe_url_percent` in `markdown/specs/Facts.antt` |
| (RESULTS) | |

Tested only:

| Property | How |
|---|---|
| The HTML is what CommonMark says | (RESULTS) |
| No unsafe output | (RESULTS) |
| It never crashes, and stays fast | (RESULTS) |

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
- Some Unicode punctuation is treated as letters when deciding emphasis.

## Building

(RESULTS)

## Layout

| Path | What it holds |
|---|---|
| `markdown/src/html.rt` | The writer: the only code that adds bytes to the output, with the safety invariant |
| `markdown/src/md.rs` | The parser and renderer, which can only write through the writer |
| `markdown/src/main.rt` | `convert`, whose contract is the theorem, and the command line program |
| `markdown/specs/` | The safety promise (`Lib.antt`), lemmas about it (`Facts.antt`) and examples (`Examples.antt`) |
| `markdown/proofs/` | The proofs |
| `tests/` | CommonMark's examples, the attack inputs, the safety checker and the speed tests |
