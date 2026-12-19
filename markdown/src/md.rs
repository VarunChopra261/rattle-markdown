// Copyright 2026 The rattle-markdown authors
// SPDX-License-Identifier: Apache-2.0

// Markdown parsing and rendering. Its only output channel is `Html`, so nothing here can make the
// output unsafe; a bug here can only make the output wrong.

use crate::html::{Html, Tag};

pub const MAX_DEPTH: usize = 16;

/// a + b, or the largest usize if that overflows (which no input this size can reach).
fn plus(a: usize, b: usize) -> usize { if a < usize::MAX - b { a + b } else { usize::MAX } }

/// a - b, or 0 if b is larger.
fn minus(a: usize, b: usize) -> usize { if a > b { a - b } else { 0 } }

fn at(s: &[u8], i: usize) -> u8 { if i < s.len() { s[i] } else { 0 } }

/// s[a..b], clamped to the slice.
fn sub(s: &[u8], a: usize, b: usize) -> &[u8] {
    let end = if b < s.len() { b } else { s.len() };
    let start = if a < end { a } else { end };
    &s[start..end]
}

fn line_end(s: &[u8], i: usize) -> usize {
    let mut j = i;
    while j < s.len() && at(s, j) != b'\n' { j += 1; }
    j
}

fn next_line(s: &[u8], e: usize) -> usize { if e < s.len() { e + 1 } else { e } }

/// Where the line after the one at i starts: past i, if i is in s.
fn after(s: &[u8], i: usize) -> usize { next_line(s, line_end(s, i)) }

/// k if it is past i, and otherwise `fallback`, so that a loop always moves on.
fn forward(i: usize, k: usize, fallback: usize) -> usize { if k > i { k } else { fallback } }

fn is_space(b: u8) -> bool { b == b' ' || b == b'\t' }

fn skip_spaces(s: &[u8], i: usize, e: usize) -> usize {
    let mut j = i;
    while j < e && is_space(at(s, j)) { j += 1; }
    j
}

fn copy(dst: &mut Vec<u8>, s: &[u8], a: usize, b: usize) {
    let mut i = a;
    while i < b && i < s.len() { dst.push(at(s, i)); i += 1; }
}

fn is_punct(b: u8) -> bool {
    (b >= 33 && b <= 47) || (b >= 58 && b <= 64) || (b >= 91 && b <= 96) || (b >= 123 && b <= 126)
}

pub fn normalize(input: &[u8]) -> Vec<u8> {
    let mut out = Vec::new();
    let mut col: usize = 0;
    let mut prefix = true;
    let mut i = 0;
    while i < input.len() {
        let b = at(input, i);
        if b == b'\r' {
            out.push(b'\n');
            if at(input, i + 1) == b'\n' { i += 1; }
            col = 0; prefix = true;
        } else if b == b'\n' {
            out.push(b'\n'); col = 0; prefix = true;
        } else if b == 0 {
            out.push(0xEF); out.push(0xBF); out.push(0xBD); col += 1; prefix = false;
        } else if b == b'\t' && prefix {
            let n = 4 - col % 4;
            let mut k = 0;
            while k < n { out.push(b' '); k += 1; }
            col += n;
        } else {
            out.push(b);
            col += 1;
            if b != b' ' && b != b'>' { prefix = false; }
        }
        i += 1;
    }
    if out.len() > 0 && at(&out, out.len() - 1) != b'\n' { out.push(b'\n'); }
    out
}

// ---------------------------------------------------------------- block structure

fn is_hr(s: &[u8], j: usize, e: usize) -> bool {
    let c = at(s, j);
    if c != b'*' && c != b'-' && c != b'_' { return false; }
    let mut count = 0;
    let mut k = j;
    while k < e {
        if at(s, k) == c { count += 1; } else if !is_space(at(s, k)) { return false; }
        k += 1;
    }
    count >= 3
}

fn setext_level(s: &[u8], j: usize, e: usize) -> usize {
    let c = at(s, j);
    if c != b'=' && c != b'-' { return 0; }
    let mut k = j;
    while k < e && at(s, k) == c { k += 1; }
    if skip_spaces(s, k, e) != e { return 0; }
    if c == b'=' { 1 } else { 2 }
}

/// An ATX heading: (level, content start, content end).
fn atx(s: &[u8], j: usize, e: usize) -> Option<(usize, usize, usize)> {
    let mut k = j;
    while k < e && at(s, k) == b'#' { k += 1; }
    let level = minus(k, j);
    if level == 0 || level > 6 { return None; }
    if k < e && !is_space(at(s, k)) { return None; }
    let a = skip_spaces(s, k, e);
    let mut b = e;
    while b > a && is_space(at(s, b - 1)) { b -= 1; }
    // A closing run of #s, preceded by a space or filling the line.
    let mut c = b;
    while c > a && at(s, c - 1) == b'#' { c -= 1; }
    if c < b && (c == a || is_space(at(s, c - 1))) {
        b = c;
        while b > a && is_space(at(s, b - 1)) { b -= 1; }
    }
    Some((level, a, b))
}

/// An opening code fence: (char, length, info start, info end).
fn fence(s: &[u8], j: usize, e: usize) -> Option<(u8, usize, usize, usize)> {
    let c = at(s, j);
    if c != b'`' && c != b'~' { return None; }
    let mut k = j;
    while k < e && at(s, k) == c { k += 1; }
    let n = minus(k, j);
    if n < 3 { return None; }
    let a = skip_spaces(s, k, e);
    let mut b = e;
    while b > a && is_space(at(s, b - 1)) { b -= 1; }
    if c == b'`' {
        let mut m = a;
        while m < b { if at(s, m) == b'`' { return None; } m += 1; }
    }
    Some((c, n, a, b))
}

fn is_fence_close(s: &[u8], i: usize, e: usize, c: u8, n: usize) -> bool {
    let j = skip_spaces(s, i, e);
    if minus(j, i) > 3 { return false; }
    let mut k = j;
    while k < e && at(s, k) == c { k += 1; }
    minus(k, j) >= n && skip_spaces(s, k, e) == e
}

struct Marker {
    ordered: bool,
    ch: u8,        // bullet char, or '.' / ')' for an ordered list
    num_a: usize,  // the digits of an ordered marker
    num_b: usize,
    content: usize, // where the item's first line starts
    width: usize,   // columns from the line start to the item's content
    empty: bool,
}

fn list_marker(s: &[u8], i: usize, j: usize, e: usize) -> Option<Marker> {
    let c = at(s, j);
    let mut k;
    let mut ordered = false;
    let mut num_a = 0;
    let mut num_b = 0;
    let mut ch = c;
    if c == b'-' || c == b'+' || c == b'*' {
        k = plus(j, 1);
    } else if c >= b'0' && c <= b'9' {
        k = j;
        while k < e && minus(k, j) < 10 && at(s, k) >= b'0' && at(s, k) <= b'9' { k += 1; }
        if minus(k, j) > 9 || k >= e || (at(s, k) != b'.' && at(s, k) != b')') { return None; }
        num_a = j; num_b = k; ch = at(s, k); ordered = true;
        k += 1;
    } else {
        return None;
    }
    if k < e && !is_space(at(s, k)) { return None; }
    let after = skip_spaces(s, k, e);
    let marker_cols = minus(k, i);
    if after == e {
        return Some(Marker { ordered, ch, num_a, num_b, content: e, width: plus(marker_cols, 1), empty: true });
    }
    let spaces = minus(after, k);
    if spaces >= 5 {
        return Some(Marker { ordered, ch, num_a, num_b, content: plus(k, 1), width: plus(marker_cols, 1), empty: false });
    }
    Some(Marker { ordered, ch, num_a, num_b, content: after, width: plus(marker_cols, spaces), empty: false })
}

/// Whether a line, by itself, would start a block other than a paragraph (so it can't be lazy).
fn starts_block(s: &[u8], i: usize, e: usize) -> bool {
    let j = skip_spaces(s, i, e);
    if j == e || minus(j, i) >= 4 { return false; }
    let c = at(s, j);
    if c == b'>' { return true; }
    if is_hr(s, j, e) { return true; }
    if c == b'#' && atx(s, j, e).is_some() { return true; }
    if fence(s, j, e).is_some() { return true; }
    if let Some(m) = list_marker(s, i, j, e) { return !m.empty; }
    false
}

/// Whether a line, inside whatever block quotes and list items it opens, is paragraph text, so that the
/// next line may continue it lazily.
fn para_tail(s: &[u8], i: usize, e: usize) -> bool {
    let mut k = i;
    let mut rounds = 0;
    while rounds < 64 {
        rounds += 1;
        let j = skip_spaces(s, k, e);
        if j == e || minus(j, k) >= 4 { return j < e && rounds > 1; }
        if at(s, j) == b'>' {
            k = plus(j, 1);
            if k < e && at(s, k) == b' ' { k += 1; }
            continue;
        }
        if let Some(m) = list_marker(s, k, j, e) {
            if m.empty { return false; }
            k = m.content;
            continue;
        }
        return !starts_block(s, k, e);
    }
    false
}

/// Appends a line that lazily continues a paragraph, so that it can only be read as more of it.
fn add_lazy(dst: &mut Vec<u8>, s: &[u8], k: usize, j: usize, e: usize) {
    if minus(j, k) >= 4 { copy(dst, s, k, e); }
    else {
        if at(s, j) == b'=' { dst.push(b'\\'); } // not a setext underline
        copy(dst, s, j, e);
    }
    dst.push(b'\n');
}

fn cr(html: &mut Html) { if !html.ends_with_newline() { html.tag(Tag::Newline); } }

fn heading_tags(level: usize) -> (Tag, Tag) {
    if level == 1 { (Tag::H1, Tag::H1End) }
    else if level == 2 { (Tag::H2, Tag::H2End) }
    else if level == 3 { (Tag::H3, Tag::H3End) }
    else if level == 4 { (Tag::H4, Tag::H4End) }
    else if level == 5 { (Tag::H5, Tag::H5End) }
    else { (Tag::H6, Tag::H6End) }
}

fn flush_para(html: &mut Html, para: &mut Vec<u8>, tight: bool, render: bool) {
    if para.len() == 0 { return; }
    if !render { para.clear(); return; }
    let mut b = para.len();
    while b > 0 && is_space(at(&para, b - 1)) { b -= 1; }
    if tight {
        inlines(html, sub(para, 0, b));
    } else {
        cr(html);
        html.tag(Tag::P);
        inlines(html, sub(para, 0, b));
        html.tag(Tag::PEnd);
        html.tag(Tag::Newline);
    }
    para.clear();
}

pub fn blocks(html: &mut Html, s: &[u8], depth: usize, tight: bool, render: bool) -> bool {
    let mut para: Vec<u8> = Vec::new();
    let mut i = 0;
    let mut started = false; // a block has started
    let mut gap = false;     // a blank line came after it
    let mut loose = false;   // a blank line came between two blocks
    while i < s.len() {
        let e = line_end(s, i);
        let next = after(s, i);
        let j = skip_spaces(s, i, e);
        if j == e {
            flush_para(html, &mut para, tight, render);
            if started { gap = true; }
            i = next;
            continue;
        }
        if para.len() == 0 {
            if gap { loose = true; }
            started = true;
            gap = false;
        }
        let ind = minus(j, i);
        if ind >= 4 {
            if para.len() > 0 {
                para.push(b'\n');
                copy(&mut para, s, j, e);
                i = next;
                continue;
            }
            // An indented code block.
            let mut code: Vec<u8> = Vec::new();
            let mut blanks: Vec<u8> = Vec::new();
            let mut k = i;
            while k < s.len() {
                let e2 = line_end(s, k);
                let j2 = skip_spaces(s, k, e2);
                if j2 == e2 {
                    if minus(e2, k) > 4 { copy(&mut blanks, s, plus(k, 4), e2); }
                    blanks.push(b'\n');
                } else if minus(j2, k) >= 4 {
                    code.extend_from_slice(&blanks);
                    blanks.clear();
                    copy(&mut code, s, plus(k, 4), e2);
                    code.push(b'\n');
                } else {
                    break;
                }
                k = after(s, k);
            }
            if render {
                cr(html);
                html.tag(Tag::PreCode);
                html.text(&code);
                html.tag(Tag::PreCodeEnd);
                html.tag(Tag::Newline);
            }
            i = forward(i, k, next);
            continue;
        }
        let c = at(s, j);
        if para.len() > 0 {
            let level = setext_level(s, j, e);
            if level > 0 {
                let mut b = para.len();
                while b > 0 && is_space(at(&para, b - 1)) { b -= 1; }
                if render {
                    let (open, close) = heading_tags(level);
                    cr(html);
                    html.tag(open);
                    inlines(html, sub(&para, 0, b));
                    html.tag(close);
                    html.tag(Tag::Newline);
                }
                para.clear();
                i = next;
                continue;
            }
        }
        if is_hr(s, j, e) {
            flush_para(html, &mut para, tight, render);
            if render {
                cr(html);
                html.tag(Tag::Hr);
                html.tag(Tag::Newline);
            }
            i = next;
            continue;
        }
        if c == b'#' {
            if let Some((level, a, b)) = atx(s, j, e) {
                flush_para(html, &mut para, tight, render);
                if render {
                    let (open, close) = heading_tags(level);
                    cr(html);
                    html.tag(open);
                    inlines(html, sub(s, a, b));
                    html.tag(close);
                    html.tag(Tag::Newline);
                }
                i = next;
                continue;
            }
        }
        if let Some((fc, n, ia, ib)) = fence(s, j, e) {
            flush_para(html, &mut para, tight, render);
            let mut code: Vec<u8> = Vec::new();
            let mut k = next;
            while k < s.len() {
                let e2 = line_end(s, k);
                if is_fence_close(s, k, e2, fc, n) { k = after(s, k); break; }
                // Strip up to the fence's own indentation.
                let mut a = k;
                while a < e2 && minus(a, k) < ind && at(s, a) == b' ' { a += 1; }
                copy(&mut code, s, a, e2);
                code.push(b'\n');
                k = after(s, k);
            }
            // The language is the first word of the info string, with backslash escapes resolved.
            let mut lang: Vec<u8> = Vec::new();
            let mut m = ia;
            while m < ib && !is_space(at(s, m)) {
                if at(s, m) == b'\\' && m + 1 < ib && is_punct(at(s, m + 1)) { m += 1; }
                lang.push(at(s, m));
                m += 1;
            }
            if render {
                cr(html);
                if lang.len() > 0 { html.code_block_open(&lang); } else { html.tag(Tag::PreCode); }
                html.text(&code);
                html.tag(Tag::PreCodeEnd);
                html.tag(Tag::Newline);
            }
            i = forward(i, k, next);
            continue;
        }
        if c == b'>' && depth < MAX_DEPTH {
            flush_para(html, &mut para, tight, render);
            let mut inner: Vec<u8> = Vec::new();
            let mut k = i;
            let mut last_para = false; // whether the last inner line can be continued lazily
            while k < s.len() {
                let e2 = line_end(s, k);
                let j2 = skip_spaces(s, k, e2);
                if j2 < e2 && minus(j2, k) < 4 && at(s, j2) == b'>' {
                    let mut a = j2 + 1;
                    if a < e2 && at(s, a) == b' ' { a += 1; }
                    let start = inner.len();
                    copy(&mut inner, s, a, e2);
                    inner.push(b'\n');
                    let iend = inner.len() - 1;
                    let ij = skip_spaces(&inner, start, iend);
                    last_para = para_tail(&inner, start, iend) || (last_para && ij < iend && minus(ij, start) >= 4);
                } else if j2 < e2 && last_para && !starts_block(s, k, e2) {
                    add_lazy(&mut inner, s, k, j2, e2);
                } else {
                    break;
                }
                k = after(s, k);
            }
            if render {
                cr(html);
                html.tag(Tag::Blockquote);
                html.tag(Tag::Newline);
                blocks(html, &inner, depth + 1, false, true);
                cr(html);
                html.tag(Tag::BlockquoteEnd);
                html.tag(Tag::Newline);
            }
            i = forward(i, k, next);
            continue;
        }
        if depth < MAX_DEPTH {
            if let Some(m) = list_marker(s, i, j, e) {
                let interrupts = para.len() == 0
                    || (!m.empty && (!m.ordered || (minus(m.num_b, m.num_a) == 1 && at(s, m.num_a) == b'1')));
                if interrupts {
                    flush_para(html, &mut para, tight, render);
                    i = forward(i, list(html, s, i, m, depth, render), next);
                    continue;
                }
            }
        }
        // A paragraph line.
        if para.len() > 0 { para.push(b'\n'); }
        copy(&mut para, s, j, e);
        i = next;
    }
    flush_para(html, &mut para, tight, render);
    loose
}

/// Parses a whole list that starts at line `start`, renders it, and returns where it ends.
fn list(html: &mut Html, s: &[u8], start: usize, first: Marker, depth: usize, render: bool) -> usize {
    let ordered = first.ordered;
    let ch = first.ch;
    let num_a = first.num_a;
    let num_b = first.num_b;
    let mut items: Vec<Vec<u8>> = Vec::new();
    let mut loose = false;
    let mut i = start;
    let mut m = first;
    let mut end = s.len();
    while i < s.len() {
        let e = line_end(s, i);
        let mut item: Vec<u8> = Vec::new();
        copy(&mut item, s, m.content, e);
        item.push(b'\n');
        let w = m.width;
        let mut last_para = !m.empty && para_tail(&item, 0, item.len() - 1);
        let mut k = after(s, i);
        let mut blank_run = 0;
        let mut blank_start = k;
        let mut content_lines = if m.empty { 0 } else { 1 };
        while k < s.len() {
            let e2 = line_end(s, k);
            let j2 = skip_spaces(s, k, e2);
            if j2 == e2 {
                if content_lines == 0 {
                    // An empty item can begin with one blank line only, so this ends it.
                    blank_start = k;
                    while k < s.len() {
                        let e4 = line_end(s, k);
                        if skip_spaces(s, k, e4) != e4 { break; }
                        blank_run += 1;
                        k = after(s, k);
                    }
                    break;
                }
                if blank_run == 0 { blank_start = k; }
                blank_run += 1;
                k = after(s, k);
                continue;
            }
            let ind = minus(j2, k);
            if ind >= w {
                if blank_run > 0 {
                    let mut b = 0;
                    while b < blank_run { item.push(b'\n'); b += 1; }
                    blank_run = 0;
                }
                let start2 = item.len();
                copy(&mut item, s, plus(k, w), e2);
                item.push(b'\n');
                let rel = item.len() - 1;
                let ij = skip_spaces(&item, start2, rel);
                last_para = para_tail(&item, start2, rel) || (last_para && minus(ij, start2) >= 4);
                content_lines += 1;
            } else if blank_run == 0 && last_para && !starts_block(s, k, e2)
                && !(ind < 4 && list_marker(s, k, j2, e2).is_some()) {
                add_lazy(&mut item, s, k, j2, e2);
            } else {
                break;
            }
            k = after(s, k);
        }
        items.push(item);
        end = if blank_run > 0 { blank_start } else { k };
        // Another item of the same list?
        if k >= s.len() { break; }
        let e3 = line_end(s, k);
        let j3 = skip_spaces(s, k, e3);
        if minus(j3, k) >= 4 || is_hr(s, j3, e3) { break; }
        match list_marker(s, k, j3, e3) {
            Some(next) if next.ordered == ordered && next.ch == ch => {
                if blank_run > 0 { loose = true; }
                m = next;
                i = forward(i, k, s.len());
            }
            _ => break,
        }
    }
    if !render { return end; }
    let mut n = 0;
    while n < items.len() && !loose {
        if blocks(html, &items[n], depth + 1, false, false) { loose = true; }
        n += 1;
    }
    cr(html);
    if ordered {
        let mut a = num_a;
        while a + 1 < num_b && at(s, a) == b'0' { a += 1; }
        if minus(num_b, a) == 1 && at(s, a) == b'1' { html.tag(Tag::Ol); } else { html.list_start(sub(s, a, num_b)); }
    } else {
        html.tag(Tag::Ul);
    }
    html.tag(Tag::Newline);
    n = 0;
    while n < items.len() {
        cr(html);
        html.tag(Tag::Li);
        blocks(html, &items[n], depth + 1, !loose, true);
        html.tag(Tag::LiEnd);
        html.tag(Tag::Newline);
        n += 1;
    }
    html.tag(if ordered { Tag::OlEnd } else { Tag::UlEnd });
    html.tag(Tag::Newline);
    end
}

// ---------------------------------------------------------------- inlines

const TEXT: u8 = 0;
const SOFT: u8 = 1;
const HARD: u8 = 2;
const CODE: u8 = 3;
const DELIM: u8 = 4;
const BRACKET: u8 = 5; // an unmatched "[" or "![", shown as text
const LINK: u8 = 6;
const IMAGE: u8 = 7;
const LINK_END: u8 = 8;
const IMAGE_END: u8 = 9;
const AUTOLINK: u8 = 10;

const EM: u8 = 1;
const STRONG: u8 = 2;

struct Node {
    kind: u8,
    a: usize, // text in the arena (for a link or image: its URL)
    b: usize,
    ta: usize, // a link's or image's title, or an autolink's label
    tb: usize,
    ch: u8,     // a delimiter's character
    count: usize, // its characters that are left
    orig: usize,  // its length at first
    can_open: bool,
    can_close: bool,
    active: bool,
    opens: Vec<u8>,
    closes: Vec<u8>,
}

fn node(kind: u8, a: usize, b: usize) -> Node {
    Node { kind, a, b, ta: 0, tb: 0, ch: 0, count: 0, orig: 0, can_open: false, can_close: false,
           active: false, opens: Vec::new(), closes: Vec::new() }
}

struct Bracket {
    node: usize,
    image: bool,
    active: bool,
}

fn is_ws(b: u8) -> bool { b == b' ' || b == b'\t' || b == b'\n' || b == 0x0b || b == 0x0c || b == b'\r' }

const WS: u8 = 0;
const PUNCT: u8 = 1;
const OTHER: u8 = 2;

/// Unicode whitespace (Zs) and punctuation (P and S), for the characters that the spec's examples use
/// and the common blocks of symbols. Other characters count as letters.
fn class_of(cp: u32) -> u8 {
    if cp < 128 {
        let b = cp as u8;
        return if is_ws(b) { WS } else if is_punct(b) { PUNCT } else { OTHER };
    }
    if cp == 0xA0 || cp == 0x1680 || (cp >= 0x2000 && cp <= 0x200A) || cp == 0x202F || cp == 0x205F || cp == 0x3000 {
        return WS;
    }
    if (cp >= 0xA1 && cp <= 0xBF && cp != 0xAA && cp != 0xB2 && cp != 0xB3 && cp != 0xB5 && cp != 0xB9 && cp != 0xBA
            && !(cp >= 0xBC && cp <= 0xBE))
        || cp == 0xD7 || cp == 0xF7
        || (cp >= 0x2010 && cp <= 0x2027) || (cp >= 0x2030 && cp <= 0x205E)
        || (cp >= 0x20A0 && cp <= 0x20C0) || (cp >= 0x2190 && cp <= 0x2BFF)
        || (cp >= 0x3001 && cp <= 0x3003) || (cp >= 0x3008 && cp <= 0x3011)
        || (cp >= 0xFF01 && cp <= 0xFF0F) || cp == 0x1E2FF || (cp >= 0x1F300 && cp <= 0x1FAFF)
    {
        return PUNCT;
    }
    OTHER
}

/// Decodes the UTF-8 character that starts at i (a newline at the end).
fn class_at(s: &[u8], i: usize) -> u8 {
    if i >= s.len() { return WS; }
    let b = at(s, i) as u32;
    let (n, init) = if b < 0x80 { (0, b) } else if b < 0xE0 { (1, b & 0x1F) } else if b < 0xF0 { (2, b & 0x0F) } else { (3, b & 0x07) };
    let mut cp = init;
    let mut k = 1;
    while k <= n { cp = (cp << 6) | ((at(s, i + k) as u32) & 0x3F); k += 1; }
    class_of(cp)
}

/// The class of the character that ends just before i (a newline at the start).
fn class_before(s: &[u8], i: usize) -> u8 {
    if i == 0 { return WS; }
    let mut k = i - 1;
    while k > 0 && minus(i, k) < 4 && (at(s, k) & 0xC0) == 0x80 { k -= 1; }
    class_at(s, k)
}

/// Appends text to the arena, as a new text node or by growing the last one.
fn add_text(nodes: &mut Vec<Node>, arena: &mut Vec<u8>, s: &[u8], a: usize, b: usize) {
    let start = arena.len();
    copy(arena, s, a, b);
    let end = arena.len();
    let n = nodes.len();
    if n > 0 && nodes[n - 1].kind == TEXT && nodes[n - 1].b == start {
        nodes[n - 1].b = end;
    } else {
        nodes.push(node(TEXT, start, end));
    }
}

fn add_byte(nodes: &mut Vec<Node>, arena: &mut Vec<u8>, c: u8) {
    let one = [c];
    add_text(nodes, arena, &one, 0, 1);
}

fn is_special(b: u8) -> bool {
    b == b'\\' || b == b'`' || b == b'*' || b == b'_' || b == b'[' || b == b']' || b == b'!'
        || b == b'<' || b == b'\n'
}

/// Parses a link's destination and title after "]", starting at "(". Returns (url, title, end) as
/// arena ranges and the position after ")".
fn link_tail(s: &[u8], p: usize, arena: &mut Vec<u8>) -> Option<(usize, usize, usize, usize, usize)> {
    if at(s, p) != b'(' { return None; }
    let mut i = skip_ws_one_line(s, plus(p, 1));
    let ua = arena.len();
    if at(s, i) == b'<' {
        i += 1;
        let mut closed = false;
        while i < s.len() && !closed {
            let c = at(s, i);
            if c == b'\n' || c == b'<' { return None; }
            if c == b'>' {
                closed = true;
            } else if c == b'\\' && i + 1 < s.len() && is_punct(at(s, i + 1)) {
                arena.push(at(s, i + 1));
                i += 1;
            } else {
                arena.push(c);
            }
            i += 1;
        }
        if !closed { return None; }
    } else {
        let mut depth = 0;
        while i < s.len() {
            let c = at(s, i);
            if c <= b' ' || c == 127 { break; }
            if c == b'\\' && i + 1 < s.len() && is_punct(at(s, i + 1)) {
                arena.push(at(s, i + 1));
                i += 1;
            } else {
                if c == b'(' { depth += 1; if depth > 32 { return None; } }
                if c == b')' { if depth == 0 { break; } depth -= 1; }
                arena.push(c);
            }
            i += 1;
        }
        if depth != 0 { return None; }
    }
    let ub = arena.len();
    let before = i;
    i = skip_ws_one_line(s, i);
    let ta = arena.len();
    let c = at(s, i);
    if i > before && (c == b'"' || c == b'\'' || c == b'(') {
        let close = if c == b'(' { b')' } else { c };
        i += 1;
        let mut closed = false;
        while i < s.len() && !closed {
            let d = at(s, i);
            if d == close {
                closed = true;
            } else if c == b'(' && d == b'(' {
                return None;
            } else if d == b'\\' && i + 1 < s.len() && is_punct(at(s, i + 1)) {
                arena.push(at(s, i + 1));
                i += 1;
            } else {
                arena.push(d);
            }
            i += 1;
        }
        if !closed { return None; }
        i = skip_ws_one_line(s, i);
    }
    let tb = arena.len();
    if at(s, i) != b')' { return None; }
    Some((ua, ub, ta, tb, plus(i, 1)))
}

fn skip_ws_one_line(s: &[u8], i: usize) -> usize {
    let mut j = i;
    let mut lines = 0;
    while j < s.len() && (at(s, j) == b' ' || at(s, j) == b'\t' || at(s, j) == b'\n') {
        if at(s, j) == b'\n' { lines += 1; if lines > 1 { break; } }
        j += 1;
    }
    j
}

fn is_email_punct(b: u8) -> bool {
    let set = b".!#$%&'*+/=?^_`{|}~-";
    let mut i = 0;
    while i < set.len() { if at(set, i) == b { return true; } i += 1; }
    false
}

fn is_alnum(b: u8) -> bool { (b >= b'a' && b <= b'z') || (b >= b'A' && b <= b'Z') || (b >= b'0' && b <= b'9') }

/// An autolink at "<": (is email, end of address, position after ">").
fn autolink(s: &[u8], p: usize) -> Option<(bool, usize, usize)> {
    let a = plus(p, 1);
    // A URI: scheme ":" then no spaces, "<" or ">".
    let mut i = a;
    while i < s.len() && minus(i, a) < 33 && (is_alnum(at(s, i)) || at(s, i) == b'+' || at(s, i) == b'.' || at(s, i) == b'-') { i += 1; }
    let n = minus(i, a);
    let first = at(s, a);
    let alpha = (first >= b'a' && first <= b'z') || (first >= b'A' && first <= b'Z');
    if n >= 2 && n <= 32 && alpha && at(s, i) == b':' {
        let mut j = plus(i, 1);
        while j < s.len() && at(s, j) > b' ' && at(s, j) != b'<' && at(s, j) != b'>' && at(s, j) != 127 { j += 1; }
        if j < s.len() && at(s, j) == b'>' { return Some((false, j, j + 1)); }
    }
    // An email address.
    let mut j = a;
    while j < s.len() && (is_alnum(at(s, j)) || is_email_punct(at(s, j))) { j += 1; }
    if j == a || at(s, j) != b'@' { return None; }
    j += 1;
    // Labels of letters, digits and "-", not at either end, split by ".".
    let mut more = true;
    while more && j < s.len() {
        let l = j;
        while j < s.len() && (is_alnum(at(s, j)) || at(s, j) == b'-') && minus(j, l) < 63 { j += 1; }
        if j == l || at(s, l) == b'-' || at(s, minus(j, 1)) == b'-' { return None; }
        if at(s, j) == b'.' { j += 1; } else { more = false; }
    }
    if !more && at(s, j) == b'>' && j < s.len() { Some((true, j, j + 1)) } else { None }
}

pub fn inlines(html: &mut Html, s: &[u8]) {
    let mut nodes: Vec<Node> = Vec::new();
    let mut arena: Vec<u8> = Vec::new();
    let mut brackets: Vec<Bracket> = Vec::new();
    // The starts of the runs of backticks, by their length, so that finding a closing run takes no search.
    let mut runs: Vec<Vec<usize>> = Vec::new();
    let mut q = 0;
    while q < s.len() {
        if at(s, q) == b'`' {
            let start = q;
            while q < s.len() && at(s, q) == b'`' { q += 1; }
            let n = minus(q, start);
            while runs.len() <= n { runs.push(Vec::new()); }
            runs[n].push(start);
        } else {
            q += 1;
        }
    }
    let mut cursors: Vec<usize> = Vec::new();
    while cursors.len() < runs.len() { cursors.push(0); }
    let mut i = 0;
    while i < s.len() {
        let old = i;
        let c = at(s, i);
        if c == b'\\' {
            let d = at(s, i + 1);
            if i + 1 < s.len() && is_punct(d) { add_byte(&mut nodes, &mut arena, d); i += 2; }
            else if i + 1 < s.len() && d == b'\n' { nodes.push(node(HARD, 0, 0)); i = skip_spaces(s, i + 2, s.len()); }
            else { add_byte(&mut nodes, &mut arena, b'\\'); i += 1; }
        } else if c == b'`' {
            let mut j = i;
            while j < s.len() && at(s, j) == b'`' { j += 1; }
            let n = minus(j, i);
            // The first run of exactly n backticks after this one closes it.
            let mut found = s.len();
            if n < runs.len() && n < cursors.len() {
                while cursors[n] < runs[n].len() && runs[n][cursors[n]] < j { cursors[n] += 1; }
                if cursors[n] < runs[n].len() { found = runs[n][cursors[n]]; }
            }
            if found < s.len() {
                let start = arena.len();
                let mut m = j;
                while m < found { arena.push(if at(s, m) == b'\n' { b' ' } else { at(s, m) }); m += 1; }
                let end = arena.len();
                let mut a = start;
                let mut b = end;
                if minus(b, a) >= 2 && at(&arena, a) == b' ' && at(&arena, b - 1) == b' ' {
                    let mut all = true;
                    let mut q = a;
                    while q < b { if at(&arena, q) != b' ' { all = false; } q += 1; }
                    if !all { a += 1; b -= 1; }
                }
                nodes.push(node(CODE, a, b));
                // Past the closing run.
                i = found;
                while i < s.len() && at(s, i) == b'`' { i += 1; }
            } else {
                add_text(&mut nodes, &mut arena, s, i, j);
                i = j;
            }
        } else if c == b'*' || c == b'_' {
            let mut j = i;
            while j < s.len() && at(s, j) == c { j += 1; }
            let before = class_before(s, i);
            let after = class_at(s, j);
            let left = after != WS && (after != PUNCT || before == WS || before == PUNCT);
            let right = before != WS && (before != PUNCT || after == WS || after == PUNCT);
            let (can_open, can_close) = if c == b'*' { (left, right) }
                else { (left && (!right || before == PUNCT), right && (!left || after == PUNCT)) };
            let start = arena.len();
            copy(&mut arena, s, i, j);
            let mut d = node(DELIM, start, arena.len());
            d.ch = c; d.count = minus(j, i); d.orig = minus(j, i);
            d.can_open = can_open; d.can_close = can_close; d.active = true;
            nodes.push(d);
            i = j;
        } else if c == b'[' || (c == b'!' && at(s, i + 1) == b'[') {
            let image = c == b'!';
            let start = arena.len();
            arena.push(c);
            if image { arena.push(b'['); i += 1; }
            brackets.push(Bracket { node: nodes.len(), image, active: true });
            nodes.push(node(BRACKET, start, arena.len()));
            i += 1;
        } else if c == b']' {
            let nb = brackets.len();
            let top = minus(nb, 1);
            let active = nb > 0 && brackets[top].active;
            if nb > 0 && !active { brackets.pop(); }
            let mark = arena.len();
            let tail = if active { link_tail(s, plus(i, 1), &mut arena) } else { None };
            match tail {
                Some((ua, ub, ta, tb, end)) => {
                    let opener = brackets[top].node;
                    let image = brackets[top].image;
                    nodes[opener].kind = if image { IMAGE } else { LINK };
                    nodes[opener].a = ua; nodes[opener].b = ub;
                    nodes[opener].ta = ta; nodes[opener].tb = tb;
                    nodes.push(node(if image { IMAGE_END } else { LINK_END }, 0, 0));
                    emphasis(&mut nodes, plus(opener, 1));
                    brackets.pop();
                    if !image {
                        let mut q = 0;
                        while q < brackets.len() { if !brackets[q].image { brackets[q].active = false; } q += 1; }
                    }
                    i = end;
                }
                None => {
                    arena.truncate(mark);
                    if active { brackets.pop(); }
                    add_byte(&mut nodes, &mut arena, b']');
                    i += 1;
                }
            }
        } else if c == b'<' {
            match autolink(s, i) {
                Some((email, e, end)) => {
                    let ua = arena.len();
                    if email { arena.extend_from_slice(b"mailto:"); }
                    copy(&mut arena, s, plus(i, 1), e);
                    let ub = arena.len();
                    let la = arena.len();
                    copy(&mut arena, s, plus(i, 1), e);
                    let mut nd = node(AUTOLINK, ua, ub);
                    nd.ta = la; nd.tb = arena.len();
                    nodes.push(nd);
                    i = end;
                }
                None => { add_byte(&mut nodes, &mut arena, b'<'); i += 1; }
            }
        } else if c == b'\n' {
            // Trailing spaces before a line ending: two or more make a hard break.
            let mut spaces = 0;
            let n = nodes.len();
            if n > 0 && nodes[n - 1].kind == TEXT {
                while nodes[n - 1].b > nodes[n - 1].a && at(&arena, nodes[n - 1].b - 1) == b' ' {
                    nodes[n - 1].b -= 1;
                    spaces += 1;
                }
            }
            nodes.push(node(if spaces >= 2 { HARD } else { SOFT }, 0, 0));
            i = skip_spaces(s, i + 1, s.len());
        } else {
            let mut j = i + 1;
            while j < s.len() && !is_special(at(s, j)) { j += 1; }
            add_text(&mut nodes, &mut arena, s, i, j);
            i = j;
        }
        i = forward(old, i, old + 1);
    }
    emphasis(&mut nodes, 0);
    render(html, &nodes, &arena);
}

/// The emphasis pass over the delimiters at `bottom` and after (the spec's "process emphasis").
fn emphasis(nodes: &mut Vec<Node>, bottom: usize) {
    // openers_bottom, by character (0 for *, 1 for _), closer length mod 3, and whether it can open.
    let mut floor = [bottom; 12];
    let mut closer = bottom;
    while closer < nodes.len() {
        // Each match uses at least one of the closer's characters, so it takes at most `count` turns.
        let mut tries = nodes[closer].count;
        while tries > 0 && closer < nodes.len() {
            tries -= 1;
            let cn = &nodes[closer];
            if !(cn.kind == DELIM && cn.active && cn.can_close && cn.count > 0) { break; }
            let ch = cn.ch;
            let slot = (if ch == b'*' { 0 } else { 6 }) + (cn.orig % 3) * 2 + (if cn.can_open { 1 } else { 0 });
            let mut opener = closer;
            let mut found = false;
            while opener > floor[slot] && !found {
                opener -= 1;
                let on = &nodes[opener];
                if on.kind == DELIM && on.active && on.ch == ch && on.can_open && on.count > 0 {
                    let odd = (on.can_close || nodes[closer].can_open)
                        && (on.orig % 3 + nodes[closer].orig % 3) % 3 == 0
                        && !(on.orig % 3 == 0 && nodes[closer].orig % 3 == 0);
                    if !odd { found = true; }
                }
            }
            if found && opener < closer {
                let strong = nodes[opener].count >= 2 && nodes[closer].count >= 2;
                let used = if strong { 2 } else { 1 };
                nodes[opener].count = minus(nodes[opener].count, used);
                nodes[closer].count = minus(nodes[closer].count, used);
                nodes[opener].opens.push(if strong { STRONG } else { EM });
                nodes[closer].closes.push(if strong { STRONG } else { EM });
                let mut q = opener + 1;
                while q < closer { if nodes[q].kind == DELIM { nodes[q].active = false; } q += 1; }
                if nodes[opener].count == 0 { nodes[opener].active = false; }
                if nodes[closer].count == 0 { nodes[closer].active = false; tries = 0; }
            } else {
                floor[slot] = closer;
                if !nodes[closer].can_open { nodes[closer].active = false; }
                tries = 0;
            }
        }
        closer += 1;
    }
    let mut q = bottom;
    while q < nodes.len() { if nodes[q].kind == DELIM { nodes[q].active = false; } q += 1; }
}

fn emphasis_tag(t: u8, open: bool) -> Tag {
    if t == STRONG { if open { Tag::Strong } else { Tag::StrongEnd } }
    else if open { Tag::Em } else { Tag::EmEnd }
}

/// The plain text of nodes, for an image's alt text. Returns the node after the matching IMAGE_END.
fn plain(nodes: &Vec<Node>, arena: &Vec<u8>, from: usize, out: &mut Vec<u8>) -> usize {
    let mut depth = 1;
    let mut i = from;
    while i < nodes.len() {
        let n = &nodes[i];
        if n.kind == IMAGE { depth += 1; }
        else if n.kind == IMAGE_END { depth -= 1; if depth == 0 { return plus(i, 1); } }
        else if n.kind == TEXT || n.kind == CODE || n.kind == BRACKET { copy(out, arena, n.a, n.b); }
        else if n.kind == AUTOLINK { copy(out, arena, n.ta, n.tb); }
        else if n.kind == SOFT || n.kind == HARD { out.push(b'\n'); }
        else if n.kind == DELIM { let mut k = 0; while k < n.count { out.push(n.ch); k += 1; } }
        i += 1;
    }
    i
}

fn render(html: &mut Html, nodes: &Vec<Node>, arena: &Vec<u8>) {
    let mut i = 0;
    while i < nodes.len() {
        let n = &nodes[i];
        let k = n.kind;
        if k == TEXT || k == BRACKET { html.text(sub(&arena, n.a, n.b)); }
        else if k == SOFT { html.tag(Tag::Newline); }
        else if k == HARD { html.tag(Tag::Br); html.tag(Tag::Newline); }
        else if k == CODE { html.tag(Tag::Code); html.text(sub(&arena, n.a, n.b)); html.tag(Tag::CodeEnd); }
        else if k == DELIM {
            let mut q = 0;
            while q < n.closes.len() { html.tag(emphasis_tag(at(&n.closes, q), false)); q += 1; }
            let mut r = 0;
            while r < n.count { html.text(&[n.ch]); r += 1; }
            let mut q = n.opens.len();
            while q > 0 { q -= 1; html.tag(emphasis_tag(at(&n.opens, q), true)); }
        }
        else if k == LINK { html.link_open(sub(&arena, n.a, n.b), sub(&arena, n.ta, n.tb)); }
        else if k == LINK_END { html.tag(Tag::AEnd); }
        else if k == IMAGE {
            let mut alt: Vec<u8> = Vec::new();
            let next = plain(nodes, arena, plus(i, 1), &mut alt);
            html.image(sub(&arena, n.a, n.b), &alt, sub(&arena, n.ta, n.tb));
            i = forward(i, minus(next, 1), i);
        }
        else if k == AUTOLINK {
            html.link_open(sub(&arena, n.a, n.b), &[]);
            html.text(sub(&arena, n.ta, n.tb));
            html.tag(Tag::AEnd);
        }
        i += 1;
    }
}
