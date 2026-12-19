# rattle-markdown

A Markdown to HTML converter written in [Rattle](https://github.com/anthropics/rattle), with a machine-checked
proof that its HTML can't run a script. Give it text from anyone and put what it writes straight into a web page.

[![The 24-second demo film: a post with three attacks goes through the converter and each comes out as plain text, thousands more follow, then the proof result](demo/preview.gif)](demo/rattle-markdown-demo.mp4)

The preview is silent; the film with music is [`demo/rattle-markdown-demo.mp4`](demo/rattle-markdown-demo.mp4).

```sh
$ printf '[click](javascript:alert(1)) <script>alert(1)</script> *ok*\n' | ./markdown
<p><a href="">click</a> &lt;script&gt;alert(1)&lt;/script&gt; <em>ok</em></p>
```

## What is proved

The verified build fails unless every proof checks, and the executable comes out of that build.

- **Its output can't run a script.** It writes only a fixed list of tags and attributes, escapes all text, and
  keeps a link only if it is relative or `http:`, `https:` or `mailto:`. The definition is `Safe` in
  [`markdown/specs/Lib.antt`](markdown/specs/Lib.antt).
- **It never panics**: no index out of bounds, no arithmetic overflow.
- **Converting always finishes**, for any input.
- **No undefined behaviour**, for any input.

Tested, not proved: all 465 in-scope CommonMark 0.31.2 examples pass, and none of 5,187 attack inputs got through.
The proofs assume Rattle's trusted base and a browser that parses HTML as the standard says. Details, with where
each property is proved: [`docs/PROOFS.md`](docs/PROOFS.md). More examples: [`examples/`](examples/).

## Quick start

You need Linux on x86-64 and a built Rattle toolchain ([`docs/BUILDING.md`](docs/BUILDING.md) says how to make
one), then:

```sh
export TOOLCHAIN=/path/to/rattle-toolchain
scripts/prove-program.sh markdown markdown out   # proves everything, writes out/markdown (seconds)
./out/markdown < post.md > post.html
```

## Supported Markdown

A subset of [CommonMark 0.31.2](https://spec.commonmark.org/0.31.2/): paragraphs, ATX and setext headings,
thematic breaks, indented and fenced code, block quotes, bullet and numbered lists, line breaks, emphasis, code
spans, backslash escapes, inline links and images with titles, and autolinks.

## Limits

- **Raw HTML** is shown as text, on purpose.
- **Link reference definitions** (`[name]: /url`) and **entity references** (`&copy;`) are left as text.
- **Links with other schemes**, such as `irc:` or `ftp:`, get `href=""`.
- It runs on **Linux on x86-64** only, the one target that Rattle proves programs for.
- Block quotes and lists nest at most 16 deep; deeper markers are read as text.
- Some Unicode punctuation is treated as letters when deciding emphasis.
- **Tabs** at the start of a line become spaces before parsing. Inside a fenced code block, a line that starts
  with a tab, or with `>` or a list marker and then a tab, loses that tab, so a Makefile in a code block comes
  out with spaces. Indented code keeps its tabs past the first 4 columns.
- It can still stop if it runs out of memory, and it waits until standard input closes.

## License

Apache-2.0. A few files are adapted from Rattle's examples (Copyright 2026 Anthropic PBC, Apache-2.0); `NOTICE`
lists them. The demo film's music was made with ElevenLabs and isn't covered by the license (see
[`demo/README.md`](demo/README.md)).
