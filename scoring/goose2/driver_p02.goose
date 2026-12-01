// Trusted line driver for p02-int-bits (tools/line_bridge.py protocol).
// The referee copies the candidate's runtime/slot_p02-int-bits.goose to
// p02.goose beside this file. Tokens arrive on stdin as one line:
//   decode WIDTHS HEX    -> ok V1 ... Vn | refuse TOKEN
//   encode WIDTHS V1,... -> ok BITS HEX  | refuse TOKEN
// TOKEN is the spec refusal name for the slot's status code.
import os;
import .p02;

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

fn refuse(status: i64) {
    if status == 1 { say("refuse past_end"); return; }
    if status == 2 { say("refuse nonzero_padding"); return; }
    if status == 3 { say("refuse trailing_data"); return; }
    if status == 4 { say("refuse value_out_of_range"); return; }
    if status == 5 { say("refuse non_finite_float"); return; }
    if status == 6 { say("refuse embedded_nul"); return; }
    if status == 7 { say("refuse invalid_utf8"); return; }
    die();
}

fn main() {
    var line: u8[>..] = [];
    if !read_line(line) { die(); }
    if line.len > 0 && line[line.len - 1] == '\r' { line.pop(); }
    var toks: u8[:][>..] = [];
    split(line[..], ' ', toks);
    if toks.len != 3 { die(); }
    var wtoks: u8[:][>..] = [];
    split(toks[1], ',', wtoks);
    var widths: i64[>..] = [];
    for t in wtoks {
        var w: u64 = 0;
        if !parse_u64(t, w) || w < 1 || w > 64 { die(); }
        widths.push(w as i64);
    }
    let hex = "0123456789abcdef";
    if toks[0] == "decode" {
        var raw: u8[>..] = [];
        unhex(toks[2], raw);
        var values: u64[>..] = [];
        let status = p02_decode(widths[..], raw[..], values);
        if status != 0 { refuse(status); return; }
        if values.len != widths.len { die(); }
        var out: u8[>..] = [];
        out.append("ok");
        for v in values {
            out.push(' ');
            format(out, v);
        }
        say(out[..]);
        return;
    }
    if toks[0] == "encode" {
        var vtoks: u8[:][>..] = [];
        split(toks[2], ',', vtoks);
        if vtoks.len != widths.len { die(); }
        var values: u64[>..] = [];
        for t in vtoks {
            var v: u64 = 0;
            if !parse_u64(t, v) {
                if t.len == 0 { die(); }
                for c in t { if c < '0' || c > '9' { die(); } }
                say("refuse value_out_of_range");
                return;
            }
            values.push(v);
        }
        var bytes: u8[>..] = [];
        let status, bits = p02_encode(widths[..], values[..], bytes);
        if status != 0 { refuse(status); return; }
        if bits < 0 || bytes.len != (bits + 7) / 8 { die(); }
        var out: u8[>..] = [];
        out.append("ok ");
        format(out, bits);
        out.push(' ');
        if bytes.len == 0 { out.push('-'); }
        for b in bytes {
            out.push(hex[(b >> 4) as i64]);
            out.push(hex[(b & 15) as i64]);
        }
        say(out[..]);
        return;
    }
    die();
}
