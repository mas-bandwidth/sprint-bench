import os;
import .p03;

fn die() { exit(1); }

fn eq(a: u8[:], b: u8[:]) -> bool { return a == b; }

fn skip(text: u8[:], i: i64&) {
    while i < text.len {
        let c = text[i];
        if c != ' ' && c != '\t' && c != '\n' && c != '\r' { return; }
        i = i + 1;
    }
}

fn peek(text: u8[:], i: i64&) -> i64 {
    skip(text, i);
    if i >= text.len { return -1; }
    return text[i] as i64;
}

fn expect(text: u8[:], i: i64&, ch: u8) {
    if peek(text, i) != (ch as i64) { die(); }
    i = i + 1;
}

fn take(text: u8[:], i: i64&, ch: u8) -> bool {
    if peek(text, i) != (ch as i64) { return false; }
    i = i + 1;
    return true;
}

fn hex_nibble(c: u8) -> i64 {
    if c >= '0' && c <= '9' { return (c - '0') as i64; }
    if c >= 'a' && c <= 'f' { return (c - 'a') as i64 + 10; }
    if c >= 'A' && c <= 'F' { return (c - 'A') as i64 + 10; }
    return -1;
}

fn parse_string(text: u8[:], i: i64&) -> u8[>..] {
    var out: u8[>..] = [];
    expect(text, i, '"');
    while i < text.len {
        let c = text[i];
        i = i + 1;
        if c == '"' { return out; }
        if c == '\\' {
            if i >= text.len { die(); }
            let e = text[i];
            i = i + 1;
            if e == '"' || e == '\\' || e == '/' { out.push(e); }
            else if e == 'b' { out.push(8); }
            else if e == 'f' { out.push(12); }
            else if e == 'n' { out.push('\n'); }
            else if e == 'r' { out.push('\r'); }
            else if e == 't' { out.push('\t'); }
            else if e == 'u' {
                var code: i64 = 0;
                for k in 4 {
                    if i >= text.len { die(); }
                    let h = hex_nibble(text[i]);
                    i = i + 1;
                    if h < 0 { die(); }
                    code = (code << 4) | h;
                    if k < 0 { die(); }
                }
                if code >= 0x80 { die(); }
                out.push(code as! u8);
            } else { die(); }
        } else if c < 0x20 { die(); }
        else { out.push(c); }
    }
    die();
    return out;
}

fn parse_v(text: u8[:], i: i64&) {
    skip(text, i);
    if i >= text.len || text[i] != '1' { die(); }
    i = i + 1;
    if i < text.len {
        let n = text[i];
        if (n >= '0' && n <= '9') || n == '.' || n == 'e' || n == 'E' || n == '+' || n == '-' { die(); }
    }
}

fn parse_i64(s: u8[:], out: i64&) -> bool {
    var i: i64 = 0;
    var neg = false;
    if s.len > 0 && s[0] == '-' {
        neg = true;
        i = 1;
    }
    if i >= s.len || s[i] < '0' || s[i] > '9' { return false; }
    if s[i] == '0' && i + 1 < s.len { return false; }
    var acc: u64 = 0;
    let umax: u64 = 18446744073709551615;
    while i < s.len {
        let c = s[i];
        if c < '0' || c > '9' { return false; }
        let d = (c - '0') as u64;
        if acc > (umax - d) / 10 { return false; }
        acc = acc * 10 + d;
        i = i + 1;
    }
    let max_pos: u64 = 9223372036854775807;
    let min_mag: u64 = 9223372036854775808;
    if !neg {
        if acc > max_pos { return false; }
        out = acc as! i64;
        return true;
    }
    if acc > min_mag { return false; }
    if acc == min_mag {
        out = -9223372036854775808;
        return true;
    }
    out = -(acc as! i64);
    return true;
}

fn say_wire() {
    write_stdout("{\"ok\":false,\"reason\":\"wire\"}\n");
    flush_stdout();
}

fn say_range() {
    write_stdout("{\"ok\":false,\"reason\":\"range\"}\n");
    flush_stdout();
}

fn say_int(value: i64, bits: i64) {
    var out: u8[>..] = [];
    out.append("{\"ok\":true,\"value\":{\"integer\":\"");
    format(out, value);
    out.append("\",\"bits\":");
    format(out, bits);
    out.append("}}\n");
    write_stdout(out);
    flush_stdout();
}

fn say_bytes(bytes: u8[:], n: i64, bits: i64) {
    if n < 0 || n > bytes.len { die(); }
    var out: u8[>..] = [];
    out.append("{\"ok\":true,\"value\":{\"bytes\":\"");
    let hex = "0123456789abcdef";
    for i in n {
        let b = bytes[i];
        out.push(hex[(b >> 4) as i64]);
        out.push(hex[(b & 15) as i64]);
    }
    out.append("\",\"bits\":");
    format(out, bits);
    out.append("}}\n");
    write_stdout(out);
    flush_stdout();
}

fn main() {
    var raw_in: u8[>..] = [];
    read_stdin(raw_in);
    if raw_in.len == 0 || raw_in[raw_in.len - 1] != '\n' { die(); }
    var newlines = 0;
    for c in raw_in {
        if c == '\n' { newlines = newlines + 1; }
    }
    if newlines != 1 { die(); }
    let text = raw_in[0..raw_in.len - 1];
    var i: i64 = 0;
    expect(text, i, '{');
    if take(text, i, '}') { die(); }
    var saw_v = 0;
    var saw_slot = 0;
    var saw_op = 0;
    var saw_params = 0;
    var saw_input = 0;
    var saw_bytes = 0;
    var saw_integer = 0;
    var op: u8[>..] = [];
    var minv: u8[>..] = [];
    var maxv: u8[>..] = [];
    var bytes: u8[>..] = [];
    var integer: u8[>..] = [];
    loop {
        let key = parse_string(text, i);
        expect(text, i, ':');
        if eq(key, "v") {
            if saw_v != 0 { die(); }
            saw_v = 1;
            parse_v(text, i);
        } else if eq(key, "slot") {
            if saw_slot != 0 { die(); }
            saw_slot = 1;
            let slot = parse_string(text, i);
            if !eq(slot, "p03-ranged-int") { die(); }
        } else if eq(key, "op") {
            if saw_op != 0 { die(); }
            saw_op = 1;
            let name = parse_string(text, i);
            op.append(name);
        } else if eq(key, "params") {
            if saw_params != 0 { die(); }
            saw_params = 1;
            expect(text, i, '{');
            if take(text, i, '}') { die(); }
            var saw_min = 0;
            var saw_max = 0;
            loop {
                let pk = parse_string(text, i);
                expect(text, i, ':');
                if eq(pk, "min") {
                    if saw_min != 0 { die(); }
                    saw_min = 1;
                    let s = parse_string(text, i);
                    minv.append(s);
                } else if eq(pk, "max") {
                    if saw_max != 0 { die(); }
                    saw_max = 1;
                    let s = parse_string(text, i);
                    maxv.append(s);
                } else { die(); }
                if take(text, i, '}') { break; }
                expect(text, i, ',');
            }
            if saw_min == 0 || saw_max == 0 { die(); }
        } else if eq(key, "input") {
            if saw_input != 0 { die(); }
            saw_input = 1;
            expect(text, i, '{');
            if !take(text, i, '}') {
                loop {
                    let ik = parse_string(text, i);
                    expect(text, i, ':');
                    if eq(ik, "bytes") {
                        if saw_bytes != 0 { die(); }
                        saw_bytes = 1;
                        let s = parse_string(text, i);
                        bytes.append(s);
                    } else if eq(ik, "integer") {
                        if saw_integer != 0 { die(); }
                        saw_integer = 1;
                        let s = parse_string(text, i);
                        integer.append(s);
                    } else { die(); }
                    if take(text, i, '}') { break; }
                    expect(text, i, ',');
                }
            }
        } else { die(); }
        if take(text, i, '}') { break; }
        expect(text, i, ',');
    }
    skip(text, i);
    if i != text.len || saw_v == 0 || saw_slot == 0 || saw_op == 0 || saw_params == 0 || saw_input == 0 { die(); }
    var lo: i64 = 0;
    var hi: i64 = 0;
    if !parse_i64(minv, lo) || !parse_i64(maxv, hi) { die(); }
    if eq(op, "decode") {
        if saw_bytes == 0 || saw_integer != 0 { die(); }
        if (bytes.len % 2) != 0 { say_wire(); return; }
        var raw: u8[>..] = [];
        var k: i64 = 0;
        while k < bytes.len {
            let a = hex_nibble(bytes[k]);
            let b = hex_nibble(bytes[k + 1]);
            if a < 0 || b < 0 { say_wire(); return; }
            raw.push(((a << 4) | b) as! u8);
            k = k + 2;
        }
        let got = decode(lo, hi, raw);
        if got.status != 0 { say_wire(); return; }
        say_int(got.value, got.bits);
        return;
    }
    if eq(op, "encode") {
        if saw_integer == 0 || saw_bytes != 0 { die(); }
        var value: i64 = 0;
        if !parse_i64(integer, value) { say_range(); return; }
        let got = encode(lo, hi, value);
        if got.status != 0 { say_range(); return; }
        if got.n < 0 || got.n > got.bytes.len { die(); }
        say_bytes(got.bytes, got.n, got.bits);
        return;
    }
    die();
}
