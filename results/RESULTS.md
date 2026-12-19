# Proof and test results

Verified build, 2026-12-19, Rattle 3237c1496bb7, from clean step caches:

```
$ THREADS=4 scripts/prove-program.sh markdown markdown out
[18:22:13] markdown: theorem
[18:22:20] markdown: verdict
[18:22:23] markdown: verified executable /tmp/rm/out-final/markdown
```

No goal is left open: the theorem step exits with 0 only when every goal of every function is proved, and the verdict links it with the standard library's theorems.

## CommonMark examples
```
out of scope, by reason: {'Entity and numeric character references': 20, 'Raw HTML': 32, 'Link reference definitions': 85, 'HTML blocks': 46, 'Link scheme not allowed': 4}
in scope: 464/465   out of scope: 24/190   all: 488/655
failures by section: {'Tabs': 1}
```

## Attack inputs
```
187 attack inputs and 5000 fuzz inputs: 0 unsafe outputs, 0 crashes, slowest 0.00s
```

## Slow inputs (n = 300000)
```
nested brackets          600001 bytes    0.048s  exit 0  600009 bytes out
nested images            900001 bytes    0.052s  exit 0  900009 bytes out
unclosed links          1200000 bytes    0.129s  exit 0  1200008 bytes out
unclosed brackets        300000 bytes    0.034s  exit 0  300008 bytes out
many closers             300000 bytes    0.007s  exit 0  300008 bytes out
emphasis openers         900000 bytes    0.088s  exit 0  900007 bytes out
emphasis closers         900000 bytes    0.079s  exit 0  900007 bytes out
mixed emphasis          1200001 bytes    0.179s  exit 0  4000016 bytes out
many stars               300000 bytes    0.002s  exit 0  7 bytes out
many underscores         300001 bytes    0.007s  exit 0  300009 bytes out
alternating             1200000 bytes    0.085s  exit 0  3150008 bytes out
backtick runs           1200000 bytes    0.044s  exit 0  2250001 bytes out
backtick ladder          299924 bytes    0.006s  exit 0  299932 bytes out
nested quotes            300002 bytes    0.016s  exit 0  1200378 bytes out
nested lists            9009000 bytes    0.695s  exit 0  12303 bytes out
deep list markers        600001 bytes    0.062s  exit 0  600320 bytes out
many lines               600000 bytes    0.061s  exit 0  600007 bytes out
link destinations        600005 bytes    0.012s  exit 0  600013 bytes out
autolink opens           300001 bytes    0.009s  exit 0  1200009 bytes out
many headings           1200000 bytes    0.040s  exit 0  3300000 bytes out
code fences             1200000 bytes    0.020s  exit 0  3750000 bytes out
lazy quote lines         600004 bytes    0.067s  exit 0  600036 bytes out
backslashes              300000 bytes    0.005s  exit 0  150008 bytes out
tabs                     300001 bytes    0.018s  exit 0  1200023 bytes out
unclosed link title      300007 bytes    0.006s  exit 0  300020 bytes out
entities                1500000 bytes    0.031s  exit 0  2700008 bytes out
nul bytes                300000 bytes    0.015s  exit 0  900008 bytes out
slowest: 0.69s
```
