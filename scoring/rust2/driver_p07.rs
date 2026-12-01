// Trusted referee driver for the rust2 p07-packet-arrays slot. It speaks
// the token protocol of tools/line_bridge.py (tokens arrive as argv and as
// a matching line on stdin) over the slot's public surface:
//   pub enum Reason { PastEnd, NonzeroPadding, TrailingData, ValueOutOfRange, InvalidValue }
//   pub fn encode(counted: bool, min: u64, max: u64, values: &[u64]) -> Result<(Vec<u8>, u64), Reason>
//   pub fn decode(counted: bool, min: u64, max: u64, raw: &[u8]) -> Result<(Vec<u64>, u64), Reason>
#[path = "slot_p07-packet-arrays.rs"]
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

fn main() {
    let args: Vec<String> = std::env::args().skip(1).collect();
    let mut line = String::new();
    if io::stdin().read_to_string(&mut line).is_err() {
        die();
    }
    if line.trim_end_matches('\n') != args.join(" ") {
        die();
    }
    if args.len() != 5 {
        die();
    }
    let counted = match args[1].as_str() {
        "fixed" => false,
        "counted" => true,
        _ => die(),
    };
    let (min, max) = match (parse_u64(&args[2]), parse_u64(&args[3])) {
        (Some(a), Some(b)) => (a, b),
        _ => die(),
    };
    match args[0].as_str() {
        "encode" => {
            let values: Vec<u64> = if args[4] == "-" {
                Vec::new()
            } else {
                match args[4].split(',').map(parse_u64).collect::<Option<Vec<u64>>>() {
                    Some(v) => v,
                    None => {
                        say("refuse invalid_value");
                        return;
                    }
                }
            };
            match slot::encode(counted, min, max, &values) {
                Ok((bytes, bits)) => say(&format!("ok {bits} {}", hex(&bytes))),
                Err(r) => say(&refusal(r)),
            }
        }
        "decode" => match slot::decode(counted, min, max, &unhex(&args[4])) {
            Ok((values, bits)) => {
                let text = if values.is_empty() {
                    "-".to_string()
                } else {
                    values.iter().map(u64::to_string).collect::<Vec<_>>().join(",")
                };
                say(&format!("ok {bits} {text}"));
            }
            Err(r) => say(&refusal(r)),
        },
        _ => die(),
    }
}
