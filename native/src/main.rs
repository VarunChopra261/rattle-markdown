// Copyright 2026 Varun Chopra
// SPDX-License-Identifier: Apache-2.0
//! Reads Markdown from standard input and writes HTML to standard output, like the proved program.
//! This build runs md.rs and html.rs, which tools/to_rust.py generates from the proved source. It is built
//! with standard Rust for Windows and Mac, so Rattle's proofs don't cover it; it is tested against the
//! proved program's output instead (tests/compare.py).

mod html;
mod md;

use html::Html;
use std::io::{self, Read, Write};
use std::process::ExitCode;

/// Converts Markdown to HTML, as `convert` in markdown/src/main.rt does.
pub fn convert(input: &[u8]) -> Vec<u8> {
    let text = md::normalize(input);
    let mut out = Html::new();
    md::blocks(&mut out, &text, 0, false, true);
    out.finish()
}

fn main() -> ExitCode {
    let mut input = Vec::new();
    if io::stdin().lock().read_to_end(&mut input).is_err() {
        return ExitCode::from(1);
    }
    let output = convert(&input);
    let mut stdout = io::stdout().lock();
    if stdout.write_all(&output).and_then(|_| stdout.flush()).is_err() {
        return ExitCode::from(1);
    }
    ExitCode::SUCCESS
}
