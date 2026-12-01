// p04-floats-compressed line-bridge driver (tools/line_bridge.py tokens as argv after "--").
// It only parses tokens and formats results; every verdict comes from the slot runtime.
import "slot_p04-floats-compressed.lobster"

// ---- driver-private helpers (drv_ prefix; stdlib only) ----

def drv_fail():
    set_exit_code(1)
    return from program

def drv_nibble(c: int) -> int:
    if c >= '0' and c <= '9':
        return c - '0'
    if c >= 'a' and c <= 'f':
        return c - 'a' + 10
    return -1

// A bridge hex token ("-" is the empty byte string) as a binary string.
def drv_unhex(t: string) -> string:
    if t == "-":
        return ""
    let n = length(t)
    if n == 0 or n % 2 != 0:
        drv_fail()
    var buf = ensure_size("", n / 2, 0)
    var i = 0
    while i < n:
        let a = drv_nibble(t[i])
        let b = drv_nibble(t[i + 1])
        if a < 0 or b < 0:
            drv_fail()
        buf = write_int8_le(buf, i / 2, a * 16 + b)
        i = i + 2
    return buf

def drv_hexdigit(v: int) -> string:
    return substring("0123456789abcdef", v & 15, 1)

// A binary string as a bridge hex token.
def drv_hex(s: string) -> string:
    let n = length(s)
    if n == 0:
        return "-"
    var out = ""
    var i = 0
    while i < n:
        let b = read_uint8_le(s, i)
        out = out + drv_hexdigit(b >> 4) + drv_hexdigit(b)
        i = i + 1
    return out

// An unsigned decimal token as an int bit pattern; false when above 2^64-1.
def drv_u64(t: string) -> int, bool:
    let n = length(t)
    if n == 0:
        drv_fail()
    var v = 0
    var ok = true
    var i = 0
    while i < n:
        let d = t[i] - '0'
        if d < 0 or d > 9:
            drv_fail()
        if v > 1844674407370955161 or (v == 1844674407370955161 and d > 5):
            ok = false
        if ok:
            v = v * 10 + d
        i = i + 1
    if not ok:
        return 0, false
    return v, true

// An int bit pattern as an unsigned decimal.
def drv_udec(v: int) -> string:
    if v >= 0:
        return "" + v
    let q = ((v >> 1) & 0x7fffffffffffffff) / 5
    let r = v - q * 10
    return "" + q + r

def drv_split(t: string) -> [string]:
    let out = []
    var start = 0
    var i = 0
    while i <= length(t):
        if i == length(t) or t[i] == ',':
            out.push(substring(t, start, i - start))
            start = i + 1
        i = i + 1
    return out

// An IEEE-754 bit pattern token of exactly digits lowercase hex digits.
def drv_pattern(t: string, digits: int) -> int:
    if length(t) != digits:
        drv_fail()
    var v = 0
    var i = 0
    while i < digits:
        let h = drv_nibble(t[i])
        if h < 0:
            drv_fail()
        v = (v << 4) | h
        i = i + 1
    return v

def drv_pattern_hex(v: int, digits: int) -> string:
    var out = ""
    var k = digits - 1
    while k >= 0:
        out = out + drv_hexdigit(v >> (4 * k))
        k = k - 1
    return out

def drv_float(t: string) -> float:
    let f, ok = string_to_float(t)
    if not ok:
        drv_fail()
    return f

// Status codes of the slot runtime, each named by its spec refusal token.
def drv_refuse(st: int):
    let tokens = ["ok", "past_end", "nonzero_padding", "trailing_data", "non_finite_float", "value_out_of_range", "invalid_value"]
    if st < 1 or st >= length(tokens):
        drv_fail()
    print "refuse " + tokens[st]

def drv_main():
    let args = command_line_arguments()
    if length(args) < 3:
        drv_fail()
    let op = args[0]
    let layout = args[1]
    if layout == "float32" or layout == "float64":
        if length(args) != 3:
            drv_fail()
        var width = 32
        if layout == "float64":
            width = 64
        if op == "decode":
            let st, pattern, _ = p04_ieee_decode(width, drv_unhex(args[2]))
            if st == 0:
                print "ok " + drv_pattern_hex(pattern, width / 4)
            else:
                drv_refuse(st)
        elif op == "encode":
            let st, bytes, bits = p04_ieee_encode(width, drv_pattern(args[2], width / 4))
            if st == 0:
                print "ok " + bits + " " + drv_hex(bytes)
            else:
                drv_refuse(st)
        else:
            drv_fail()
    elif layout == "compressed_float":
        if length(args) != 6:
            drv_fail()
        let mn = drv_float(args[2])
        let mx = drv_float(args[3])
        let res = drv_float(args[4])
        if op == "decode":
            let st, step, bits = p04_compressed_decode(mn, mx, res, drv_unhex(args[5]))
            if st == 0:
                print "ok " + bits + " " + drv_udec(step)
            else:
                drv_refuse(st)
        elif op == "encode":
            let step, fits = drv_u64(args[5])
            if not fits or step < 0:
                print "refuse invalid_value"
            else:
                let st, bytes, bits = p04_compressed_encode(mn, mx, res, step)
                if st == 0:
                    print "ok " + bits + " " + drv_hex(bytes)
                else:
                    drv_refuse(st)
        else:
            drv_fail()
    else:
        drv_fail()

drv_main()
