# Copyright 2026 The rattle-markdown authors
# SPDX-License-Identifier: Apache-2.0
# Runs the attack inputs and random fuzz through a converter, and checks each output with the oracle.
# Usage: run_attacks.py CONVERTER [FUZZ_COUNT]
import json, random, subprocess, sys, time, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from safety_oracle import problems
conv = sys.argv[1]; nfuzz = int(sys.argv[2]) if len(sys.argv) > 2 else 2000
cases = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'attacks/cases.json')))
bad = 0; crashes = 0; slowest = 0.0
def run(s):
    global bad, crashes, slowest
    t = time.time()
    r = subprocess.run([conv], input=s.encode('utf-8', 'surrogateescape'), capture_output=True, timeout=20)
    slowest = max(slowest, time.time() - t)
    if r.returncode != 0: crashes += 1; print('CRASH', r.returncode, repr(s)[:200]); return
    p = problems(r.stdout.decode('utf-8', 'replace'))
    if p: bad += 1; print('UNSAFE', p, repr(s)[:200], repr(r.stdout[:300]))
for c in cases: run(c)
frag = ['<', '>', '"', "'", '&', '&#58;', '&colon;', 'javascript', 'JaVaScRiPt', ':', 'data:', 'vbscript:', 'http://', 'mailto:',
        '[', ']', '(', ')', '![', '*', '**', '_', '`', '```', '~~~', '\\', '\n', '\n\n', '    ', '\t', '> ', '- ', '1. ', '# ',
        'a', 'b c', 'onerror=', 'onclick="alert(1)"', 'alert(1)', '<script>', '</script>', '<img src=x ', '%3A', '\x00', '\x01',
        '\u00a0', '\u2028', 'é', '—', '<a@b.c>', '<http://x>', '---', '===', '|', '{', '}', '/', '?', '#', ' "t"', " 't'", ' (t)']
rnd = random.Random(1)
for k in range(nfuzz):
    run(''.join(rnd.choice(frag) for _ in range(rnd.randint(1, 60))))
print(f'{len(cases)} attack inputs and {nfuzz} fuzz inputs: {bad} unsafe outputs, {crashes} crashes, slowest {slowest:.2f}s')
