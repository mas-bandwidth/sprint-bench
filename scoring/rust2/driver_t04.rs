// Trusted referee driver for the rust2 t04-table-strings-bytes slot. It
// speaks the token protocol of tools/line_bridge.py (tokens arrive as
// argv and as a matching line on stdin) over the slot's public surface:
//   pub enum Reason { Wire, KindMismatch, OutOfRange, LengthOverBound, InvalidValue }
//   pub fn encode(title: &[u8], payload: &[u8], seq: i64) -> Result<(Vec<u8>, u64), Reason>
//   pub fn decode(raw: &[u8]) -> Result<(Vec<u8>, Vec<u8>, i64, u64), Reason>
#[path = "slot_t04-table-strings-bytes.rs"]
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

fn unhex(s: &str) -> Option<Vec<u8>> {
    let b = s.as_bytes();
    if b.len() % 2 != 0 {
        return None;
    }
    b.chunks(2)
        .map(|p| match (nibble(p[0]), nibble(p[1])) {
            (Some(h), Some(l)) => Some((h << 4) | l),
            _ => None,
        })
        .collect()
}

fn unhex_packet(s: &str) -> Vec<u8> {
    if s == "-" {
        return Vec::new();
    }
    match unhex(s) {
        Some(v) => v,
        None => die(),
    }
}

fn name(reason: slot::Reason) -> &'static str {
    match reason {
        slot::Reason::Wire => "wire_damaged",
        slot::Reason::KindMismatch => "kind_mismatch",
        slot::Reason::OutOfRange => "out_of_range",
        slot::Reason::LengthOverBound => "length_over_bound",
        slot::Reason::InvalidValue => "invalid_value",
    }
}

fn hex(bytes: &[u8]) -> String {
    bytes.iter().map(|b| format!("{b:02x}")).collect()
}

fn main() {
    let mut arguments = std::env::args().skip(1).peekable();
    let observe_bits = arguments.peek().map(String::as_str) == Some("--observe-bits");
    if observe_bits {
        arguments.next();
    }
    let args: Vec<String> = arguments.collect();
    let mut line = String::new();
    if io::stdin().read_to_string(&mut line).is_err() {
        die();
    }
    if line.trim_end_matches('\n') != args.join(" ") {
        die();
    }
    match args.first().map(String::as_str) {
        Some("encode") if args.len() == 5 && args[1] == "Note" => {
            let title = args[2].strip_prefix("title=s:").and_then(unhex);
            let payload = args[3].strip_prefix("payload=b:").and_then(unhex);
            let seq = args[4].strip_prefix("seq=").and_then(parse_i64);
            match (title, payload, seq) {
                (Some(t), Some(p), Some(s)) => match slot::encode(&t, &p, s) {
                    Ok((bytes, bits)) => say(&format!("ok {bits} {}", hex(&bytes))),
                    Err(reason) => say(&format!("refuse {}", name(reason))),
                },
                _ => say("refuse invalid_value"),
            }
        }
        Some("decode") if args.len() == 3 && args[1] == "Note" => {
            match slot::decode(&unhex_packet(&args[2])) {
                Ok((title, payload, seq, bits)) => {
                    let fields = format!("ok title=s:{} payload=b:{} seq={seq}", hex(&title), hex(&payload));
                    if observe_bits {
                        say(&format!("{fields} bits={bits}"));
                    } else {
                        say(&fields);
                    }
                }
                Err(reason) => say(&format!("refuse {}", name(reason))),
            }
        }
        _ => die(),
    }
}
