// Trusted referee driver for the rust2 p02-int-bits slot. It speaks the token
// protocol of tools/line_bridge.py (tokens arrive as argv) over the slot's
// public surface:
//   pub enum Refusal { PastEnd, NonzeroPadding, TrailingData }
//   pub fn decode(widths: &[u32], raw: &[u8]) -> Result<(Vec<u64>, u64), Refusal>
//   pub fn encode(widths: &[u32], values: &[u64]) -> Result<(Vec<u8>, u64), ()>
#[path = "slot_p02-int-bits.rs"]
mod slot;

use std::io::{self, Write};
use std::process::exit;

fn die() -> ! {
    exit(1);
}

fn say(line: &str) {
    let mut out = io::stdout().lock();
    let _ = out.write_all(line.as_bytes());
    let _ = out.write_all(b"\n");
    let _ = out.flush();
}

fn parse_dec(s: &str) -> Option<u64> {
    let b = s.as_bytes();
    if b.is_empty() || (b[0] == b'0' && b.len() > 1) {
        return None;
    }
    let mut acc: u64 = 0;
    for &c in b {
        if !c.is_ascii_digit() {
            return None;
        }
        acc = acc.checked_mul(10)?.checked_add(u64::from(c - b'0'))?;
    }
    Some(acc)
}

fn is_dec(s: &str) -> bool {
    let b = s.as_bytes();
    !b.is_empty() && b.iter().all(|c| c.is_ascii_digit()) && !(b[0] == b'0' && b.len() > 1)
}

fn nibble(c: u8) -> Option<u8> {
    match c {
        b'0'..=b'9' => Some(c - b'0'),
        b'a'..=b'f' => Some(c - b'a' + 10),
        _ => None,
    }
}

fn unhex(s: &str) -> Vec<u8> {
    if s == "-" {
        return Vec::new();
    }
    let b = s.as_bytes();
    if b.is_empty() || b.len() % 2 != 0 {
        die();
    }
    b.chunks(2)
        .map(|p| match (nibble(p[0]), nibble(p[1])) {
            (Some(h), Some(l)) => (h << 4) | l,
            _ => die(),
        })
        .collect()
}

fn hex(bytes: &[u8]) -> String {
    if bytes.is_empty() {
        return "-".to_string();
    }
    bytes.iter().map(|b| format!("{b:02x}")).collect()
}

fn main() {
    let args: Vec<String> = std::env::args().skip(1).collect();
    if args.len() != 3 {
        die();
    }
    let widths: Vec<u32> = args[1]
        .split(',')
        .map(|w| match parse_dec(w) {
            Some(v) if v <= u64::from(u32::MAX) => v as u32,
            _ => die(),
        })
        .collect();
    match args[0].as_str() {
        "decode" => {
            let raw = unhex(&args[2]);
            match slot::decode(&widths, &raw) {
                Ok((values, _bits)) => {
                    if values.len() != widths.len() {
                        die();
                    }
                    let mut line = String::from("ok");
                    for v in values {
                        line.push(' ');
                        line.push_str(&v.to_string());
                    }
                    say(&line);
                }
                Err(slot::Refusal::PastEnd) => say("refuse past_end"),
                Err(slot::Refusal::NonzeroPadding) => say("refuse nonzero_padding"),
                Err(slot::Refusal::TrailingData) => say("refuse trailing_data"),
            }
        }
        "encode" => {
            let texts: Vec<&str> = args[2].split(',').collect();
            if texts.len() != widths.len() || !texts.iter().all(|t| is_dec(t)) {
                die();
            }
            let mut values = Vec::with_capacity(texts.len());
            for t in texts {
                match parse_dec(t) {
                    Some(v) => values.push(v),
                    None => {
                        // A decimal above 2^64-1 cannot be represented: the driver's own refusal.
                        say("refuse invalid_value");
                        return;
                    }
                }
            }
            match slot::encode(&widths, &values) {
                Ok((bytes, bits)) => say(&format!("ok {bits} {}", hex(&bytes))),
                Err(()) => say("refuse invalid_value"),
            }
        }
        _ => die(),
    }
}
