// p06-strings-bytes line-bridge driver (tools/line_bridge.py tokens as argv after "--").
// It only parses tokens and formats results; every verdict comes from the slot runtime.
import "slot_p06-strings-bytes.lobster"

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
    let tokens = ["ok", "past_end", "nonzero_padding", "trailing_data", "value_out_of_range", "invalid_value", "embedded_nul", "invalid_utf8"]
    if st < 1 or st >= length(tokens):
        drv_fail()
    print "refuse " + tokens[st]

def drv_main():
    let args = command_line_arguments()
    if length(args) != 4:
        drv_fail()
    var is_string = false
    if args[1] == "string":
        is_string = true
    elif args[1] != "bytes":
        drv_fail()
    let mx, ok = drv_u64(args[2])
    if not ok or mx < 0:
        drv_fail()
    let data = drv_unhex(args[3])
    if args[0] == "decode":
        let st, payload, bits = p06_decode(is_string, mx, data)
        if st == 0:
            print "ok " + bits + " " + drv_hex(payload)
        else:
            drv_refuse(st)
    elif args[0] == "encode":
        let st, packet, bits = p06_encode(is_string, mx, data)
        if st == 0:
            print "ok " + bits + " " + drv_hex(packet)
        else:
            drv_refuse(st)
    else:
        drv_fail()

drv_main()
