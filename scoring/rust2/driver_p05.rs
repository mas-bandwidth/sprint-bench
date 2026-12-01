// Trusted referee driver for the rust2 p05-int128-fixed slot. It speaks
// the token protocol of tools/line_bridge.py (tokens arrive as argv and as
// a matching line on stdin) over the slot's public surface:
//   pub enum Reason { PastEnd, NonzeroPadding, TrailingData, ValueOutOfRange, InvalidValue }
//   pub fn encode_uint128(value: u128) -> Result<(Vec<u8>, u64), Reason>
//   pub fn decode_uint128(raw: &[u8]) -> Result<(u128, u64), Reason>
//   pub fn encode_int128(min: i128, max: i128, value: i128) -> Result<(Vec<u8>, u64), Reason>
//   pub fn decode_int128(min: i128, max: i128, raw: &[u8]) -> Result<(i128, u64), Reason>
//   pub fn encode_fixed(integer_bits: u32, fraction_bits: u32, min: i128, max: i128, raw: i128) -> Result<(Vec<u8>, u64), Reason>
//   pub fn decode_fixed(integer_bits: u32, fraction_bits: u32, min: i128, max: i128, raw: &[u8]) -> Result<(i128, u64), Reason>
//   pub fn encode_ufixed(integer_bits: u32, fraction_bits: u32, min: u128, max: u128, raw: u128) -> Result<(Vec<u8>, u64), Reason>
//   pub fn decode_ufixed(integer_bits: u32, fraction_bits: u32, min: u128, max: u128, raw: &[u8]) -> Result<(u128, u64), Reason>
#[path = "slot_p05-int128-fixed.rs"]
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

fn parse_i128(s: &str) -> Option<i128> {
    let v: i128 = s.parse().ok()?;
    if v.to_string() != s {
        return None;
    }
    Some(v)
}

fn parse_u128(s: &str) -> Option<u128> {
    let v: u128 = s.parse().ok()?;
    if v.to_string() != s {
        return None;
    }
    Some(v)
}

fn parse_u32(s: &str) -> Option<u32> {
    let v: u32 = s.parse().ok()?;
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

fn main() {
    let args: Vec<String> = std::env::args().skip(1).collect();
    let mut line = String::new();
    if io::stdin().read_to_string(&mut line).is_err() {
        die();
    }
    if line.trim_end_matches('\n') != args.join(" ") {
        die();
    }
    let encode = match args.first().map(String::as_str) {
        Some("encode") => true,
        Some("decode") => false,
        _ => die(),
    };
    let bad_write = if encode { "refuse invalid_value" } else { "refuse value_out_of_range" };
    match args.get(1).map(String::as_str) {
        Some("uint128") if args.len() == 3 => {
            if encode {
                match parse_u128(&args[2]) {
                    Some(v) => match slot::encode_uint128(v) {
                        Ok((bytes, bits)) => say(&format!("ok {bits} {}", hex(&bytes))),
                        Err(r) => say(&refusal(r)),
                    },
                    None => say(bad_write),
                }
            } else {
                match slot::decode_uint128(&unhex(&args[2])) {
                    Ok((v, bits)) => say(&format!("ok {bits} {v}")),
                    Err(r) => say(&refusal(r)),
                }
            }
        }
        Some("int128") if args.len() == 5 => {
            let (min, max) = match (parse_i128(&args[2]), parse_i128(&args[3])) {
                (Some(a), Some(b)) => (a, b),
                _ => {
                    say(bad_write);
                    return;
                }
            };
            if encode {
                match parse_i128(&args[4]) {
                    Some(v) => match slot::encode_int128(min, max, v) {
                        Ok((bytes, bits)) => say(&format!("ok {bits} {}", hex(&bytes))),
                        Err(r) => say(&refusal(r)),
                    },
                    None => say(bad_write),
                }
            } else {
                match slot::decode_int128(min, max, &unhex(&args[4])) {
                    Ok((v, bits)) => say(&format!("ok {bits} {v}")),
                    Err(r) => say(&refusal(r)),
                }
            }
        }
        Some(kind @ ("fixed" | "ufixed")) if args.len() == 7 => {
            let (ib, fb) = match (parse_u32(&args[2]), parse_u32(&args[3])) {
                (Some(a), Some(b)) => (a, b),
                _ => {
                    say(bad_write);
                    return;
                }
            };
            if kind == "fixed" {
                let (min, max) = match (parse_i128(&args[4]), parse_i128(&args[5])) {
                    (Some(a), Some(b)) => (a, b),
                    _ => {
                        say(bad_write);
                        return;
                    }
                };
                if encode {
                    match parse_i128(&args[6]) {
                        Some(v) => match slot::encode_fixed(ib, fb, min, max, v) {
                            Ok((bytes, bits)) => say(&format!("ok {bits} {}", hex(&bytes))),
                            Err(r) => say(&refusal(r)),
                        },
                        None => say(bad_write),
                    }
                } else {
                    match slot::decode_fixed(ib, fb, min, max, &unhex(&args[6])) {
                        Ok((v, bits)) => say(&format!("ok {bits} {v}")),
                        Err(r) => say(&refusal(r)),
                    }
                }
            } else {
                let (min, max) = match (parse_u128(&args[4]), parse_u128(&args[5])) {
                    (Some(a), Some(b)) => (a, b),
                    _ => {
                        say(bad_write);
                        return;
                    }
                };
                if encode {
                    match parse_u128(&args[6]) {
                        Some(v) => match slot::encode_ufixed(ib, fb, min, max, v) {
                            Ok((bytes, bits)) => say(&format!("ok {bits} {}", hex(&bytes))),
                            Err(r) => say(&refusal(r)),
                        },
                        None => say(bad_write),
                    }
                } else {
                    match slot::decode_ufixed(ib, fb, min, max, &unhex(&args[6])) {
                        Ok((v, bits)) => say(&format!("ok {bits} {v}")),
                        Err(r) => say(&refusal(r)),
                    }
                }
            }
        }
        _ => die(),
    }
}
