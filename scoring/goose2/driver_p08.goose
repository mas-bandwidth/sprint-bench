// Trusted line driver for p08-packet-structs-unions (tools/line_bridge.py protocol).
// The referee copies the candidate's runtime/slot_p08-packet-structs-unions.goose to
// p08.goose beside this file. Tokens arrive on stdin as one line.
import os;
import .p08;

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
    if status == 5 { say("refuse invalid_value"); return; }
    die();
}

fn ok_bytes(bits: i64, bytes: u8[:]) {
    let hex = "0123456789abcdef";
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
}

fn ok_values(bits: i64, values: u64[:]) {
    var out: u8[>..] = [];
    out.append("ok ");
    format(out, bits);
    for v in values {
        out.push(' ');
        format(out, v);
    }
    say(out[..]);
}

// Return the actual values written to caller-owned storage. The parent checks their contents.
fn observed(status: i64, bits: i64, values: u64[:]) {
    var line: u8[>..] = [];
    line.append("observed ");
    format(line, status);
    line.push(' ');
    if status == 0 { format(line, bits); } else { line.push('-'); }
    for v in values {
        line.push(' ');
        format(line, v);
    }
    say(line[..]);
}

fn observe_call(toks: u8[:][:]) {
    let encode = toks[0] == "encode-buffer";
    let arms = toks[1] == "ArmsDisagree";
    if !arms && toks[1] != "HoldsUneven" { die(); }
    if !encode {
        if toks.len != 3 { die(); }
        var raw: u8[>..] = [];
        unhex(toks[2], raw);
        var fields: u64[>..] = [701, 9901];
        if arms {
            let status, nbits = p08_decode_arms(raw[..], fields);
            observed(status, nbits, fields[..]);
        } else {
            let status, nbits = p08_decode_holds(raw[..], fields);
            observed(status, nbits, fields[..]);
        }
        return;
    }
    var args: u64[>..] = [];
    for i in (toks.len - 2) {
        var v: u64 = 0;
        if !parse_u64(toks[i + 2], v) { die(); }
        args.push(v);
    }
    var bytes: u8[>..] = [174, 57];
    var status: i64 = 0;
    var nbits: i64 = 0;
    if arms {
        if args.len != 5 { die(); }
        let s, n = p08_encode_arms(args[0], args[1], args[2], args[3], args[4], bytes);
        status = s;
        nbits = n;
    } else {
        if args.len != 4 { die(); }
        let s, n = p08_encode_holds(args[0], args[1], args[2], args[3], bytes);
        status = s;
        nbits = n;
    }
    var values: u64[>..] = [];
    for b in bytes { values.push(b as u64); }
    observed(status, nbits, values[..]);
}

fn main() {
    var line: u8[>..] = [];
    if !read_line(line) { die(); }
    if line.len > 0 && line[line.len - 1] == '\r' { line.pop(); }
    var toks: u8[:][>..] = [];
    split(line[..], ' ', toks);
    if toks.len < 2 { die(); }
    if toks[0] == "encode-buffer" || toks[0] == "decode-buffer" { observe_call(toks[..]); return; }
    if toks[0] == "encode" && toks[1] == "ArmsDisagree" && toks.len == 7 {
        var nums: u64[>..] = [];
        var bad = false;
        for i in 5 {
            var v: u64 = 0;
            if !parse_u64(toks[2 + i], v) { bad = true; }
            nums.push(v);
        }
        if bad { say("refuse invalid_value"); return; }
        var bytes: u8[>..] = [];
        let status, bits = p08_encode_arms(nums[0], nums[1], nums[2], nums[3], nums[4], bytes);
        if status != 0 { refuse(status); return; }
        ok_bytes(bits, bytes[..]);
        return;
    }
    if toks[0] == "decode" && toks[1] == "ArmsDisagree" && toks.len == 3 {
        var raw: u8[>..] = [];
        unhex(toks[2], raw);
        var values: u64[>..] = [];
        let status, bits = p08_decode_arms(raw[..], values);
        if status != 0 { refuse(status); return; }
        ok_values(bits, values[..]);
        return;
    }
    if toks[0] == "encode" && toks[1] == "HoldsUneven" && toks.len == 6 {
        var nums: u64[>..] = [];
        var bad = false;
        for i in 4 {
            var v: u64 = 0;
            if !parse_u64(toks[2 + i], v) { bad = true; }
            nums.push(v);
        }
        if bad { say("refuse invalid_value"); return; }
        var bytes: u8[>..] = [];
        let status, bits = p08_encode_holds(nums[0], nums[1], nums[2], nums[3], bytes);
        if status != 0 { refuse(status); return; }
        ok_bytes(bits, bytes[..]);
        return;
    }
    if toks[0] == "decode" && toks[1] == "HoldsUneven" && toks.len == 3 {
        var raw: u8[>..] = [];
        unhex(toks[2], raw);
        var values: u64[>..] = [];
        let status, bits = p08_decode_holds(raw[..], values);
        if status != 0 { refuse(status); return; }
        ok_values(bits, values[..]);
        return;
    }
    die();
}
