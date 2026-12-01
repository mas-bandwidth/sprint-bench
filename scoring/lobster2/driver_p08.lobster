// p08-packet-structs-unions line-bridge driver (tools/line_bridge.py tokens as argv after "--").
// It only parses tokens and formats results; every verdict comes from the slot runtime.
import "slot_p08-packet-structs-unions.lobster"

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

def drv_join(values: [int]) -> string:
    var text = "" + values[0]
    var i = 1
    while i < length(values):
        text = text + " " + values[i]
        i = i + 1
    return text

def drv_main():
    let args = command_line_arguments()
    let op = args[0]
    let layout = args[1]
    if op == "encode" and layout == "ArmsDisagree" and length(args) == 7:
        var nums: [int] = []
        var i = 0
        var bad = false
        while i < 5:
            let v, ok = drv_dec(args[2 + i])
            if not ok:
                bad = true
            nums.push(v)
            i = i + 1
        if bad:
            print "refuse invalid_value"
            return
        let st, bytes, bits = p08_encode_arms(nums[0], nums[1], nums[2], nums[3], nums[4])
        if st == 0:
            print "ok " + bits + " " + drv_hex(bytes)
        else:
            drv_refuse(st)
    elif op == "decode" and layout == "ArmsDisagree" and length(args) == 3:
        let st, values, bits = p08_decode_arms(drv_unhex(args[2]))
        if st == 0:
            print "ok " + bits + " " + drv_join(values)
        else:
            drv_refuse(st)
    elif op == "encode" and layout == "HoldsUneven" and length(args) == 6:
        var nums: [int] = []
        var i = 0
        var bad = false
        while i < 4:
            let v, ok = drv_dec(args[2 + i])
            if not ok:
                bad = true
            nums.push(v)
            i = i + 1
        if bad:
            print "refuse invalid_value"
            return
        let st, bytes, bits = p08_encode_holds(nums[0], nums[1], nums[2], nums[3])
        if st == 0:
            print "ok " + bits + " " + drv_hex(bytes)
        else:
            drv_refuse(st)
    elif op == "decode" and layout == "HoldsUneven" and length(args) == 3:
        let st, values, bits = p08_decode_holds(drv_unhex(args[2]))
        if st == 0:
            print "ok " + bits + " " + drv_join(values)
        else:
            drv_refuse(st)
    else:
        drv_fail()

drv_main()
