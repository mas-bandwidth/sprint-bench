// Trusted referee driver for the rust2 t01-table-scalars slot. It speaks
// the documented integer-field API. Forward each native result and refusal unchanged.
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

fn refused(reason: slot::Reason) {
    use slot::Reason::*;
    let name = match reason {
        Wire => "wire_damaged",
        InvalidValue => "invalid_value",
        OutOfRange => "out_of_range",
        KindMismatch => "kind_mismatch",
        MessageFormAsFile => "message_form_as_file",
        NewerForm => "newer_form",
    };
    say(&format!("refuse {name}"));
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
        Some("rust-slot-marker") if args.len() == 1 => {
            let marker: &str = slot::SLOT;
            let token = if marker.is_empty() { "-".to_owned() } else { hex(marker.as_bytes()) };
            say(&format!("ok {token}"));
        }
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
                    Err(reason) => refused(reason),
                },
                _ => die(),
            }
        }
        Some("decode") | Some("decode-bits") if args.len() == 3 && args[1] == "Pilot" => {
            match slot::decode(&unhex(&args[2])) {
                Ok((a, b, g, d, bits)) => {
                    let mut reply = format!("ok alpha={a} beta={b} gamma={g} delta={d}");
                    if args[0] == "decode-bits" {
                        reply.push_str(&format!(" {bits}"));
                    }
                    say(&reply);
                }
                Err(reason) => refused(reason),
            }
        }
        _ => die(),
    }
}
