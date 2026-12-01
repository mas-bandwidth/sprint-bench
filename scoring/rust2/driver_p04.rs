// Trusted referee driver for the rust2 p04-floats-compressed slot. It speaks
// the token protocol of tools/line_bridge.py (tokens arrive as argv) over the
// slot's public surface:
//   pub enum Reason { PastEnd, NonzeroPadding, TrailingData, NonFiniteFloat, ValueOutOfRange, InvalidValue }
//   pub fn decode_float32(raw: &[u8]) -> Result<u32, Reason>
//   pub fn encode_float32(bits: u32) -> Result<Vec<u8>, Reason>
//   pub fn decode_float64(raw: &[u8]) -> Result<u64, Reason>
//   pub fn encode_float64(bits: u64) -> Result<Vec<u8>, Reason>
//   pub fn decode_compressed(min: f32, max: f32, res: f32, raw: &[u8]) -> Result<(u32, u32), Reason>
//   pub fn encode_compressed(min: f32, max: f32, res: f32, step: u32) -> Result<(Vec<u8>, u32), Reason>
#[path = "slot_p04-floats-compressed.rs"]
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

fn reason(r: slot::Reason) -> &'static str {
    match r {
        slot::Reason::PastEnd => "past_end",
        slot::Reason::NonzeroPadding => "nonzero_padding",
        slot::Reason::TrailingData => "trailing_data",
        slot::Reason::NonFiniteFloat => "non_finite_float",
        slot::Reason::ValueOutOfRange => "value_out_of_range",
        slot::Reason::InvalidValue => "invalid_value",
    }
}

fn refuse(r: slot::Reason) {
    say(&format!("refuse {}", reason(r)));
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

fn ieee(s: &str, digits: usize) -> u64 {
    if s.len() != digits || !s.bytes().all(|c| nibble(c).is_some()) {
        die();
    }
    u64::from_str_radix(s, 16).unwrap_or_else(|_| die())
}

fn real(s: &str) -> f32 {
    let ok = !s.is_empty() && s.bytes().all(|c| c.is_ascii_digit() || matches!(c, b'-' | b'+' | b'.' | b'e' | b'E'));
    if !ok {
        die();
    }
    s.parse::<f32>().unwrap_or_else(|_| die())
}

fn main() {
    let args: Vec<String> = std::env::args().skip(1).collect();
    if args.len() < 3 {
        die();
    }
    let op = args[0].as_str();
    match (op, args[1].as_str(), args.len()) {
        ("decode", "float32", 3) => match slot::decode_float32(&unhex(&args[2])) {
            Ok(bits) => say(&format!("ok {bits:08x}")),
            Err(r) => refuse(r),
        },
        ("encode", "float32", 3) => match slot::encode_float32(ieee(&args[2], 8) as u32) {
            Ok(bytes) => say(&format!("ok 32 {}", hex(&bytes))),
            Err(r) => refuse(r),
        },
        ("decode", "float64", 3) => match slot::decode_float64(&unhex(&args[2])) {
            Ok(bits) => say(&format!("ok {bits:016x}")),
            Err(r) => refuse(r),
        },
        ("encode", "float64", 3) => match slot::encode_float64(ieee(&args[2], 16)) {
            Ok(bytes) => say(&format!("ok 64 {}", hex(&bytes))),
            Err(r) => refuse(r),
        },
        (_, "compressed_float", 6) => {
            let (lo, hi, res) = (real(&args[2]), real(&args[3]), real(&args[4]));
            if op == "decode" {
                match slot::decode_compressed(lo, hi, res, &unhex(&args[5])) {
                    Ok((step, bits)) => say(&format!("ok {bits} {step}")),
                    Err(r) => refuse(r),
                }
            } else if op == "encode" {
                let s = args[5].as_bytes();
                if s.is_empty() || !s.iter().all(|c| c.is_ascii_digit()) || (s[0] == b'0' && s.len() > 1) {
                    die();
                }
                // A step that does not fit u32 is above every legal steps (at most 4294967040).
                let Ok(step) = args[5].parse::<u32>() else {
                    say("refuse invalid_value");
                    return;
                };
                match slot::encode_compressed(lo, hi, res, step) {
                    Ok((bytes, bits)) => say(&format!("ok {bits} {}", hex(&bytes))),
                    Err(r) => refuse(r),
                }
            } else {
                die();
            }
        }
        _ => die(),
    }
}
