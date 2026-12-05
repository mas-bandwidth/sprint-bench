// Trusted line driver for p01-const-enum-flags (tools/line_bridge.py protocol).
// The referee copies the candidate's runtime/slot_p01-const-enum-flags.goose to
// p01.goose beside this file. Tokens arrive on stdin as one line:
//   encode Sample STATE MASK -> ok 13 HEX | refuse TOKEN
//   decode Sample HEX        -> ok 13 STATE MASK | refuse TOKEN
import os;
import .p01;

fn die() { exit(1); }

fn split(s: u8[:], sep: u8, out: u8[:][>..]&) {
    var start: i64 = 0;
    for i in s.len {
        if s[i] == sep {
            out.push(s[start..i]);
            start = i + 1;
        }
    }
    out.push(s[start..]);
}

fn parse_u64(s: u8[:], out: u64&) -> bool {
    if s.len == 0 || s.len > 20 { return false; }
    if s[0] == '0' && s.len > 1 { return false; }
    var acc: u64 = 0;
    let umax: u64 = 18446744073709551615;
    for c in s {
        if c < '0' || c > '9' { return false; }
        let d = (c - '0') as u64;
        if acc > (umax - d) / 10 { return false; }
        acc = acc * 10 + d;
    }
    out = acc;
    return true;
}

fn hex_nibble(c: u8) -> i64 {
    if c >= '0' && c <= '9' { return (c - '0') as i64; }
    if c >= 'a' && c <= 'f' { return (c - 'a') as i64 + 10; }
    return -1;
}

fn unhex(s: u8[:], out: u8[>..]&) {
    if s.len == 1 && s[0] == '-' { return; }
    if s.len % 2 != 0 { die(); }
    var k: i64 = 0;
    while k < s.len {
        let a = hex_nibble(s[k]);
        let b = hex_nibble(s[k + 1]);
        if a < 0 || b < 0 { die(); }
        out.push(((a << 4) | b) as! u8);
        k = k + 2;
    }
}

fn say(line: u8[:]) {
    write_stdout(line);
    write_stdout("\n");
    flush_stdout();
}

// A completed call that violates the output contract is a semantic mismatch.
fn output_mismatch() {
    say("refuse output_contract");
    exit(0);
}

fn main() {
    var line: u8[>..] = [];
    if !read_line(line) { die(); }
    if line.len > 0 && line[line.len - 1] == '\r' { line.pop(); }
    var toks: u8[:][>..] = [];
    split(line[..], ' ', toks);
    let hex = "0123456789abcdef";
    if toks.len == 4 && toks[0] == "encode" && toks[1] == "Sample" {
        var state: u64 = 0;
        var mask: u64 = 0;
        if !parse_u64(toks[2], state) || !parse_u64(toks[3], mask) {
            say("refuse invalid_value");
            return;
        }
        var bytes: u8[>..] = [];
        let status, bits = p01_encode(state, mask, bytes);
        var prefixed: u8[>..] = [165, 90];
        let other_status, other_bits = p01_encode(state, mask, prefixed);
        if other_status != status || prefixed.len < 2 || prefixed[0] != 165 || prefixed[1] != 90 { output_mismatch(); }
        if status == 2 {
            if bytes.len != 0 || prefixed.len != 2 { output_mismatch(); }
            say("refuse invalid_value"); return;
        }
        if status != 0 { die(); }
        if bytes.len != 2 || prefixed.len != 4 || other_bits != bits { output_mismatch(); }
        if prefixed[2] != bytes[0] || prefixed[3] != bytes[1] { output_mismatch(); }
        var out: u8[>..] = [];
        out.append("ok ");
        format(out, bits);
        out.push(' ');
        for b in bytes {
            out.push(hex[(b >> 4) as i64]);
            out.push(hex[(b & 15) as i64]);
        }
        say(out[..]);
        return;
    }
    if toks.len == 3 && toks[0] == "decode" && toks[1] == "Sample" {
        var raw: u8[>..] = [];
        unhex(toks[2], raw);
        var values: u64[>..] = [];
        let status, bits = p01_decode(raw[..], values);
        var prefixed: u64[>..] = [165, 90];
        let other_status, other_bits = p01_decode(raw[..], prefixed);
        if other_status != status || prefixed.len < 2 || prefixed[0] != 165 || prefixed[1] != 90 { output_mismatch(); }
        if status == 1 {
            if values.len != 0 || prefixed.len != 2 { output_mismatch(); }
            say("refuse wire"); return;
        }
        if status != 0 || values.len != 2 { die(); }
        if prefixed.len != 4 || other_bits != bits { output_mismatch(); }
        if prefixed[2] != values[0] || prefixed[3] != values[1] { output_mismatch(); }
        var out: u8[>..] = [];
        out.append("ok ");
        format(out, bits);
        out.push(' ');
        format(out, values[0]);
        out.push(' ');
        format(out, values[1]);
        say(out[..]);
        return;
    }
    die();
}
