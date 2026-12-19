# Proof and test results

Verified build, 2026-12-19, Rattle 3237c1496bb7, from a clean clone of this repository:

```
$ THREADS=4 scripts/prove-program.sh markdown markdown out
[21:26:52] markdown: theorem
[21:26:58] markdown: verdict
[21:27:01] markdown: verified executable out/markdown
```

`bin/markdown-linux-x86_64` is this executable, SHA-256 `bfb23e606c2220f9852a42307ffef10b6791fe9ea77d186b08f9212bfe072fec`.

No goal is left open: the theorem step exits with 0 only when every goal of every function is proved, and the verdict links it with the standard library's theorems.

## CommonMark examples (spec.txt of the 0.31.2 tag)
```
out of scope, by reason: {'Entity and numeric character references': 20, 'Raw HTML': 31, 'Link reference definitions': 85, 'HTML blocks': 44, 'Link scheme not allowed': 4}
in scope: 465/465   out of scope: 23/187   all: 488/652
failures by section: {}
```

## Attack inputs
```
187 attack inputs and 5000 fuzz inputs: 0 unsafe outputs, 0 crashes, slowest 0.00s
```

## Slow inputs (n = 300000)
```
nested brackets          600001 bytes    0.032s  exit 0  600009 bytes out
nested images            900001 bytes    0.037s  exit 0  900009 bytes out
unclosed links          1200000 bytes    0.105s  exit 0  1200008 bytes out
unclosed brackets        300000 bytes    0.025s  exit 0  300008 bytes out
many closers             300000 bytes    0.007s  exit 0  300008 bytes out
emphasis openers         900000 bytes    0.057s  exit 0  900007 bytes out
emphasis closers         900000 bytes    0.056s  exit 0  900007 bytes out
mixed emphasis          1200001 bytes    0.126s  exit 0  4000016 bytes out
many stars               300000 bytes    0.002s  exit 0  7 bytes out
many underscores         300001 bytes    0.006s  exit 0  300009 bytes out
alternating             1200000 bytes    0.067s  exit 0  3150008 bytes out
backtick runs           1200000 bytes    0.036s  exit 0  2250001 bytes out
backtick ladder          299924 bytes    0.006s  exit 0  299932 bytes out
nested quotes            300002 bytes    0.015s  exit 0  1200378 bytes out
nested lists            9009000 bytes    0.555s  exit 0  12303 bytes out
deep list markers        600001 bytes    0.048s  exit 0  600320 bytes out
many lines               600000 bytes    0.050s  exit 0  600007 bytes out
link destinations        600005 bytes    0.012s  exit 0  600013 bytes out
autolink opens           300001 bytes    0.009s  exit 0  1200009 bytes out
many headings           1200000 bytes    0.037s  exit 0  3300000 bytes out
code fences             1200000 bytes    0.017s  exit 0  3750000 bytes out
lazy quote lines         600004 bytes    0.050s  exit 0  600036 bytes out
backslashes              300000 bytes    0.004s  exit 0  150008 bytes out
tabs                     300001 bytes    0.018s  exit 0  1200023 bytes out
unclosed link title      300007 bytes    0.006s  exit 0  300020 bytes out
entities                1500000 bytes    0.031s  exit 0  2700008 bytes out
nul bytes                300000 bytes    0.015s  exit 0  900008 bytes out
tabs after a marker      300002 bytes    0.007s  exit 0  300049 bytes out
markers and tabs         900000 bytes    0.006s  exit 0  7 bytes out
quotes and tabs          600001 bytes    0.059s  exit 0  2100329 bytes out
numbered markers and tabs   900001 bytes    0.075s  exit 0  1200288 bytes out
slowest: 0.55s
```
