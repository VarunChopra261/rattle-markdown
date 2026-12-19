# Copyright 2026 Varun Chopra
# SPDX-License-Identifier: Apache-2.0
# Draws examples/NAME.png: the Markdown in examples/NAME.md beside the HTML that the converter
# wrote to examples/NAME.html, with the parts that the converter defused marked.
# Usage: python3 demo/examples.py   (run from the repository's root)
import json
from PIL import Image, ImageDraw, ImageFont

MONO = '/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf'
SANS = '/usr/share/fonts/opentype/inter/Inter-Medium.otf'
BG, PANEL, INK, DIM = (246, 245, 241), (255, 255, 255), (28, 30, 34), (120, 124, 130)
BAD, GOOD = (200, 52, 48), (22, 128, 82)

# The parts to mark: in the input what an attacker tried, in the output what it became.
MARKS = json.load(open('demo/marks.json'))

def spans(text, needles):
    """Character ranges of text that any needle covers."""
    cover = [False] * len(text)
    for n in needles:
        start = 0
        while (i := text.find(n, start)) >= 0:
            for k in range(i, i + len(n)): cover[k] = True
            start = i + 1
    return cover

def panel(draw, x, y, w, h, title, text, needles, color, font, label):
    draw.rounded_rectangle((x, y, x + w, y + h), 18, fill=PANEL, outline=(226, 224, 218), width=2)
    draw.text((x + 28, y + 22), title, font=label, fill=DIM)
    cover = spans(text, needles)
    cols = int((w - 56) / font.getlength('M'))
    # Wrap long lines, keeping each piece's offset in the text so that marks line up.
    lines, i = [], 0
    for raw in text.split('\n'):
        k = 0
        while True:
            seg = raw[k:k + cols] if k == 0 else raw[k:k + cols - 2]
            lines.append((('' if k == 0 else '  '), seg, i + k))
            k += len(seg)
            if k >= len(raw): break
        i += len(raw) + 1
    cw, lh = font.getlength('M'), int(font.size * 1.55)
    for row, (lead, seg, off) in enumerate(lines):
        yy = y + 74 + row * lh
        xx = x + 28 + len(lead) * cw
        for j, ch in enumerate(seg):
            on = cover[off + j]
            if on:
                draw.rectangle((xx + j * cw - 1, yy - 3, xx + (j + 1) * cw + 1, yy + font.size + 5),
                               fill=tuple(int(c * .14 + 255 * .86) for c in color))
            draw.text((xx + j * cw, yy), ch, font=font, fill=color if on else INK)
    return 74 + len(lines) * lh + 28

def card(name):
    md = open(f'examples/{name}.md').read().rstrip('\n')
    html = open(f'examples/{name}.html').read().rstrip('\n')
    font, label = ImageFont.truetype(MONO, 22), ImageFont.truetype(SANS, 24)
    W, pad, gap = 1800, 48, 36
    pw = (W - 2 * pad - gap) // 2
    probe = ImageDraw.Draw(Image.new('RGB', (1, 1)))
    m = MARKS.get(name, {'in': [], 'out': []})
    h = max(panel(probe, 0, 0, pw, 10, '', md, [], INK, font, label),
            panel(probe, 0, 0, pw, 10, '', html, [], INK, font, label))
    img = Image.new('RGB', (W, h + 2 * pad), BG)
    d = ImageDraw.Draw(img)
    panel(d, pad, pad, pw, h, 'Markdown in', md, m['in'], BAD, font, label)
    panel(d, pad + pw + gap, pad, pw, h, 'HTML out, from the verified build', html, m['out'], GOOD, font, label)
    img.save(f'examples/{name}.png', optimize=True)

for n in ['comment', 'attack', 'docs']:
    card(n)
    print('examples/' + n + '.png')
