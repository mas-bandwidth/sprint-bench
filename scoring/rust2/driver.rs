#[path = "slot_p03-ranged-int.rs"]
mod slot;

use std::io::{self, Read, Write};
use std::process::exit;

fn die() -> ! {
    exit(1);
}

struct Cur<'a> {
    s: &'a [u8],
    i: usize,
}

fn skip(c: &mut Cur) {
    while c.i < c.s.len() && matches!(c.s[c.i], b' ' | b'\t' | b'\r') {
        c.i += 1;
    }
}

fn peek(c: &mut Cur) -> Option<u8> {
    skip(c);
    c.s.get(c.i).copied()
}

fn expect(c: &mut Cur, ch: u8) {
    if peek(c) != Some(ch) {
        die();
    }
    c.i += 1;
}

fn take(c: &mut Cur, ch: u8) -> bool {
    if peek(c) == Some(ch) {
        c.i += 1;
        true
    } else {
        false
    }
}

fn hex_nibble(ch: u8) -> Option<u8> {
    match ch {
        b'0'..=b'9' => Some(ch - b'0'),
        b'a'..=b'f' => Some(ch - b'a' + 10),
        b'A'..=b'F' => Some(ch - b'A' + 10),
        _ => None,
    }
}

fn parse_string(c: &mut Cur) -> String {
    expect(c, b'"');
    let mut out = Vec::new();
    while c.i < c.s.len() {
        let ch = c.s[c.i];
        c.i += 1;
        if ch == b'"' {
            return String::from_utf8(out).unwrap_or_else(|_| die());
        }
        if ch == b'\\' {
            if c.i >= c.s.len() {
                die();
            }
            let e = c.s[c.i];
            c.i += 1;
            let decoded = match e {
                b'"' | b'\\' | b'/' => e,
                b'b' => 8,
                b'f' => 12,
                b'n' => b'\n',
                b'r' => b'\r',
                b't' => b'\t',
                b'u' => {
                    let mut code = 0u32;
                    for _ in 0..4 {
                        if c.i >= c.s.len() {
                            die();
                        }
                        let h = hex_nibble(c.s[c.i]).unwrap_or_else(|| die());
                        c.i += 1;
                        code = (code << 4) | u32::from(h);
                    }
                    if code >= 0x80 {
                        die();
                    }
                    code as u8
                }
                _ => die(),
            };
            out.push(decoded);
        } else if ch < 0x20 {
            die();
        } else {
            out.push(ch);
        }
    }
    die();
}

fn parse_v(c: &mut Cur) {
    skip(c);
    if c.i >= c.s.len() || c.s[c.i] != b'1' {
        die();
    }
    c.i += 1;
    if c.i < c.s.len() {
        let n = c.s[c.i];
        if n.is_ascii_digit() || matches!(n, b'.' | b'e' | b'E' | b'+' | b'-') {
            die();
        }
    }
}

fn parse_i64(s: &str) -> Option<i64> {
    let b = s.as_bytes();
    if b.is_empty() {
        return None;
    }
    let (neg, digits) = if b[0] == b'-' {
        (true, &b[1..])
    } else {
        (false, b)
    };
    if digits.is_empty() || !digits[0].is_ascii_digit() {
        return None;
    }
    if digits[0] == b'0' && digits.len() > 1 {
        return None;
    }
    let mut acc: u64 = 0;
    for &ch in digits {
        if !ch.is_ascii_digit() {
            return None;
        }
        let d = u64::from(ch - b'0');
        acc = acc.checked_mul(10)?.checked_add(d)?;
    }
    if !neg {
        if acc > i64::MAX as u64 {
            return None;
        }
        Some(acc as i64)
    } else if acc > (i64::MAX as u64) + 1 {
        None
    } else if acc == (i64::MAX as u64) + 1 {
        Some(i64::MIN)
    } else {
        Some(-(acc as i64))
    }
}

struct Req {
    op: String,
    minv: String,
    maxv: String,
    bytes: Option<String>,
    integer: Option<String>,
}

fn parse_params(c: &mut Cur, req: &mut Req) {
    expect(c, b'{');
    if take(c, b'}') {
        die();
    }
    let mut saw_min = false;
    let mut saw_max = false;
    loop {
        let key = parse_string(c);
        expect(c, b':');
        if key == "min" {
            if saw_min {
                die();
            }
            saw_min = true;
            req.minv = parse_string(c);
        } else if key == "max" {
            if saw_max {
                die();
            }
            saw_max = true;
            req.maxv = parse_string(c);
        } else {
            die();
        }
        if take(c, b'}') {
            break;
        }
        expect(c, b',');
    }
    if !saw_min || !saw_max {
        die();
    }
}

fn parse_input(c: &mut Cur, req: &mut Req) {
    expect(c, b'{');
    if take(c, b'}') {
        die();
    }
    loop {
        let key = parse_string(c);
        expect(c, b':');
        if key == "bytes" {
            if req.bytes.is_some() {
                die();
            }
            req.bytes = Some(parse_string(c));
        } else if key == "integer" {
            if req.integer.is_some() {
                die();
            }
            req.integer = Some(parse_string(c));
        } else {
            die();
        }
        if take(c, b'}') {
            break;
        }
        expect(c, b',');
    }
}

fn parse_req(c: &mut Cur) -> Req {
    let mut req = Req {
        op: String::new(),
        minv: String::new(),
        maxv: String::new(),
        bytes: None,
        integer: None,
    };
    let mut saw_v = false;
    let mut saw_slot = false;
    let mut saw_op = false;
    let mut saw_params = false;
    let mut saw_input = false;
    expect(c, b'{');
    if take(c, b'}') {
        die();
    }
    loop {
        let key = parse_string(c);
        expect(c, b':');
        match key.as_str() {
            "v" => {
                if saw_v {
                    die();
                }
                saw_v = true;
                parse_v(c);
            }
            "slot" => {
                if saw_slot {
                    die();
                }
                saw_slot = true;
                if parse_string(c) != "p03-ranged-int" {
                    die();
                }
            }
            "op" => {
                if saw_op {
                    die();
                }
                saw_op = true;
                req.op = parse_string(c);
            }
            "params" => {
                if saw_params {
                    die();
                }
                saw_params = true;
                parse_params(c, &mut req);
            }
            "input" => {
                if saw_input {
                    die();
                }
                saw_input = true;
                parse_input(c, &mut req);
            }
            _ => die(),
        }
        if take(c, b'}') {
            break;
        }
        expect(c, b',');
    }
    if !saw_v || !saw_slot || !saw_op || !saw_params || !saw_input {
        die();
    }
    req
}

fn say(line: &str) {
    let mut out = io::stdout().lock();
    let _ = out.write_all(line.as_bytes());
    let _ = out.write_all(b"\n");
    let _ = out.flush();
}

fn say_wire() {
    say(r#"{"ok":false,"reason":"wire"}"#);
}

fn say_range() {
    say(r#"{"ok":false,"reason":"range"}"#);
}

fn hex_of(bytes: &[u8]) -> String {
    const HEX: &[u8; 16] = b"0123456789abcdef";
    let mut s = String::with_capacity(bytes.len() * 2);
    for &b in bytes {
        s.push(HEX[(b >> 4) as usize] as char);
        s.push(HEX[(b & 0xf) as usize] as char);
    }
    s
}

fn decode_hex(hx: &str) -> Option<Vec<u8>> {
    let b = hx.as_bytes();
    if b.len() % 2 != 0 {
        return None;
    }
    let mut out = Vec::with_capacity(b.len() / 2);
    let mut i = 0;
    while i < b.len() {
        let hi = hex_nibble(b[i])?;
        let lo = hex_nibble(b[i + 1])?;
        out.push((hi << 4) | lo);
        i += 2;
    }
    Some(out)
}

fn main() {
    let mut raw = Vec::new();
    if io::stdin().read_to_end(&mut raw).is_err() {
        die();
    }
    if raw.is_empty() || raw.len() > 1024 * 1024 || *raw.last().unwrap() != b'\n' {
        die();
    }
    if raw[..raw.len() - 1].contains(&b'\n') {
        die();
    }
    let mut c = Cur {
        s: &raw[..raw.len() - 1],
        i: 0,
    };
    let req = parse_req(&mut c);
    if peek(&mut c).is_some() {
        die();
    }
    let lo = parse_i64(&req.minv).unwrap_or_else(|| die());
    let hi = parse_i64(&req.maxv).unwrap_or_else(|| die());
    if req.op == "decode" {
        let Some(hx) = req.bytes.as_deref() else {
            die();
        };
        if req.integer.is_some() {
            die();
        }
        let Some(bytes) = decode_hex(hx) else {
            say_wire();
            return;
        };
        match slot::decode(lo, hi, &bytes) {
            Ok((value, bits)) => {
                println!(r#"{{"ok":true,"value":{{"integer":"{value}","bits":{bits}}}}}"#);
            }
            Err(()) => say_wire(),
        }
        return;
    }
    if req.op == "encode" {
        let Some(text) = req.integer.as_deref() else {
            die();
        };
        if req.bytes.is_some() {
            die();
        }
        let Some(value) = parse_i64(text) else {
            say_range();
            return;
        };
        match slot::encode(lo, hi, value) {
            Ok((bytes, bits)) => {
                let hx = hex_of(&bytes);
                println!(r#"{{"ok":true,"value":{{"bytes":"{hx}","bits":{bits}}}}}"#);
            }
            Err(()) => say_range(),
        }
        return;
    }
    die();
}
