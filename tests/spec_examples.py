# Copyright 2026 The rattle-markdown authors
# SPDX-License-Identifier: Apache-2.0
# Extracts the examples from CommonMark's spec.txt (its own format: a fence of 32 backticks
# + " example", the Markdown, a line ".", the HTML, the closing fence; "→" stands for a tab).
import json, re, sys
lines = open(sys.argv[1], encoding='utf-8').read().split('\n')
out = []; section = ''; i = 0; n = 0
fence = '`' * 32
while i < len(lines):
    l = lines[i]
    m = re.match(r'^#{1,6} (.*)$', l)
    if m and not l.startswith(fence): section = m.group(1).strip()
    if l.startswith(fence + ' example'):
        md = []; html = []; i += 1
        while lines[i] != '.': md.append(lines[i]); i += 1
        i += 1
        while not lines[i].startswith(fence): html.append(lines[i]); i += 1
        n += 1
        tab = lambda s: s.replace('\u2192', '\t')
        out.append({'example': n, 'section': section,
                    'markdown': tab('\n'.join(md) + '\n') if md else '',
                    'html': tab('\n'.join(html) + '\n') if html else ''})
    i += 1
json.dump(out, open(sys.argv[2], 'w'), indent=0)
print(len(out))
