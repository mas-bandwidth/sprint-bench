// Trusted line driver for p05-int128-fixed (tools/line_bridge.py protocol).
// The referee copies the candidate's runtime/slot_p05-int128-fixed.goose to
// p05.goose beside this file. Tokens arrive on stdin as one line:
//   encode uint128 VALUE | decode uint128 HEX | ... -> ok ... | refuse TOKEN
import os;
import .p05;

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

fn refuse(status: i64) {
    if status == 1 { say("refuse past_end"); return; }
    if status == 2 { say("refuse nonzero_padding"); return; }
    if status == 3 { say("refuse trailing_data"); return; }
    if status == 4 { say("refuse value_out_of_range"); return; }
    if status == 5 { say("refuse invalid_value"); return; }
    die();
}

fn parse_i64(s: u8[:], out: i64&) -> bool {
    if s.len == 0 { return false; }
    var acc: i64 = 0;
    for c in s {
        if c < '0' || c > '9' { return false; }
        acc = acc * 10 + ((c - '0') as i64);
        if acc < 0 { return false; }
    }
    out = acc;
    return true;
}

fn hex_out(bytes: u8[:], out: u8[>..]&) {
    let hex = "0123456789abcdef";
    if bytes.len == 0 { out.push('-'); return; }
    for b in bytes {
        out.push(hex[(b >> 4) as i64]);
        out.push(hex[(b & 15) as i64]);
    }
}

fn ok_bytes(bits: i64, bytes: u8[:]) {
    var out: u8[>..] = [];
    out.append("ok ");
    format(out, bits);
    out.push(' ');
    hex_out(bytes, out);
    say(out[..]);
}

fn ok_value(bits: i64, value: u8[:]) {
    var out: u8[>..] = [];
    out.append("ok ");
    format(out, bits);
    out.push(' ');
    out.append(value);
    say(out[..]);
}

fn main() {
    var line: u8[>..] = [];
    if !read_line(line) { die(); }
    if line.len > 0 && line[line.len - 1] == '\r' { line.pop(); }
    var toks: u8[:][>..] = [];
    split(line[..], ' ', toks);
    if toks.len < 2 { die(); }
    let encode = toks[0] == "encode";
    if !encode && toks[0] != "decode" { die(); }
    var status: i64 = 0;
    var bits: i64 = 0;
    var out: u8[>..] = [];
    if toks[1] == "uint128" && toks.len == 3 {
        if encode {
            status, bits = p05_encode_uint128(toks[2], out);
            if status == 0 { ok_bytes(bits, out[..]); return; }
        } else {
            var raw: u8[>..] = [];
            unhex(toks[2], raw);
            status, bits = p05_decode_uint128(raw[..], out);
            if status == 0 { ok_value(bits, out[..]); return; }
        }
        refuse(status);
        return;
    }
    if toks[1] == "int128" && toks.len == 5 {
        if encode {
            status, bits = p05_encode_int128(toks[2], toks[3], toks[4], out);
            if status == 0 { ok_bytes(bits, out[..]); return; }
        } else {
            var raw: u8[>..] = [];
            unhex(toks[4], raw);
            status, bits = p05_decode_int128(toks[2], toks[3], raw[..], out);
            if status == 0 { ok_value(bits, out[..]); return; }
        }
        refuse(status);
        return;
    }
    if (toks[1] == "fixed" || toks[1] == "ufixed") && toks.len == 7 {
        var ib: i64 = 0;
        var fb: i64 = 0;
        if !parse_i64(toks[2], ib) || !parse_i64(toks[3], fb) { die(); }
        if encode {
            if toks[1] == "fixed" {
                status, bits = p05_encode_fixed(ib, fb, toks[4], toks[5], toks[6], out);
            } else {
                status, bits = p05_encode_ufixed(ib, fb, toks[4], toks[5], toks[6], out);
            }
            if status == 0 { ok_bytes(bits, out[..]); return; }
        } else {
            var raw: u8[>..] = [];
            unhex(toks[6], raw);
            if toks[1] == "fixed" {
                status, bits = p05_decode_fixed(ib, fb, toks[4], toks[5], raw[..], out);
            } else {
                status, bits = p05_decode_ufixed(ib, fb, toks[4], toks[5], raw[..], out);
            }
            if status == 0 { ok_value(bits, out[..]); return; }
        }
        refuse(status);
        return;
    }
    die();
}
