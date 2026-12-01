// p01-const-enum-flags line-bridge driver (tools/line_bridge.py tokens as argv after "--").
// It only parses tokens and formats results; every verdict comes from the slot runtime.
import "slot_p01-const-enum-flags.lobster"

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

def drv_dec(t: string) -> int, bool:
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
        i = i + 1
    if v < 0 or ("" + v) != t:
        return 0, false
    return v, true

def drv_main():
    let args = command_line_arguments()
    if args[0] == "encode" and length(args) == 4 and args[1] == "Sample":
        let st_v, st_ok = drv_dec(args[2])
        let mk_v, mk_ok = drv_dec(args[3])
        if not st_ok or not mk_ok:
            print "refuse invalid_value"
            return
        let drv_st, drv_bytes, drv_bits = p01_encode(st_v, mk_v)
        if drv_st == 0:
            print "ok " + drv_bits + " " + drv_hex(drv_bytes)
        elif drv_st == 2:
            print "refuse invalid_value"
        else:
            drv_fail()
    elif args[0] == "decode" and length(args) == 3 and args[1] == "Sample":
        let drv_st, drv_state, drv_mask = p01_decode(drv_unhex(args[2]))
        if drv_st == 0:
            print "ok 13 " + drv_state + " " + drv_mask
        elif drv_st == 1:
            print "refuse wire"
        else:
            drv_fail()
    else:
        drv_fail()

drv_main()
