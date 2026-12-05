// p07-packet-arrays line-bridge driver (tools/line_bridge.py tokens as argv after "--").
// It only parses tokens and formats results; every verdict comes from the slot runtime.
import "slot_p07-packet-arrays.lobster"

def drv_fail():
    set_exit_code(1)
    return from program

def drv_nibble(c: int) -> int:
    if c >= '0' and c <= '9':
        return c - '0'
    if c >= 'a' and c <= 'f':
        return c - 'a' + 10
    return -1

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

// A decimal token as an int. A leading "-" is taken, so a negative element reaches the
// slot's own range check; only a token no 64-bit int can hold is not a number here.
def drv_dec(t: string) -> int, bool:
    let n = length(t)
    var i = 0
    if n > 0 and t[0] == '-':
        i = 1
    if i == n:
        return 0, false
    var v = 0
    while i < n:
        let d = t[i] - '0'
        if d < 0 or d > 9:
            return 0, false
        v = v * 10 + d
        if v < 0:
            return 0, false
        i = i + 1
    if t[0] == '-':
        v = 0 - v
    if ("" + v) != t:
        return 0, false
    return v, true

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

def drv_refuse(st: int):
    let tokens = ["ok", "past_end", "nonzero_padding", "trailing_data", "value_out_of_range", "invalid_value"]
    if st < 1 or st >= length(tokens):
        drv_fail()
    print "refuse " + tokens[st]

def drv_main():
    let args = command_line_arguments()
    if length(args) != 5:
        drv_fail()
    var counted = false
    if args[1] == "counted":
        counted = true
    elif args[1] != "fixed":
        drv_fail()
    let mn, mn_ok = drv_dec(args[2])
    let mx, mx_ok = drv_dec(args[3])
    if not mn_ok or not mx_ok or mn < 0 or mx < 0:
        drv_fail()
    if args[0] == "encode":
        var values: [int] = []
        var bad = false
        if args[4] != "-":
            for(drv_split(args[4])) drv_t:
                let drv_v, drv_ok = drv_dec(drv_t)
                if not drv_ok:
                    bad = true
                values.push(drv_v)
        if bad:
            print "refuse invalid_value"
            return
        let st, bytes, bits = p07_encode(counted, mn, mx, values)
        if st == 0:
            print "ok " + bits + " " + drv_hex(bytes)
        else:
            drv_refuse(st)
    elif args[0] == "decode":
        let st, values, bits = p07_decode(counted, mn, mx, drv_unhex(args[4]))
        if st == 0:
            var text = "-"
            if length(values) > 0:
                text = "" + values[0]
                var i = 1
                while i < length(values):
                    text = text + "," + values[i]
                    i = i + 1
            print "ok " + bits + " " + text
        else:
            drv_refuse(st)
    else:
        drv_fail()

drv_main()
