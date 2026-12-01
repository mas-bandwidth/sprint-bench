// Trusted referee driver for the rust2 p01-const-enum-flags slot. It speaks
// the token protocol of tools/line_bridge.py (tokens arrive as argv and as a
// matching line on stdin) over the slot's public surface:
//   pub enum Reason { Wire, InvalidValue }
//   pub fn encode(state: u64, mask: u64) -> Result<(Vec<u8>, u64), Reason>
//   pub fn decode(raw: &[u8]) -> Result<(u64, u64, u64), Reason>
#[path = "slot_p01-const-enum-flags.rs"]
mod slot;

use std::io::{self, Read, Write};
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
    let mut line = String::new();
    if io::stdin().read_to_string(&mut line).is_err() {
        die();
    }
    if line.trim_end_matches('\n') != args.join(" ") {
        die();
    }
    match args.first().map(String::as_str) {
        Some("encode") if args.len() == 4 && args[1] == "Sample" => {
            let state = match parse_dec(&args[2]) {
                Some(v) => v,
                None => {
                    say("refuse invalid_value");
                    return;
                }
            };
            let mask = match parse_dec(&args[3]) {
                Some(v) => v,
                None => {
                    say("refuse invalid_value");
                    return;
                }
            };
            match slot::encode(state, mask) {
                Ok((bytes, bits)) => say(&format!("ok {bits} {}", hex(&bytes))),
                Err(slot::Reason::InvalidValue) => say("refuse invalid_value"),
                Err(slot::Reason::Wire) => die(),
            }
        }
        Some("decode") if args.len() == 3 && args[1] == "Sample" => {
            let raw = unhex(&args[2]);
            match slot::decode(&raw) {
                Ok((state, mask, bits)) => say(&format!("ok {bits} {state} {mask}")),
                Err(slot::Reason::Wire) => say("refuse wire"),
                Err(slot::Reason::InvalidValue) => die(),
            }
        }
        _ => die(),
    }
}
