# Copyright 2026 The rattle-markdown authors
# SPDX-License-Identifier: Apache-2.0
# An independent check of the safety promise, using Python's own HTML tokenizer: every tag is on the
# allowlist with only its allowed attributes, every href/src is relative or http/https/mailto after the
# browser's own decoding, and nothing else can start markup.
import html.parser, re, urllib.parse
TAGS = {'p': set(), 'h1': set(), 'h2': set(), 'h3': set(), 'h4': set(), 'h5': set(), 'h6': set(),
        'em': set(), 'strong': set(), 'code': {'class'}, 'pre': set(), 'blockquote': set(), 'ul': set(),
        'ol': {'start'}, 'li': set(), 'a': {'href', 'title'}, 'img': {'src', 'alt', 'title'}, 'hr': set(), 'br': set()}
def scheme_ok(u):
    # What a browser does first: strip leading/trailing C0 and spaces, drop tabs and newlines.
    u = u.strip('\x00\x01\x02\x03\x04\x05\x06\x07\x08\t\n\x0b\x0c\r\x0e\x0f\x10\x11\x12\x13\x14\x15\x16\x17\x18\x19\x1a\x1b\x1c\x1d\x1e\x1f ')
    u = re.sub('[\t\n\r]', '', u)
    m = re.match(r'([A-Za-z][A-Za-z0-9+.\-]*):', u)
    return (not m) or m.group(1).lower() in ('http', 'https', 'mailto')
class Check(html.parser.HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True); self.problems = []
    def tag(self, t, attrs):
        if t not in TAGS: self.problems.append('tag ' + t); return
        for k, v in attrs:
            if k not in TAGS[t]: self.problems.append(f'attribute {k} on {t}')
            elif k in ('href', 'src') and not scheme_ok(v or ''): self.problems.append(f'url {v!r}')
            elif k == 'class' and not (v or '').startswith('language-'): self.problems.append('class ' + v)
            elif k == 'start' and not (v or '').isdigit(): self.problems.append('start ' + v)
    def handle_starttag(self, t, a): self.tag(t, a)
    def handle_startendtag(self, t, a): self.tag(t, a)
    def handle_endtag(self, t):
        if t not in TAGS: self.problems.append('end tag ' + t)
    def handle_comment(self, d): self.problems.append('comment')
    def handle_decl(self, d): self.problems.append('declaration')
    def handle_pi(self, d): self.problems.append('processing instruction')
    def unknown_decl(self, d): self.problems.append('unknown declaration')
def problems(out: str):
    c = Check(); c.feed(out); c.close()
    # Raw text after "<" that the tokenizer took as text would also be a problem.
    if re.search(r'<(?!/?(p|h[1-6]|em|strong|code|pre|blockquote|ul|ol|li|a|img|hr|br)[ >/])', out):
        c.problems.append('stray <')
    return c.problems
