# rattle-markdown

Turn Markdown into HTML that is safe to put on a web page, even when the Markdown comes from strangers.

Most converters try to strip out dangerous code and hope they caught it all. This one comes with a proof,
checked by a computer, that its HTML can't run a script.

[![The 24-second demo film: a post with three attacks goes through the converter and each comes out as plain text, thousands more follow, then the proof result](demo/preview.gif)](demo/rattle-markdown-demo.mp4)

The preview is silent. [Watch the film with music](demo/rattle-markdown-demo.mp4).

## Why it matters

Comment boxes, forums and chats let anyone type Markdown. Anyone can also type a `<script>` tag or a link that
runs code when clicked. rattle-markdown turns both into harmless text:

```sh
$ printf '[click](javascript:alert(1)) <script>alert(1)</script> *ok*\n' | ./markdown
<p><a href="">click</a> &lt;script&gt;alert(1)&lt;/script&gt; <em>ok</em></p>
```

The link now goes nowhere, the script is shown as plain text, and the normal Markdown still works.

## What is guaranteed

It is written in [Rattle](https://github.com/anthropics/rattle), a programming language whose compiler checks
proofs about the code. If any proof fails, the program isn't built. These are proved:

- **The HTML it writes can't run a script**, whatever the input.
- **It never crashes** on any input, and has no memory errors.
- **It always finishes.**

It is also tested. It gives the right result on all 465 official CommonMark examples for the features it
supports, and none of 5,187 known attacks and random inputs got through.

[`docs/PROOFS.md`](docs/PROOFS.md) says exactly what is proved, where, and what the proofs assume. More examples
are in [`examples/`](examples/).

## Try it

You need Linux on an x86-64 computer and a built Rattle toolchain.
[`docs/BUILDING.md`](docs/BUILDING.md) explains how to build one. Then:

```sh
export TOOLCHAIN=/path/to/rattle-toolchain
scripts/prove-program.sh markdown markdown out   # checks every proof and builds out/markdown
./out/markdown < post.md > post.html
```

## What it supports

Headings, paragraphs, line breaks, bold and italic, lists, quotes, code (inline, indented and fenced), links,
images and horizontal rules. It follows [CommonMark 0.31.2](https://spec.commonmark.org/0.31.2/) for these.

## What it doesn't do

- **HTML that you type** is shown as text, never run. This is on purpose.
- **Reference-style links** (`[name]: /url`) and **named characters** like `&copy;` stay as plain text.
- **Links of other kinds**, such as `irc:` or `ftp:`, are emptied (`href=""`). Only `http:`, `https:`,
  `mailto:` and relative links are kept.
- It runs only on **Linux on x86-64**, the one system that Rattle checks programs for.
- Quotes and lists can nest **16 levels** deep. Deeper ones show as text.
- Some non-English punctuation counts as letters when it decides what is bold or italic.
- **Tabs** at the start of a line become spaces. In a fenced code block, a line that starts with a tab, or
  with `>` or a list marker and then a tab, loses that tab, so a Makefile in a code block comes out with
  spaces. Indented code keeps its tabs after the first 4 columns.
- Like any program, it can stop if it runs out of memory. It waits until its input ends.

## License

Apache-2.0. A few files are adapted from Rattle's examples (Copyright 2026 Anthropic PBC, Apache-2.0); `NOTICE`
lists them. The demo film's music was made with ElevenLabs and isn't covered by this license (see
[`demo/README.md`](demo/README.md)).
