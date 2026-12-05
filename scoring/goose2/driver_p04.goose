// Trusted line driver for p04-floats-compressed (tools/line_bridge.py protocol).
// The referee copies the candidate's runtime/slot_p04-floats-compressed.goose
// to p04.goose beside this file. Tokens arrive on stdin as one line:
//   decode float32|float64 HEX                  -> ok IEEEBITSHEX | refuse REASON
//   encode float32|float64 IEEEBITSHEX          -> ok BITS HEX    | refuse REASON
//   decode compressed_float MIN MAX RES HEX     -> ok BITS STEP   | refuse REASON
//   encode compressed_float MIN MAX RES STEP    -> ok BITS HEX    | refuse REASON
//   decode compressed_value MIN MAX RES INTEGER -> ok IEEEBITSHEX | refuse REASON
//   encode compressed_value MIN MAX RES IEEEBITSHEX -> ok STEP | refuse REASON
import os;
import .p04;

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

// Exactly `digits` lowercase hex digits, big-endian.
fn parse_hex_bits(s: u8[:], digits: i64) -> u64 {
    if s.len != digits { die(); }
    var v: u64 = 0;
    for c in s {
        let h = hex_nibble(c);
        if h < 0 { die(); }
        v = (v << 4) | (h as u64);
    }
    return v;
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

fn parse_f32(s: u8[:]) -> f32 {
    let v, ok = parse_flt(s);
    if !ok { die(); }
    return v as f32;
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

fn push_hex(out: u8[>..]&, bytes: u8[:]) {
    let hex = "0123456789abcdef";
    if bytes.len == 0 { out.push('-'); }
    for b in bytes {
        out.push(hex[(b >> 4) as i64]);
        out.push(hex[(b & 15) as i64]);
    }
}

fn push_bits_hex(out: u8[>..]&, v: u64, digits: i64) {
    let hex = "0123456789abcdef";
    for k in digits {
        let shift = (4 * (digits - 1 - k)) as u64;
        out.push(hex[((v >> shift) & 15) as i64]);
    }
}

fn main() {
    var line: u8[>..] = [];
    if !read_line(line) { die(); }
    if line.len > 0 && line[line.len - 1] == '\r' { line.pop(); }
    var toks: u8[:][>..] = [];
    split(line[..], ' ', toks);
    if toks.len < 3 { die(); }
    let decode = toks[0] == "decode";
    if !decode && toks[0] != "encode" { die(); }
    var reply: u8[>..] = [];
    if toks[1] == "float32" || toks[1] == "float64" {
        if toks.len != 3 { die(); }
        let wide = toks[1] == "float64";
        let digits: i64 = if wide { 16 } else { 8 };
        if decode {
            var raw: u8[>..] = [];
            unhex(toks[2], raw);
            var status: i64 = 0;
            var bits: u64 = 0;
            if wide {
                let s, b = p04_float64_decode(raw[..]);
                status = s;
                bits = b;
            } else {
                let s, b = p04_float32_decode(raw[..]);
                status = s;
                bits = b;
            }
            if status != 0 { refuse(status); return; }
            reply.append("ok ");
            push_bits_hex(reply, bits, digits);
            say(reply[..]);
            return;
        }
        let bits = parse_hex_bits(toks[2], digits);
        var out: u8[>..] = [];
        var status: i64 = 0;
        if wide { status = p04_float64_encode(bits, out); }
        else { status = p04_float32_encode(bits as! u32, out); }
        if status != 0 { refuse(status); return; }
        if out.len != digits / 2 { die(); }
        reply.append("ok ");
        format(reply, digits * 4);
        reply.push(' ');
        push_hex(reply, out[..]);
        say(reply[..]);
        return;
    }
    if toks[1] == "compressed_value" {
        if toks.len != 6 { die(); }
        let min = parse_f32(toks[2]);
        let max = parse_f32(toks[3]);
        let res = parse_f32(toks[4]);
        if decode {
            var step: u64 = 0;
            if !parse_u64(toks[5], step) || step > 4294967295 { die(); }
            let status, value = p04_dequantize(min, max, res, step as! u32);
            if status != 0 { refuse(status); return; }
            var values: f32[>..] = [];
            values.push(value);
            let img = to_bytes(values);
            if img.len != 5 || img[0] != 4 { die(); }
            let raw = (img[1] as u32) | ((img[2] as u32) << 8)
                    | ((img[3] as u32) << 16) | ((img[4] as u32) << 24);
            reply.append("ok ");
            push_bits_hex(reply, raw, 8);
        } else {
            let raw = parse_hex_bits(toks[5], 8);
            var img: u8[5] = [4, (raw & 255) as u8, ((raw >> 8) & 255) as u8,
                              ((raw >> 16) & 255) as u8, ((raw >> 24) & 255) as u8];
            let values, ok = from_bytes<f32[>..]>(img[..]);
            if !ok || values.len != 1 { die(); }
            let status, step = p04_quantize(min, max, res, values[0]);
            if status != 0 { refuse(status); return; }
            reply.append("ok ");
            format(reply, step);
        }
        say(reply[..]);
        return;
    }
    if toks[1] == "compressed_float" {
        if toks.len != 6 { die(); }
        let min = parse_f32(toks[2]);
        let max = parse_f32(toks[3]);
        let res = parse_f32(toks[4]);
        if decode {
            var raw: u8[>..] = [];
            unhex(toks[5], raw);
            let status, step, bits = p04_compressed_decode(min, max, res, raw[..]);
            if status != 0 { refuse(status); return; }
            if bits < 0 { die(); }
            reply.append("ok ");
            format(reply, bits);
            reply.push(' ');
            format(reply, step);
            say(reply[..]);
            return;
        }
        var step: u64 = 0;
        if !parse_u64(toks[5], step) {
            for c in toks[5] { if c < '0' || c > '9' { die(); } }
            say("refuse value_out_of_range");
            return;
        }
        var out: u8[>..] = [];
        let status, bits = p04_compressed_encode(min, max, res, step, out);
        if status != 0 { refuse(status); return; }
        if bits < 0 || out.len != (bits + 7) / 8 { die(); }
        reply.append("ok ");
        format(reply, bits);
        reply.push(' ');
        push_hex(reply, out[..]);
        say(reply[..]);
        return;
    }
    die();
}
