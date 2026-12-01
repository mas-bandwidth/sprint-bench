// Trusted line driver for p06-strings-bytes (tools/line_bridge.py protocol).
// The referee copies the candidate's runtime/slot_p06-strings-bytes.goose to
// p06.goose beside this file. Tokens arrive on stdin as one line:
//   decode string|bytes MAX HEX -> ok BITS PAYLOADHEX | refuse REASON
//   encode string|bytes MAX HEX -> ok BITS WIREHEX    | refuse REASON
import os;
import .p06;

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
    if c >= '0' && c <= '9' { return c - '0'; }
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
    if toks.len != 4 { die(); }
    var text = false;
    if toks[1] == "string" { text = true; }
    else if toks[1] != "bytes" { die(); }
    let max, ok = parse_int(toks[2]);
    if !ok || max < 0 || max > 65535 || toks[2][0] == '+' || toks[2][0] == '-' { die(); }
    var input: u8[>..] = [];
    unhex(toks[3], input);
    var out: u8[>..] = [];
    var status: i64 = 0;
    var bits: i64 = 0;
    if toks[0] == "decode" {
        let s, b = p06_decode(text, max, input[..], out);
        status = s;
        bits = b;
    } else if toks[0] == "encode" {
        let s, b = p06_encode(text, max, input[..], out);
        status = s;
        bits = b;
    } else { die(); }
    if status != 0 { refuse(status); return; }
    if bits < 0 { die(); }
    let hex = "0123456789abcdef";
    var reply: u8[>..] = [];
    reply.append("ok ");
    format(reply, bits);
    reply.push(' ');
    if out.len == 0 { reply.push('-'); }
    for b in out {
        reply.push(hex[(b >> 4) as i64]);
        reply.push(hex[(b & 15) as i64]);
    }
    say(reply[..]);
}
