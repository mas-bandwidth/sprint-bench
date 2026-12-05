// t01-table-scalars line-bridge driver (tools/line_bridge.py tokens as argv after "--").
// It only parses tokens and formats results; every verdict comes from the slot runtime.
import "slot_t01-table-scalars.lobster"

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
    var out = ""
    var i = 0
    while i < length(s):
        let b = read_uint8_le(s, i)
        out = out + drv_hexdigit(b >> 4) + drv_hexdigit(b)
        i = i + 1
    return out

def drv_int(t: string) -> int, bool:
    var neg = false
    var start = 0
    if length(t) > 0 and t[0] == '-':
        neg = true
        start = 1
    if start >= length(t):
        return 0, false
    var v = 0
    var i = start
    while i < length(t):
        let d = t[i] - '0'
        if d < 0 or d > 9:
            return 0, false
        v = v * 10 + d
        if v < 0:
            return 0, false
        i = i + 1
    if neg:
        v = -v
    if ("" + v) != t:
        return 0, false
    return v, true

def drv_field(t: string, name: string) -> int, bool:
    let prefix = name + "="
    if length(t) <= length(prefix):
        return 0, false
    if substring(t, 0, length(prefix)) != prefix:
        return 0, false
    return drv_int(substring(t, length(prefix), length(t) - length(prefix)))

def drv_reason(st: int) -> string:
    if st == 1:
        return "wire_damaged"
    if st == 2:
        return "kind_mismatch"
    if st == 3:
        return "out_of_range"
    if st == 4:
        return "invalid_value"
    if st == 5:
        return "newer_form"
    if st == 6:
        return "message_form_as_file"
    drv_fail()
    return ""

def drv_main():
    let args = command_line_arguments()
    if args[0] == "encode" and length(args) == 6 and args[1] == "Pilot":
        let a, aok = drv_field(args[2], "alpha")
        let b, bok = drv_field(args[3], "beta")
        let g, gok = drv_field(args[4], "gamma")
        let d, dok = drv_field(args[5], "delta")
        if not aok or not bok or not gok or not dok:
            drv_fail()
        let st, bytes, bits = t01_encode(a, b, g, d)
        if st == 0:
            print "ok " + bits + " " + drv_hex(bytes)
        else:
            print "refuse " + drv_reason(st)
    elif args[0] == "decode-result" and length(args) == 3 and args[1] == "Pilot":
        let st, values, nbits = t01_decode(drv_unhex(args[2]))
        if st == 0:
            var line = "ok " + nbits
            var i = 0
            while i < length(values):
                line = line + " " + values[i]
                i = i + 1
            print line
        else:
            print "refuse " + drv_reason(st)
    elif args[0] == "decode" and length(args) == 3 and args[1] == "Pilot":
        let st, values, _bits = t01_decode(drv_unhex(args[2]))
        if st == 0:
            print "ok alpha=" + values[0] + " beta=" + values[1] + " gamma=" + values[2] + " delta=" + values[3]
        else:
            print "refuse " + drv_reason(st)
    else:
        drv_fail()

drv_main()
