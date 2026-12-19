# Copyright 2026 Varun Chopra
# SPDX-License-Identifier: Apache-2.0
"""Renders the demo film, demo/rattle-markdown-demo.mp4, at 1920 x 1080 and 60 fps.

Usage: python3 demo/video.py CONVERTER MUSIC FX_DIR OUT.mp4 [--proof] [--from S --to S]
  CONVERTER  the verified build, out/markdown; every HTML line in the film is its real output
  MUSIC      the mixed score, demo/score.wav (see demo/README.md)
  FX_DIR     the folder that holds fx.py, the compositor of the cinetic-studio skill
  --proof    a quarter-size silent preview, for checking timing

The page in the third scene is drawn by this script from the converter's HTML; it is not a browser capture.
"""
import argparse, json, math, os, subprocess, sys
import numpy as np
import cv2 as cv
from PIL import Image, ImageDraw, ImageFont

ap = argparse.ArgumentParser()
ap.add_argument('converter'); ap.add_argument('music'); ap.add_argument('fx'); ap.add_argument('out')
ap.add_argument('--proof', action='store_true')
ap.add_argument('--from', dest='t0', type=float, default=0); ap.add_argument('--to', dest='t1', type=float, default=24.0)
args = ap.parse_args()
sys.path.insert(0, args.fx)
import fx  # noqa: E402

W, H, FPS, END = 1920, 1080, 60, 24.0
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

BG, INK, DIM, LINE = (246, 245, 241), (28, 30, 34), (118, 122, 128), (226, 224, 218)
RED, GREEN, BLUE = (200, 52, 48), (22, 128, 82), (38, 88, 200)
TERM, TERM_INK, TERM_DIM = (27, 29, 33), (232, 232, 228), (140, 146, 152)
SANS = '/usr/share/fonts/opentype/inter/Inter-Medium.otf'
SANS_SEMI = '/usr/share/fonts/opentype/inter/Inter-SemiBold.otf'
MONO = '/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf'
_fonts = {}
def font(path, size):
    if (path, size) not in _fonts: _fonts[(path, size)] = ImageFont.truetype(path, size)
    return _fonts[(path, size)]

def convert(md):
    return subprocess.run([args.converter], input=md.encode(), capture_output=True, check=True).stdout.decode()

# ---- timing helpers (seconds)
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def ease_out(x): x = clamp(x); return 1 - (1 - x) ** 3
def ease_io(x): x = clamp(x); return x * x * (3 - 2 * x)
def prog(t, a, b): return clamp((t - a) / (b - a))

# ---- the content: a real post and the converter's real output
POST = open(os.path.join(HERE, 'post.md')).read()
HTML = convert(POST)
DANGER_IN = ['javascript:alert(document.cookie)', '<script>steal(document.cookie)</script>',
             '<img src=x onerror="alert(1)">']
# Each output line as segments; a ('flip', before, after, time) segment changes from the attacker's text
# to what the converter wrote, at that time.
out_lines = HTML.rstrip('\n').split('\n')
assert out_lines[1] == '<p><a href="">Claim it</a>', out_lines
assert out_lines[2] == '&lt;script&gt;steal(document.cookie)&lt;/script&gt;</p>', out_lines
assert out_lines[3] == '<p>&lt;img src=x onerror=&quot;alert(1)&quot;&gt;', out_lines
OUT_SEGS = [
    [('t', out_lines[0])],
    [('t', '<p><a '), ('flip', 'href="javascript:alert(document.cookie)"', 'href=""', 4.99), ('t', '>Claim it</a>')],
    [('flip', '<script>steal(document.cookie)</script>', '&lt;script&gt;steal(document.cookie)&lt;/script&gt;', 5.49), ('t', '</p>')],
    [('t', '<p>'), ('flip', '<img src=x onerror="alert(1)">', '&lt;img src=x onerror=&quot;alert(1)&quot;&gt;', 5.99)],
    [('t', out_lines[4])],
]

# Attack strings and their real outputs, for the fourth scene.
cases = json.load(open(os.path.join(ROOT, 'tests', 'attacks', 'cases.json')))
short = [c for c in cases if 14 <= len(c) <= 34 and '\n' not in c and '\t' not in c][:36]
PAIRS = []
for c in short:
    o = convert(c).strip()
    if o.startswith('<p>') and o.endswith('</p>'): o = o[3:-4]
    PAIRS.append((c, o))

# ---- drawing
def canvas(color=BG):
    return Image.new('RGB', (W, H), color)

def headline(img, text, t_in, t, size=60, y=148, color=INK, t_out=None):
    """One centered line. It arrives with a short shift into focus, and can leave the same way."""
    if t < t_in or (t_out is not None and t >= t_out + 10 / FPS): return img
    f = font(SANS, size)
    tw = f.getlength(text)
    layer = Image.new('RGBA', (int(tw) + 120, size + 80), (0, 0, 0, 0))
    ImageDraw.Draw(layer).text((60, 30), text, font=f, fill=color + (255,))
    a = ease_out((t - t_in) * FPS / 11)
    if t_out is not None and t >= t_out: a = 1 - ease_out((t - t_out) * FPS / 9)
    arr = arr_premul(np.array(layer))
    sigma = (1 - a) * 6
    if sigma > .3: arr = cv.GaussianBlur(arr, (0, 0), sigma)
    arr = (arr.astype(np.float32) * a).astype(np.uint8)
    x0 = int(W / 2 - tw / 2 - 60)
    y0 = y - size - 30 + int((1 - a) * 16)
    return Image.fromarray(fx.over(np.array(img), arr, (x0, y0)))

def arr_premul(arr):
    a = arr[..., 3:4].astype(np.float32) / 255
    rgb = (arr[..., :3].astype(np.float32) * a).astype(np.uint8)
    return np.dstack([rgb, arr[..., 3]])

def card(d, box, fill=(255, 255, 255), outline=LINE, r=22):
    d.rounded_rectangle(box, r, fill=fill, outline=outline, width=2)

def mono_line(d, x, y, segs, size, base_color, t=None):
    """Draws a line of (text, color, highlight) pieces; returns the end x."""
    f = font(MONO, size); cw = f.getlength('M')
    for text, color, hl, alpha in segs:
        w = cw * len(text)
        if hl and alpha > 0:
            mix = tuple(int(c * .16 * alpha + bg * (1 - .16 * alpha)) for c, bg in zip(hl, base_color))
            d.rectangle((x - 2, y - 4, x + w + 2, y + size + 8), fill=mix)
        d.text((x, y), text, font=f, fill=color)
        x += w
    return x

# ---- scene 1: the Markdown arrives, and the attacks in it light up (0 to 4 s)
EDITOR = (210, 250, 1710, 920)
NOTES = [(2.49, ('[Claim it]', 'runs when clicked')), (2.99, ('<script>', 'steals your login')),
         (3.49, ('<img', 'runs when it loads'))]
def scene_editor(t):
    img = canvas(); d = ImageDraw.Draw(img)
    card(d, EDITOR)
    d.text((EDITOR[0] + 40, EDITOR[1] + 30), 'post.md', font=font(SANS, 28), fill=DIM)
    d.line((EDITOR[0], EDITOR[1] + 84, EDITOR[2], EDITOR[1] + 84), fill=LINE, width=2)
    lines = POST.rstrip('\n').split('\n')
    total = sum(len(l) + 1 for l in lines)
    shown = int(total * ease_out(prog(t, -0.25, 1.55)))  # opens already typing
    hl = ease_out(prog(t, 1.99, 1.99 + 8 / FPS))
    size, lh = 40, 72
    y = EDITOR[1] + 124; used = 0
    for line in lines:
        vis = line[:max(0, shown - used)]; used += len(line) + 1
        segs = []; i = 0
        spans = [(line.find(s), len(s)) for s in DANGER_IN if s in line]
        for a, n in sorted(spans):
            if a > i: segs.append((vis[i:a], INK, None, 0))
            piece = vis[a:a + n]
            segs.append((piece, RED if hl > 0 else INK, RED, hl))
            i = a + n
        segs.append((vis[i:], INK, None, 0))
        endx = mono_line(d, EDITOR[0] + 48, y, [s for s in segs if s[0]], size, (255, 255, 255))
        if 0 < shown - (used - len(line) - 1) <= len(line) and t < 1.6:
            d.rectangle((endx + 2, y, endx + 5, y + size + 6), fill=BLUE)  # caret while typing
        for k, (tn, note) in enumerate(NOTES):
            if line.startswith(note[0]) and t >= tn:
                a = ease_out(prog(t, tn, tn + 10 / FPS))
                nf = font(SANS, 28)
                col = tuple(int(c * a + 255 * (1 - a)) for c in RED)
                d.text((EDITOR[2] - 40 - nf.getlength(note[1]) + int((1 - a) * 20), y + 6), note[1], font=nf, fill=col)
        y += lh
    img = headline(img, 'Markdown from anyone', 0.10, t, t_out=1.87)
    img = headline(img, 'Even from an attacker', 1.99, t)
    return img

# ---- scene 2: the converter writes HTML, and each attack turns harmless (4 to 8 s)
TERMBOX = (150, 250, 1770, 860)
def scene_terminal(t):
    img = canvas(); d = ImageDraw.Draw(img)
    card(d, TERMBOX, fill=TERM, outline=TERM)
    for k, c in enumerate([(236, 106, 94), (244, 191, 79), (98, 197, 84)]):
        d.ellipse((TERMBOX[0] + 30 + k * 30, TERMBOX[1] + 28, TERMBOX[0] + 46 + k * 30, TERMBOX[1] + 44), fill=c)
    size, lh = 34, 66
    x0, y = TERMBOX[0] + 56, TERMBOX[1] + 86
    prompt = '$ ./markdown < post.md'
    mono_line(d, x0, y, [(prompt[:int(len(prompt) * ease_out(prog(t, 3.95, 4.20)))], TERM_DIM, None, 0)], size, TERM)
    y += lh + 18
    for k, segs in enumerate(OUT_SEGS):
        if t < 4.22 + k * 0.07: break  # lines stream in
        pieces = []
        for s in segs:
            if s[0] == 't':
                pieces.append((s[1], TERM_INK, None, 0))
            else:
                _, before, after, tf = s
                p = ease_out(prog(t, tf, tf + 9 / FPS))
                if p <= 0: pieces.append((before, (255, 120, 110), (255, 90, 80), 1.2))
                else: pieces.append((after, (120, 222, 160), (80, 220, 140), 1.4 * p + .01))
        mono_line(d, x0, y, pieces, size, TERM)
        for tn, row, note in [(6.24, 1, 'a link to nowhere'), (6.49, 2, 'plain text'), (6.74, 3, 'plain text')]:
            if k == row and t >= tn:
                a = ease_out(prog(t, tn, tn + 10 / FPS)); nf = font(SANS, 28)
                col = tuple(int(c * a + b * (1 - a)) for c, b in zip((120, 222, 160), TERM))
                d.text((TERMBOX[2] - 50 - nf.getlength(note) + int((1 - a) * 20), y + 4), note, font=nf, fill=col)
        y += lh
    img = headline(img, 'The converter writes HTML that can\u2019t run a script', 4.10, t, size=56)
    return img

# ---- scene 3: that HTML in a page (8 to 12 s). Drawn from the HTML above, not captured from a browser.
PAGE = (300, 250, 1620, 930)
def scene_page(t):
    img = canvas(); d = ImageDraw.Draw(img)
    card(d, PAGE)
    d.rounded_rectangle((PAGE[0] + 30, PAGE[1] + 24, PAGE[2] - 30, PAGE[1] + 70), 23, fill=(240, 239, 235))
    d.text((PAGE[0] + 60, PAGE[1] + 33), 'comments.example / post 1', font=font(SANS, 24), fill=DIM)
    x, y = PAGE[0] + 70, PAGE[1] + 120
    d.text((x, y), 'Free prize, click below', font=font(SANS_SEMI, 54), fill=INK); y += 100
    body = font(SANS, 32)
    d.text((x, y), 'Claim it', font=body, fill=BLUE)
    lw = body.getlength('Claim it'); d.line((x, y + 40, x + lw, y + 40), fill=BLUE, width=2)
    claim = (x, y, x + lw, y + 40)
    sx = x + lw + 14; stext = '<script>steal(document.cookie)</script>'
    sel = ease_io(prog(t, 10.99, 11.45))
    if sel > 0:
        d.rectangle((sx - 2, y - 2, sx + body.getlength(stext) * sel, y + 42), fill=(206, 222, 250))
    d.text((sx, y), stext, font=body, fill=INK)
    script_box = (sx, y, sx + body.getlength(stext), y + 40); y += 64
    d.text((x, y), '<img src=x onerror="alert(1)">', font=body, fill=INK); y += 64
    d.text((x, y), 'Thanks for reading!', font=font('/usr/share/fonts/opentype/inter/Inter-MediumItalic.otf', 32), fill=INK)
    # the pointer goes to the link and clicks on the downbeat; the link has nowhere to go
    p = ease_io(prog(t, 8.45, 9.85))
    cx, cy = 1500 + (claim[0] + 60 - 1500) * p, 860 + (claim[1] + 22 - 860) * p
    q = ease_io(prog(t, 10.55, 10.99))  # then over to the script text, and drag across it
    cx, cy = cx + (script_box[0] - cx) * q, cy + (script_box[1] + 22 - cy) * q
    cx += (script_box[2] - script_box[0]) * ease_io(prog(t, 10.99, 11.45))
    if t >= 11.45:
        a = ease_out(prog(t, 11.45, 11.62)); nf = font(SANS, 28)
        lab = 'just text: it never runs'
        lx = script_box[2] + 24
        d.rounded_rectangle((lx, script_box[1] - 2, lx + nf.getlength(lab) + 32, script_box[1] + 44), 10,
                            fill=tuple(int(c * a + 255 * (1 - a)) for c in (232, 244, 236)))
        d.text((lx + 16, script_box[1] + 4), lab, font=nf, fill=tuple(int(c * a + 255 * (1 - a)) for c in GREEN))
    if t >= 9.99:
        r = 10 + 60 * ease_out(prog(t, 9.99, 10.4)); a = 1 - prog(t, 9.99, 10.4)
        if a > 0: d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=tuple(int(BLUE[i] * a + 255 * (1 - a)) for i in range(3)), width=3)
        sb = font(MONO, 26)
        tag = 'href=""  goes nowhere'
        bx, by = PAGE[0] + 30, PAGE[3] - 70
        k = ease_out(prog(t, 10.05, 10.25))
        d.rounded_rectangle((bx, by, bx + sb.getlength(tag) + 40, by + 46), 10, fill=(232, 244, 236))
        d.text((bx + 20, by + 8), tag[:int(len(tag) * k)], font=sb, fill=GREEN)
    d.polygon([(cx, cy), (cx, cy + 34), (cx + 9, cy + 26), (cx + 16, cy + 40), (cx + 22, cy + 37),
               (cx + 15, cy + 24), (cx + 26, cy + 23)], fill=INK, outline=(255, 255, 255))
    img = headline(img, 'Safe to put straight into a web page', 8.05, t, size=56)
    return img

# ---- scene 4: thousands of attacks cross the converter (12 to 16 s)
ROWS = 9
def rows(d, t, strength):
    """Rows of real attacks moving left; past the middle each shows what the converter made of it."""
    mid = W // 2
    f = font(MONO, 26); cw = f.getlength('M')
    top = 250
    def tone(c): return tuple(int(v * strength + b * (1 - strength)) for v, b in zip(c, BG))
    for r in range(ROWS):
        y = top + r * 62
        speed = 520 + 210 * ((r * 7) % 5)
        offset = (r * 389) % 900
        x = W + 60 - offset - (t - 11.8) * speed; k = r * 4
        while x < W + 40:
            src, out = PAIRS[k % len(PAIRS)]
            # Past the line, a string has been through the converter; before it, it is still the attack.
            done = x + cw * len(src) / 2 < mid
            text, color = (out, GREEN) if done else (src, RED)
            if x + cw * len(text) > -40:
                d.text((x, y), text, font=f, fill=tone(color))
            x += cw * max(len(src), len(out)) + 90; k += 1

def scene_barrage(t):
    img = canvas(); d = ImageDraw.Draw(img)
    mid = W // 2
    f = font(MONO, 26); top = 250
    rows(d, t, 1.0)
    # the converter, as a line the strings cross
    d.rectangle((mid - 3, top - 30, mid + 3, top + ROWS * 62), fill=INK)
    # quiet the edges so the read stays clear
    arr = np.array(img).astype(np.float32)
    xs = np.linspace(0, 1, W)
    fade = np.clip(np.minimum(xs, 1 - xs) / .12, 0, 1)[None, :, None]
    arr = arr * fade + np.array(BG, np.float32) * (1 - fade)
    img = Image.fromarray(arr.astype(np.uint8)); d = ImageDraw.Draw(img)
    # the count
    n = int(5187 * ease_io(prog(t, 12.2, 15.4)))
    big = font(SANS_SEMI, 44)
    left = f'{n:,} attacks tried'
    d.text((mid - 40 - big.getlength(left), 880), left, font=big, fill=INK)
    d.text((mid + 40, 880), '0 got through', font=big, fill=GREEN)
    d.text((mid - 40 - font(SANS, 26).getlength('the attack'), 210), 'the attack', font=font(SANS, 26), fill=DIM)
    d.text((mid + 40, 210), 'what came out', font=font(SANS, 26), fill=DIM)
    img = headline(img, 'Every attack comes out as plain text', 12.10, t, size=56, y=150)
    return img

# ---- scene 5: proved, not just tested (16 to 20 s), and the CommonMark count (20 to 22 s)
LOG = ['$ scripts/prove-program.sh markdown markdown out', '[21:26:52] markdown: theorem',
       '[21:26:58] markdown: verdict', '[21:27:01] markdown: verified executable out/markdown']
CLAIMS = [(16.99, 'Its HTML can\u2019t run a script'), (17.99, 'It never panics'), (18.99, 'It always finishes')]
def scene_proof(t):
    img = canvas(); d = ImageDraw.Draw(img)
    rows(d, t, 0.07 * (1 - prog(t, 18.5, 19.9)))  # the attacks keep coming, faintly, as the proofs run
    f = font(SANS, 46)
    for k, (tc, text) in enumerate(CLAIMS):
        if t < tc: continue
        a = ease_out(prog(t, tc, tc + 12 / FPS))
        y = 380 + k * 96 + int((1 - a) * 24)
        col = tuple(int(c * a + b * (1 - a)) for c, b in zip(INK, BG))
        tw = f.getlength(text)
        x = W / 2 - tw / 2 + 28
        d.ellipse((x - 52, y + 14, x - 24, y + 42), fill=tuple(int(c * a + b * (1 - a)) for c, b in zip(GREEN, BG)))
        d.line((x - 45, y + 28, x - 39, y + 35, x - 30, y + 21), fill=(255, 255, 255), width=4)
        d.text((x, y), text, font=f, fill=col)
    # the build log types underneath, as the proofs run
    card(d, (360, 760, 1560, 990), fill=TERM, outline=TERM)
    times = [16.0, 17.49, 18.49, 19.49]
    for k, (tl, line) in enumerate(zip(times, LOG)):
        if t < tl: continue
        n = int(len(line) * ease_out(prog(t, tl, tl + .3)))
        mono_line(d, 400, 784 + k * 48, [(line[:n], TERM_DIM if k < 3 else (120, 222, 160), None, 0)], 26, TERM)
    img = headline(img, 'Proved by Rattle, not just tested', 16.00, t, size=64, y=220)
    return img

def scene_count(t):
    img = canvas(); d = ImageDraw.Draw(img)
    n = int(465 * ease_out(prog(t, 20.0, 20.9)))
    big = font(SANS_SEMI, 120)
    s = f'{n} of 465'
    d.text((W / 2 - big.getlength(s) / 2, 430), s, font=big, fill=INK)
    sub = font(SANS, 40); line = 'in-scope CommonMark examples pass'
    d.text((W / 2 - sub.getlength(line) / 2, 600), line, font=sub, fill=DIM)
    return img

def scene_mark(t):
    img = canvas(); d = ImageDraw.Draw(img)
    name = font(SANS_SEMI, 96); line = font(SANS, 38); small = font(MONO, 28)
    a = ease_out(prog(t, 21.99, 21.99 + 14 / FPS)); dy = int((1 - a) * 18)
    def put(text, f, y, color, aa):
        col = tuple(int(c * aa + b * (1 - aa)) for c, b in zip(color, BG))
        d.text((W / 2 - f.getlength(text) / 2, y), text, font=f, fill=col)
    put('rattle-markdown', name, 400 + dy, INK, a)
    put('Markdown to HTML, proved safe with Rattle', line, 540 + dy, INK, a)
    b = ease_out(prog(t, 22.35, 22.35 + 14 / FPS))
    put('github.com/VarunChopra261/rattle-markdown  \u00b7  Apache-2.0', small, 650, DIM, b)
    return img

# ---- the edit
def plate(img): return np.array(img, np.uint8)

def frame(t):
    if t < 3.86: return plate(scene_editor(t))
    if t < 4.14:  # resolution cut: the script tag collapses into blocks and opens as the terminal
        i = (t - 3.86) / (4.14 - 3.86)
        return fx.coarse_cut(plate(scene_editor(t)), plate(scene_terminal(t)), i, origin=(960, 520), cell=48, peak=7 / 17)
    if t < 7.86: return plate(scene_terminal(t))
    if t < 8.14:  # the terminal splits open onto the page
        i = (t - 7.86) / (8.14 - 7.86)
        return fx.split(plate(scene_terminal(t)), plate(scene_page(t)), i, pivot=.5, axis='x', bend=.2, roll=.3)
    if t < 11.86: return plate(scene_page(t))
    if t < 12.14:  # rows of the page slide out as rows of attacks slide in
        i = (t - 11.86) / (12.14 - 11.86)
        return fx.bands(plate(scene_page(t)), plate(scene_barrage(t)), i, cuts=[360, 540, 720],
                        order=[.3, 0, .2, .45], lag=.4, blur=20, direction=-1)
    if t < 15.99: return plate(scene_barrage(t))
    if t < 19.99: return plate(scene_proof(t))
    if t < 21.99: return plate(scene_count(t))
    return plate(scene_mark(t))

def main():
    scale = 4 if args.proof else 1
    w, h = W // scale, H // scale
    n0, n1 = int(round(args.t0 * FPS)), int(round(args.t1 * FPS))
    cmd = ['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{w}x{h}', '-r', str(FPS), '-i', '-']
    if not args.proof:
        cmd += ['-ss', f'{args.t0}', '-i', args.music, '-map', '0:v', '-map', '1:a', '-c:a', 'aac', '-b:a', '192k', '-shortest']
    cmd += ['-c:v', 'libx264', '-preset', 'slow' if not args.proof else 'veryfast', '-crf', '18' if not args.proof else '28',
            '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709',
            '-color_range', 'tv', '-movflags', '+faststart', args.out]
    enc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for n in range(n0, n1):
        fr = frame(n / FPS)
        if scale > 1: fr = cv.resize(fr, (w, h), interpolation=cv.INTER_AREA)
        enc.stdin.write(np.ascontiguousarray(fr).tobytes())
    enc.stdin.close(); enc.wait()

if __name__ == '__main__':
    main()
