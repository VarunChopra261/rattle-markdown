# Copyright 2026 The rattle-markdown authors
# SPDX-License-Identifier: Apache-2.0
# Runs CommonMark's examples through a converter and reports what passes.
# Usage: run_spec.py CONVERTER spec.json [--show SECTION]
import json, re, subprocess, sys, collections
conv, specf = sys.argv[1], sys.argv[2]
show = sys.argv[4] if len(sys.argv) > 4 and sys.argv[3] == '--show' else None
OUT_OF_SCOPE = {'HTML blocks', 'Raw HTML', 'Link reference definitions', 'Entity and numeric character references'}
ALLOWED = re.compile(r'</?(p|h[1-6]|em|strong|code|pre|blockquote|ul|ol|li|a|img|hr|br)\b')
def reason(ex):
    """Why an example is outside what this converter supports, or None."""
    if ex['section'] in OUT_OF_SCOPE: return ex['section']
    if re.search(r'<(a |img |!--)', ex['markdown']): return 'Raw HTML'
    for u in re.findall(r'(?:href|src)="([^"]*)"', ex['html']):
        m = re.match(r'([A-Za-z][A-Za-z0-9+.-]*):', u)
        if m and m.group(1).lower() not in ('http', 'https', 'mailto'): return 'Link scheme not allowed'
    if re.search(r'(?m)^ {0,3}(> ?)*\[[^\]]+\]:', ex['markdown']): return 'Link reference definitions'
    if re.search(r'&[A-Za-z#][A-Za-z0-9]*;', ex['markdown']): return 'Entity and numeric character references'
    return None
def in_scope(ex):
    if reason(ex): return False
    if re.search(r'(?m)^ {0,3}(> ?)*\[[^\]]+\]:', ex['markdown']): return False  # a reference definition
    if re.search(r'&[A-Za-z#][A-Za-z0-9]*;', ex['markdown']): return False      # an entity
    tags = re.findall(r'</?[a-zA-Z][a-zA-Z0-9]*', ex['html'])
    return all(ALLOWED.match(t + '>') or ALLOWED.match(t + ' ') for t in tags)
d = json.load(open(specf))
tot = collections.Counter(); ok = collections.Counter(); fails = []
for ex in d:
    scope = 'in' if in_scope(ex) else 'out'
    r = subprocess.run([conv], input=ex['markdown'].encode(), capture_output=True, timeout=10)
    got = r.stdout.decode('utf-8', 'replace')
    tot[scope] += 1
    if r.returncode == 0 and got == ex['html']: ok[scope] += 1
    elif scope == 'in': fails.append((ex, got, r.returncode))
why = collections.Counter(reason(ex) for ex in d if reason(ex))
print('out of scope, by reason:', dict(why))
print(f"in scope: {ok['in']}/{tot['in']}   out of scope: {ok['out']}/{tot['out']}   all: {ok['in']+ok['out']}/{len(d)}")
by = collections.Counter(f[0]['section'] for f in fails)
print('failures by section:', dict(by))
for ex, got, rc in fails:
    if show and (show == 'all' or ex['section'] == show):
        print('=== example', ex['example'], ex['section'], 'rc', rc)
        print(repr(ex['markdown'])); print('want', repr(ex['html'])); print('got ', repr(got))
