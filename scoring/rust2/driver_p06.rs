// Trusted referee driver for the rust2 p06-strings-bytes slot. It speaks the
// token protocol of tools/line_bridge.py (tokens arrive as argv) over the
// slot's public surface:
//   pub enum Reason { PastEnd, NonzeroPadding, TrailingData, ValueOutOfRange, InvalidValue, EmbeddedNul, InvalidUtf8 }
//   pub fn decode(text: bool, max: u32, raw: &[u8]) -> Result<(Vec<u8>, u64), Reason>
//   pub fn encode(text: bool, max: u32, payload: &[u8]) -> Result<(Vec<u8>, u64), Reason>
#[path = "slot_p06-strings-bytes.rs"]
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
    if args.len() != 4 {
        die();
    }
    let text = match args[1].as_str() {
        "string" => true,
        "bytes" => false,
        _ => die(),
    };
    let m = args[2].as_bytes();
    if m.is_empty() || !m.iter().all(|c| c.is_ascii_digit()) || (m[0] == b'0' && m.len() > 1) {
        die();
    }
    let max: u32 = args[2].parse().unwrap_or_else(|_| die());
    let data = unhex(&args[3]);
    let result = match args[0].as_str() {
        "decode" => slot::decode(text, max, &data),
        "encode" => slot::encode(text, max, &data),
        _ => die(),
    };
    match result {
        Ok((bytes, bits)) => say(&format!("ok {bits} {}", hex(&bytes))),
        Err(r) => say(match r {
            slot::Reason::PastEnd => "refuse past_end",
            slot::Reason::NonzeroPadding => "refuse nonzero_padding",
            slot::Reason::TrailingData => "refuse trailing_data",
            slot::Reason::ValueOutOfRange => "refuse value_out_of_range",
            slot::Reason::InvalidValue => "refuse invalid_value",
            slot::Reason::EmbeddedNul => "refuse embedded_nul",
            slot::Reason::InvalidUtf8 => "refuse invalid_utf8",
        }),
    }
}
