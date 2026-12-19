# Copyright 2026 Varun Chopra
# SPDX-License-Identifier: Apache-2.0
"""Checks that a build gives byte-for-byte the same output as the proved program, on CommonMark's examples,
the attack inputs, the examples/ folder and 20,000 random inputs. tests/expected.json holds a hash of each of
the proved program's outputs, so no Linux machine is needed to check a Windows or Mac build.
Usage: compare.py CONVERTER spec.json            check a build
       compare.py PROVED spec.json --record       rewrite tests/expected.json from the proved program"""
import glob, hashlib, json, os, random, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
conv, specf = sys.argv[1], sys.argv[2]
record = '--record' in sys.argv

def inputs():
    for ex in json.load(open(specf)):
        yield ex['markdown'].encode()
    for c in json.load(open(os.path.join(HERE, 'attacks', 'cases.json'))):
        yield c.encode('utf-8', 'surrogateescape')
    for f in sorted(glob.glob(os.path.join(ROOT, 'examples', '*.md'))):
        yield open(f, 'rb').read()
    frag = ['<', '>', '"', "'", '&', '&#58;', 'javascript:', 'data:', 'http://x', 'mailto:', '[', ']', '(', ')',
            '![', '*', '**', '_', '`', '```', '~~~', '\\', '\n', '\n\n', '    ', '\t', '\t\t', '> ', '>\t', '- ',
            '-\t', '* ', '1. ', '1)\t', '# ', '## ', 'a', 'b c', 'onerror=', '<script>', '</script>', '\x00',
            '\r\n', '\r', '\u00a0', 'é', '—', '<a@b.c>', '<http://x>', '---', '===', ' "t"', ' (t)', '|']
    rnd = random.Random(7)
    for _ in range(20000):
        yield ''.join(rnd.choice(frag) for _ in range(rnd.randint(1, 50))).encode('utf-8', 'surrogateescape')

def digest(b): return hashlib.sha256(b).hexdigest()[:16]

got = []
for data in inputs():
    r = subprocess.run([conv], input=data, capture_output=True, timeout=20)
    got.append(digest(r.stdout) if r.returncode == 0 else f'exit {r.returncode}')
path = os.path.join(HERE, 'expected.json')
if record:
    json.dump(got, open(path, 'w'))
    print(f'recorded {len(got)} outputs')
    sys.exit(0)
want = json.load(open(path))
diff = [i for i, (a, b) in enumerate(zip(got, want)) if a != b]
if len(got) != len(want): print(f'{len(got)} inputs, but {len(want)} recorded'); sys.exit(1)
print(f'{len(got)} inputs: {len(got) - len(diff)} match the proved program, {len(diff)} differ')
for i in diff[:10]: print('  differs at input', i)
sys.exit(1 if diff else 0)
