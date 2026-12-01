// p03-ranged-int protocol driver. Missing encode/decode never reaches here:
// the build substitutes a program that exits 1 with no stdout.
import "slot_p03-ranged-int.lobster"

class packet:
    op = ""
    minv = ""
    maxv = ""
    hexv = ""
    intv = ""
    saw_v = 0
    saw_slot = 0
    saw_op = 0
    saw_params = 0
    saw_input = 0
    saw_min = 0
    saw_max = 0
    saw_bytes = 0
    saw_integer = 0

var src = ""
var pos = 0

def die():
    set_exit_code(1)
    return from program

def skip():
    while pos < length(src):
        let c = src[pos]
        if c != ' ' and c != '\t' and c != '\n' and c != '\r':
            return
        pos = pos + 1

def peek() -> int:
    skip()
    if pos >= length(src):
        return -1
    return src[pos]

def take(ch:int) -> int:
    if peek() == ch:
        pos = pos + 1
        return 1
    return 0

def expect(ch:int):
    if take(ch) == 0:
        die()

def hex_nibble(c:int) -> int:
    if c >= '0' and c <= '9':
        return c - '0'
    if c >= 'a' and c <= 'f':
        return c - 'a' + 10
    if c >= 'A' and c <= 'F':
        return c - 'A' + 10
    return -1

def append_byte(s:string, ch:int) -> string:
    let grown, at = write_int8_le(s, length(s), ch)
    if at == length(grown):
        return grown
    return grown

def parse_string() -> string:
    expect(34)
    var out = ""
    while pos < length(src):
        let c = src[pos]
        pos = pos + 1
        if c == 34:
            return out
        if c == 92:
            if pos >= length(src):
                die()
            let e = src[pos]
            pos = pos + 1
            var ch = e
            if e == 34 or e == 92 or e == 47:
                ch = e
            elif e == 'b':
                ch = 8
            elif e == 'f':
                ch = 12
            elif e == 'n':
                ch = 10
            elif e == 'r':
                ch = 13
            elif e == 't':
                ch = 9
            elif e == 'u':
                var code = 0
                var k = 0
                while k < 4:
                    if pos >= length(src):
                        die()
                    let h = hex_nibble(src[pos])
                    pos = pos + 1
                    if h < 0:
                        die()
                    code = (code << 4) | h
                    k = k + 1
                if code >= 128:
                    die()
                ch = code
            else:
                die()
            out = append_byte(out, ch)
        else:
            if c < 32:
                die()
            out = append_byte(out, c)
    die()
    return ""

def parse_v():
    skip()
    if pos >= length(src) or src[pos] != '1':
        die()
    pos = pos + 1
    if pos < length(src):
        let n = src[pos]
        if (n >= '0' and n <= '9') or n == '.' or n == 'e' or n == 'E' or n == '+' or n == '-':
            die()

def parse_params(r):
    var saw_min = 0
    var saw_max = 0
    expect('{')
    if take('}') == 1:
        die()
    while 1:
        let key = parse_string()
        expect(':')
        if key == "min":
            if saw_min != 0:
                die()
            saw_min = 1
            r.minv = parse_string()
        elif key == "max":
            if saw_max != 0:
                die()
            saw_max = 1
            r.maxv = parse_string()
        else:
            die()
        if take('}') == 1:
            if saw_min == 0 or saw_max == 0:
                die()
            return
        expect(',')

def parse_input(r):
    var saw_bytes = 0
    var saw_integer = 0
    expect('{')
    if take('}') == 1:
        return
    while 1:
        let key = parse_string()
        expect(':')
        if key == "bytes":
            if saw_bytes != 0:
                die()
            saw_bytes = 1
            r.hexv = parse_string()
        elif key == "integer":
            if saw_integer != 0:
                die()
            saw_integer = 1
            r.intv = parse_string()
        else:
            die()
        if take('}') == 1:
            r.saw_bytes = saw_bytes
            r.saw_integer = saw_integer
            return
        expect(',')

def parse_req(r):
    expect('{')
    if take('}') == 1:
        die()
    while 1:
        let key = parse_string()
        expect(':')
        if key == "v":
            if r.saw_v != 0:
                die()
            r.saw_v = 1
            parse_v()
        elif key == "slot":
            if r.saw_slot != 0:
                die()
            r.saw_slot = 1
            let slot = parse_string()
            if slot != "p03-ranged-int":
                die()
        elif key == "op":
            if r.saw_op != 0:
                die()
            r.saw_op = 1
            r.op = parse_string()
        elif key == "params":
            if r.saw_params != 0:
                die()
            r.saw_params = 1
            parse_params(r)
        elif key == "input":
            if r.saw_input != 0:
                die()
            r.saw_input = 1
            parse_input(r)
        else:
            die()
        if take('}') == 1:
            return
        expect(',')

def parse_i64(s:string) -> int, int:
    let n = length(s)
    if n == 0:
        return 0, 0
    var i = 0
    if s[0] == '-':
        if n == 1:
            return 0, 0
        i = 1
    let c0 = s[i]
    if c0 < '0' or c0 > '9':
        return 0, 0
    if c0 == '0' and i + 1 != n:
        return 0, 0
    let v, ok = string_to_int(s, 10)
    if ok != true:
        return 0, 0
    return v, 1

def hex_to_bytes(hx:string) -> string, int:
    let n = length(hx)
    if (n % 2) != 0:
        return "", 0
    var buf = ""
    if n > 0:
        buf = ensure_size("", n / 2, 0)
    var i = 0
    var at = 0
    while i < n:
        let a = hex_nibble(hx[i])
        let b = hex_nibble(hx[i + 1])
        if a < 0 or b < 0:
            return "", 0
        buf, at = write_int8_le(buf, i / 2, (a << 4) | b)
        i = i + 2
    if at < 0:
        return "", 0
    return buf, 1

def fmt_i64(v:int) -> string:
    if v == 0x8000000000000000:
        return "-9223372036854775808"
    var neg = 0
    var u = v
    if v < 0:
        neg = 1
        u = -v
    var digits = ""
    if u == 0:
        digits = "0"
    while u > 0:
        digits = substring("0123456789", u % 10, 1) + digits
        u = u / 10
    if neg != 0:
        return "-" + digits
    return digits

def say_wire():
    print "\{\"ok\":false,\"reason\":\"wire\"\}"

def say_range():
    print "\{\"ok\":false,\"reason\":\"range\"\}"

def say_int(v:int, bits:int):
    print "\{\"ok\":true,\"value\":\{\"integer\":\"" + fmt_i64(v) + "\",\"bits\":" + bits + "\}\}"

def say_bytes(hx:string, bits:int):
    print "\{\"ok\":true,\"value\":\{\"bytes\":\"" + hx + "\",\"bits\":" + bits + "\}\}"

let line = get_line("")
let extra = get_line("")
if length(line) == 0 or length(extra) != 0:
    die()
src = line
let req = packet {}
parse_req(req)
skip()
if pos != length(src) or req.saw_v == 0 or req.saw_slot == 0 or req.saw_op == 0 or req.saw_params == 0 or req.saw_input == 0:
    die()
let lo, oklo = parse_i64(req.minv)
let hi, okhi = parse_i64(req.maxv)
if oklo != 1 or okhi != 1:
    die()
if req.op == "decode":
    if req.saw_bytes == 0 or req.saw_integer != 0:
        die()
    let raw, okhex = hex_to_bytes(req.hexv)
    if okhex != 1:
        say_wire()
    else:
        let st, value, bits = decode(lo, hi, raw)
        if st != 0:
            say_wire()
        else:
            say_int(value, bits)
elif req.op == "encode":
    if req.saw_integer == 0 or req.saw_bytes != 0:
        die()
    let value, okv = parse_i64(req.intv)
    if okv != 1:
        say_range()
    else:
        let st, hx, bits = encode(lo, hi, value)
        if st != 0:
            say_range()
        else:
            say_bytes(hx, bits)
else:
    die()
