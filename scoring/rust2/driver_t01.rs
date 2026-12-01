// Trusted referee driver for the rust2 t01-table-scalars slot. It speaks
// the token protocol of tools/line_bridge.py (tokens arrive as argv and as
// a matching line on stdin) over the slot's public surface:
//   pub enum Reason { Wire }
//   pub fn encode(alpha: i64, beta: i64, gamma: i64, delta: i64) -> Result<(Vec<u8>, u64), Reason>
//   pub fn decode(raw: &[u8]) -> Result<(i64, i64, i64, i64, u64), Reason>
#[path = "slot_t01-table-scalars.rs"]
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

fn parse_i64(s: &str) -> Option<i64> {
    let v: i64 = s.parse().ok()?;
    if v.to_string() != s {
        return None;
    }
    Some(v)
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
    bytes.iter().map(|b| format!("{b:02x}")).collect()
}

fn field(token: &str, name: &str) -> Option<i64> {
    let rest = token.strip_prefix(name)?.strip_prefix('=')?;
    parse_i64(rest)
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
        Some("encode") if args.len() == 6 && args[1] == "Pilot" => {
            let values = (
                field(&args[2], "alpha"),
                field(&args[3], "beta"),
                field(&args[4], "gamma"),
                field(&args[5], "delta"),
            );
            match values {
                (Some(a), Some(b), Some(g), Some(d)) => match slot::encode(a, b, g, d) {
                    Ok((bytes, bits)) => say(&format!("ok {bits} {}", hex(&bytes))),
                    Err(slot::Reason::Wire) => say("refuse wire_damaged"),
                },
                _ => say("refuse wire_damaged"),
            }
        }
        Some("decode") if args.len() == 3 && args[1] == "Pilot" => {
            match slot::decode(&unhex(&args[2])) {
                Ok((a, b, g, d, _bits)) => say(&format!("ok alpha={a} beta={b} gamma={g} delta={d}")),
                Err(slot::Reason::Wire) => say("refuse wire_damaged"),
            }
        }
        _ => die(),
    }
}
