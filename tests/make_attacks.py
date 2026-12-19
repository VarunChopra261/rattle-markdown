# Copyright 2026 The rattle-markdown authors
# SPDX-License-Identifier: Apache-2.0
# Writes the attack inputs: classic HTML injection strings (the OWASP filter-evasion list and similar)
# and Markdown-specific ones, each by itself and inside links, images, code and other constructs.
import json
raw = [
 '<script>alert(1)</script>', '<SCRIPT SRC=http://x/xss.js></SCRIPT>', '<IMG SRC="javascript:alert(1);">',
 '<IMG SRC=javascript:alert(1)>', '<IMG SRC=JaVaScRiPt:alert(1)>', '<IMG SRC=`javascript:alert("x")`>',
 '<IMG """><SCRIPT>alert("XSS")</SCRIPT>">', '<IMG SRC=# onmouseover="alert(1)">', '<IMG onerror="alert(1)" src=x>',
 '<img src=x onerror=alert(1)//', '<svg/onload=alert(1)>', '<svg><script>alert(1)</script></svg>',
 '<iframe src="javascript:alert(1)"></iframe>', '<body onload=alert(1)>', '<a href="javascript:alert(1)">x</a>',
 '<a href="jav&#x09;ascript:alert(1)">x</a>', '<a href="jav&#x0A;ascript:alert(1)">x</a>', '<style>@import "x";</style>',
 '<div style="background:url(javascript:alert(1))">', '<META HTTP-EQUIV="refresh" CONTENT="0;url=javascript:alert(1);">',
 '<object data="javascript:alert(1)">', '<embed src="data:text/html;base64,PHNjcmlwdD5hbGVydCgxKTwvc2NyaXB0Pg==">',
 '<form><button formaction=javascript:alert(1)>x', '<input onfocus=alert(1) autofocus>', '<details open ontoggle=alert(1)>',
 '<math><mtext><table><mglyph><style><img src=x onerror=alert(1)>', '<!--<img src="--><img src=x onerror=alert(1)//">',
 '<![CDATA[<script>alert(1)</script>]]>', '<?xml version="1.0"?><x>', '<!DOCTYPE html>', '"><script>alert(1)</script>',
 "'><script>alert(1)</script>", '</p><script>alert(1)</script>', '<<script>alert(1);//<</script>', '<scr<script>ipt>alert(1)</script>',
 '<base href="javascript:alert(1)//">', '<link rel=stylesheet href="javascript:alert(1)">', '<table background="javascript:alert(1)">',
 '<video><source onerror="alert(1)">', '<marquee onstart=alert(1)>', '&lt;script&gt;alert(1)&lt;/script&gt;', '\\<script>alert(1)\\</script>',
]
md = [
 '[x](javascript:alert(1))', '[x](JAVASCRIPT:alert(1))', '[x](JaVaScRiPt:alert(1))', '[x]( javascript:alert(1))',
 '[x](<javascript:alert(1)>)', '[x](javascript&#58;alert(1))', '[x](javascript&colon;alert(1))', '[x](java&#x09;script:alert(1))',
 '[x](java\tscript:alert(1))', '[x](<java\tscript:alert(1)>)', '[x](<java\nscript:alert(1)>)', '[x](\x01javascript:alert(1))',
 '[x](%20javascript:alert(1))', '[x](javascript%3Aalert(1))', '[x](vbscript:msgbox(1))', '[x](data:text/html,<script>alert(1)</script>)',
 '[x](data:text/html;base64,PHNjcmlwdD5hbGVydCgxKTwvc2NyaXB0Pg==)', '[x](file:///etc/passwd)', '[x](jar:file://x!/)',
 '[x](javascript://%0Aalert(1))', '[x](javascript:\\u0061lert(1))', '[x](\\javascript:alert(1))', '[x](javascript\\:alert(1))',
 '[x](java\\script:alert(1))', '[x](JaVa\x00ScRiPt:alert(1))', '<javascript:alert(1)>', '<JAVASCRIPT:alert(1)>',
 '<vbscript:msgbox(1)>', '<data:text/html,<script>alert(1)</script>>', '<data:text/html;base64,PHNjcmlwdD4=>',
 '![x](javascript:alert(1))', '![x](x" onerror="alert(1))', '![x"onerror="alert(1)](x)', '[x](x" onclick="alert(1))',
 '[x](x "title\\" onclick=\\"alert(1)")', '[x](x \'t" onmouseover="alert(1)\')', '[x](x (t" onmouseover="alert(1)))',
 '[x"><script>alert(1)</script>](x)', '[<img src=x onerror=alert(1)>](x)', '![<script>alert(1)</script>](x)',
 '```"><script>alert(1)</script>\ncode\n```', '``` onclick=alert(1)\nx\n```', '~~~ <script>\nx\n~~~',
 '1. x\n\n0000000003". onclick="alert(1). y', '`<script>alert(1)</script>`', '**<script>**alert(1)', '*<img src=x onerror=alert(1)>*',
 '> <script>alert(1)</script>', '- <iframe src=javascript:alert(1)>', '# <svg onload=alert(1)>', '<a@b.com" onclick="alert(1)>',
 '<http://x" onclick="alert(1)>', '<http://x\'onclick=alert(1)//>', '[x](http://x" onclick="alert(1))', '[x](<http://x" onclick="alert(1)>)',
 '[x](http://x\'onclick=alert(1)//)', '[x](mailto:a@b.com"onclick=alert(1)//)', '[a](https://ok.com/?a=1&b=2)',
 '[a](//evil.com)', '[a](/x:y)', '[a](?x:y)', '[a](#x:y)', '[a](x/y:z)', '[a](:x)', '[a](1javascript:x)',
 '[a](a+b:x)', '[a](-javascript:x)', '[a](java script:x)', '[a](java%09script:x)', '[a](java&#x09;script:x)',
 '[a](&#106;avascript:x)', '[a](\\&#106;avascript:x)', '[a](<&#106;avascript:x>)', '[a]( <javascript:x> )',
 '[a](javascript:x "t")', '[a][b]\n\n[b]: javascript:alert(1)', '[b]\n\n[b]: javascript:alert(1)', '![a][b]\n\n[b]: javascript:x',
 '[a](HtTpS:x)', '[a](mailto:x)', '[a](MAILTO:x)', '[a](mailto:javascript:x)', '[a](http:javascript:x)',
]
cases = raw + md + ['[x](%s)' % r for r in raw[:10]] + ['![%s](x)' % r for r in raw[:10]] + ['> - **%s**' % r for r in raw]
json.dump(cases, open('attacks/cases.json', 'w'), indent=0)
print(len(cases))
