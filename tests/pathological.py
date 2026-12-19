# Copyright 2026 The rattle-markdown authors
# SPDX-License-Identifier: Apache-2.0
# Inputs known to make Markdown parsers slow (from the pathological tests of cmark and others).
# Usage: pathological.py CONVERTER [SIZE]
import subprocess, sys, time
conv = sys.argv[1]; n = int(sys.argv[2]) if len(sys.argv) > 2 else 30000
cases = {
 'nested brackets': '[' * n + 'a' + ']' * n, 'nested images': '![' * n + 'a' + ']' * n,
 'unclosed links': '[a](' * n, 'unclosed brackets': '[' * n, 'many closers': ']' * n,
 'emphasis openers': '*a ' * n, 'emphasis closers': 'a* ' * n, 'mixed emphasis': '*_' * n + 'a' + '_*' * n,
 'many stars': '*' * n, 'many underscores': '_' * n + 'a', 'alternating': 'a**b' * n,
 'backtick runs': '`a``' * n, 'backtick ladder': ''.join('`' * i + 'a' for i in range(1, int((2 * n) ** 0.5))),
 'nested quotes': '>' * n + ' a', 'nested lists': ''.join('  ' * i + '- a\n' for i in range(3000)),
 'deep list markers': '- ' * n + 'a', 'many lines': 'a\n' * n, 'link destinations': '[a](' + '(' * n + ')' * n + ')',
 'autolink opens': '<' * n + 'a', 'many headings': '# a\n' * n, 'code fences': '```\n' * n,
 'lazy quote lines': '> a\n' + 'b\n' * n, 'backslashes': '\\' * n, 'tabs': '\t' * n + 'a',
 'unclosed link title': '[a](b "' + 'c' * n, 'entities': '&amp;' * n, 'nul bytes': '\x00' * n,
 'tabs after a marker': '-' + '\t' * n + 'a', 'markers and tabs': '- \t' * n,
 'quotes and tabs': '>\t' * n + 'a', 'numbered markers and tabs': '1.\t' * n + 'a',
}
worst = 0
for name, s in cases.items():
    t = time.time()
    r = subprocess.run([conv], input=s.encode(), capture_output=True, timeout=600)
    dt = time.time() - t; worst = max(worst, dt)
    print(f'{name:22s} {len(s):8d} bytes  {dt:7.3f}s  exit {r.returncode}  {len(r.stdout)} bytes out')
print(f'slowest: {worst:.2f}s')
