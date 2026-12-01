// p02-int-bits line-bridge driver (tools/line_bridge.py tokens as argv after "--").
// It only parses tokens and formats results; every verdict comes from the slot runtime.
import "slot_p02-int-bits.lobster"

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

// Status codes of the slot runtime, each named by its spec refusal token.
def drv_refuse(st: int):
    let tokens = ["ok", "past_end", "nonzero_padding", "trailing_data", "invalid_value"]
    if st < 1 or st >= length(tokens):
        drv_fail()
    print "refuse " + tokens[st]

def drv_main():
    let args = command_line_arguments()
    if length(args) != 3:
        drv_fail()
    let widths = []
    for(drv_split(args[1])) drv_wt:
        let drv_w, drv_wok = drv_u64(drv_wt)
        if not drv_wok or drv_w < 1 or drv_w > 64:
            drv_fail()
        widths.push(drv_w)
    if args[0] == "decode":
        let drv_raw = drv_unhex(args[2])
        let drv_st, drv_values, _ = p02_decode(widths, drv_raw)
        if drv_st == 0 and length(drv_values) == length(widths):
            var drv_line = "ok"
            for(drv_values) drv_v:
                drv_line = drv_line + " " + drv_udec(drv_v)
            print drv_line
        elif drv_st != 0:
            drv_refuse(drv_st)
        else:
            drv_fail()
    elif args[0] == "encode":
        let drv_vals = []
        var drv_fits = true
        for(drv_split(args[2])) drv_vt:
            let drv_v, drv_vok = drv_u64(drv_vt)
            if not drv_vok:
                drv_fits = false
            drv_vals.push(drv_v)
        if length(drv_vals) != length(widths):
            drv_fail()
        if not drv_fits:
            print "refuse invalid_value"
        else:
            let drv_st, drv_bytes, drv_bits = p02_encode(widths, drv_vals)
            if drv_st == 0:
                print "ok " + drv_bits + " " + drv_hex(drv_bytes)
            else:
                drv_refuse(drv_st)
    else:
        drv_fail()

drv_main()
