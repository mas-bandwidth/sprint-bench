// p05-int128-fixed line-bridge driver (tools/line_bridge.py tokens as argv after "--").
// It only parses tokens and formats results; every verdict comes from the slot runtime.
import "slot_p05-int128-fixed.lobster"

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

def drv_int(t: string) -> int, bool:
    let n = length(t)
    if n == 0:
        return 0, false
    var v = 0
    var i = 0
    while i < n:
        let d = t[i] - '0'
        if d < 0 or d > 9:
            return 0, false
        v = v * 10 + d
        if v < 0:
            return 0, false
        i = i + 1
    if ("" + v) != t:
        return 0, false
    return v, true

def drv_refuse(st: int):
    let tokens = ["ok", "past_end", "nonzero_padding", "trailing_data", "value_out_of_range", "invalid_value"]
    if st < 1 or st >= length(tokens):
        drv_fail()
    print "refuse " + tokens[st]

def drv_main():
    let args = command_line_arguments()
    let op = args[0]
    let layout = args[1]
    if layout == "uint128" and length(args) == 3:
        if op == "encode":
            let st, bytes, bits = p05_encode_uint128(args[2])
            if st == 0:
                print "ok " + bits + " " + drv_hex(bytes)
            else:
                drv_refuse(st)
        elif op == "decode":
            let st, value, bits = p05_decode_uint128(drv_unhex(args[2]))
            if st == 0:
                print "ok " + bits + " " + value
            else:
                drv_refuse(st)
        else:
            drv_fail()
    elif layout == "int128" and length(args) == 5:
        if op == "encode":
            let st, bytes, bits = p05_encode_int128(args[2], args[3], args[4])
            if st == 0:
                print "ok " + bits + " " + drv_hex(bytes)
            else:
                drv_refuse(st)
        elif op == "decode":
            let st, value, bits = p05_decode_int128(args[2], args[3], drv_unhex(args[4]))
            if st == 0:
                print "ok " + bits + " " + value
            else:
                drv_refuse(st)
        else:
            drv_fail()
    elif (layout == "fixed" or layout == "ufixed") and length(args) == 7:
        let ib, ib_ok = drv_int(args[2])
        let fb, fb_ok = drv_int(args[3])
        if not ib_ok or not fb_ok:
            drv_fail()
        if op == "encode":
            var st = 0
            var bytes = ""
            var bits = 0
            if layout == "fixed":
                st, bytes, bits = p05_encode_fixed(ib, fb, args[4], args[5], args[6])
            else:
                st, bytes, bits = p05_encode_ufixed(ib, fb, args[4], args[5], args[6])
            if st == 0:
                print "ok " + bits + " " + drv_hex(bytes)
            else:
                drv_refuse(st)
        elif op == "decode":
            var st = 0
            var value = ""
            var bits = 0
            if layout == "fixed":
                st, value, bits = p05_decode_fixed(ib, fb, args[4], args[5], drv_unhex(args[6]))
            else:
                st, value, bits = p05_decode_ufixed(ib, fb, args[4], args[5], drv_unhex(args[6]))
            if st == 0:
                print "ok " + bits + " " + value
            else:
                drv_refuse(st)
        else:
            drv_fail()
    else:
        drv_fail()

drv_main()
