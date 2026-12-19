# Using it on Windows and Mac

There are two ways, and the [latest release](https://github.com/VarunChopra261/rattle-markdown/releases/latest)
has the files for both.

| | Proved | What you download |
|---|---|---|
| **Native program** | No: tested only | `markdown-windows-x86_64.exe` or `markdown-macos-universal` |
| **Proved Linux program** in WSL or Docker | Yes | `markdown-linux-x86_64` |

Rattle proves and builds programs for Linux on x86-64 only. The native programs run the same code, turned
into standard Rust by [`tools/to_rust.py`](../tools/to_rust.py), but Rattle's proofs don't cover a program that
another compiler built. Instead, every release checks that each one gives byte-for-byte the same output as the
proved program on 20,842 inputs (`tests/compare.py`), and runs the CommonMark and attack tests on it.

## Native program

**Windows.** Open Command Prompt (not PowerShell, which changes the bytes that pass through `<` and `>`) in the
folder with the download:

```bat
markdown-windows-x86_64.exe < post.md > post.html
```

**Mac.** It runs on both Apple silicon and Intel Macs. The program isn't signed, so let macOS run it once:

```sh
chmod +x markdown-macos-universal
xattr -d com.apple.quarantine markdown-macos-universal
./markdown-macos-universal < post.md > post.html
```

## Proved Linux program

**Windows, with WSL.** WSL runs real Linux programs on Windows 10 and 11.

1. Open PowerShell as administrator, run `wsl --install`, and restart when it asks.
2. Open **Ubuntu** from the Start menu and finish its setup.
3. In Ubuntu, go to the folder with the download. Your Windows drive is under `/mnt/c`:

   ```sh
   cd /mnt/c/Users/YOUR-NAME/Downloads
   chmod +x markdown-linux-x86_64
   ./markdown-linux-x86_64 < post.md > post.html
   ```

**Mac (or Windows), with Docker.** Install [Docker Desktop](https://www.docker.com/products/docker-desktop/) and
start it. Save the download as `markdown` next to this repository's `Dockerfile`, then:

```sh
docker build --platform linux/amd64 -t rattle-markdown .
docker run --rm -i --platform linux/amd64 rattle-markdown < post.md > post.html
```

On Apple silicon, Docker runs the program through emulation: slower, with the same output.
