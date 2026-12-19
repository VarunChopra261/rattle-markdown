## Install

Build the verified binary, then pipe Markdown through it:

```sh
scripts/prove-program.sh markdown markdown out
./out/markdown < post.md > post.html
```

- Every function is `#[total]`
- `#![never_panics]` holds for the whole program
