// Trusted referee driver for the rust2 p08-packet-structs-unions slot. It
// speaks the token protocol of tools/line_bridge.py (tokens arrive as
// argv and as a matching line on stdin) over the slot's public surface:
//   pub enum Reason { PastEnd, NonzeroPadding, TrailingData, ValueOutOfRange, InvalidValue }
//   pub fn encode_arms(lead: u64, flag: u64, a: u64, b: u64, tail: u64) -> Result<(Vec<u8>, u64), Reason>
//   pub fn decode_arms(raw: &[u8]) -> Result<(u64, u64, u64, u64, u64, u64), Reason>
//   pub fn encode_holds(lead: u64, tag: u64, arm: u64, tail: u64) -> Result<(Vec<u8>, u64), Reason>
//   pub fn decode_holds(raw: &[u8]) -> Result<(u64, u64, u64, u64, u64), Reason>
#[path = "slot_p08-packet-structs-unions.rs"]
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

fn parse_u64(s: &str) -> Option<u64> {
    let v: u64 = s.parse().ok()?;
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
    if bytes.is_empty() {
        return "-".to_string();
    }
    bytes.iter().map(|b| format!("{b:02x}")).collect()
}

fn refusal(r: slot::Reason) -> String {
    match r {
        slot::Reason::PastEnd => "refuse past_end".to_string(),
        slot::Reason::NonzeroPadding => "refuse nonzero_padding".to_string(),
        slot::Reason::TrailingData => "refuse trailing_data".to_string(),
        slot::Reason::ValueOutOfRange => "refuse value_out_of_range".to_string(),
        slot::Reason::InvalidValue => "refuse invalid_value".to_string(),
    }
}

fn nums(args: &[String]) -> Option<Vec<u64>> {
    args.iter().map(|a| parse_u64(a)).collect()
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
    match (args.first().map(String::as_str), args.get(1).map(String::as_str)) {
        (Some("encode"), Some("ArmsDisagree")) if args.len() == 7 => {
            let n = match nums(&args[2..]) {
                Some(v) => v,
                None => {
                    say("refuse invalid_value");
                    return;
                }
            };
            match slot::encode_arms(n[0], n[1], n[2], n[3], n[4]) {
                Ok((bytes, bits)) => say(&format!("ok {bits} {}", hex(&bytes))),
                Err(r) => say(&refusal(r)),
            }
        }
        (Some("decode"), Some("ArmsDisagree")) if args.len() == 3 => {
            match slot::decode_arms(&unhex(&args[2])) {
                Ok((bits, lead, flag, a, b, tail)) => say(&format!("ok {bits} {lead} {flag} {a} {b} {tail}")),
                Err(r) => say(&refusal(r)),
            }
        }
        (Some("encode"), Some("HoldsUneven")) if args.len() == 6 => {
            let n = match nums(&args[2..]) {
                Some(v) => v,
                None => {
                    say("refuse invalid_value");
                    return;
                }
            };
            match slot::encode_holds(n[0], n[1], n[2], n[3]) {
                Ok((bytes, bits)) => say(&format!("ok {bits} {}", hex(&bytes))),
                Err(r) => say(&refusal(r)),
            }
        }
        (Some("decode"), Some("HoldsUneven")) if args.len() == 3 => {
            match slot::decode_holds(&unhex(&args[2])) {
                Ok((bits, lead, tag, arm, tail)) => say(&format!("ok {bits} {lead} {tag} {arm} {tail}")),
                Err(r) => say(&refusal(r)),
            }
        }
        _ => die(),
    }
}
