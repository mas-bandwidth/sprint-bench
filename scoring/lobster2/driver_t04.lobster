// t04-table-strings-bytes line-bridge driver (tools/line_bridge.py tokens as argv after "--").
// It only parses tokens and formats results; every verdict comes from the slot runtime
// (a malformed token line ends the case with a nonzero exit, never with a refusal).
// Status names: encode 1 invalid_value; decode 1 wire_damaged, 2 out_of_range, 3 length_over_bound, 4 message_form_as_file, 5 newer_form, 6 kind_mismatch.
import "slot_t04-table-strings-bytes.lobster"

def drv_fail():
    set_exit_code(1)
    return from program

def drv_nibble(c: int) -> int:
    if c >= '0' and c <= '9':
        return c - '0'
    if c >= 'a' and c <= 'f':
        return c - 'a' + 10
    return -1

def drv_unhex(t: string) -> string, bool:
    if t == "-":
        return "", true
    let n = length(t)
    if n % 2 != 0:
        return "", false
    var buf = ensure_size("", n / 2, 0)
    var i = 0
    while i < n:
        let a = drv_nibble(t[i])
        let b = drv_nibble(t[i + 1])
        if a < 0 or b < 0:
            return "", false
        buf = write_int8_le(buf, i / 2, a * 16 + b)
        i = i + 2
    return buf, true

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

def drv_main():
    let args = command_line_arguments()
    if args[0] == "encode" and length(args) == 5 and args[1] == "Note":
        if length(args[2]) < 8 or substring(args[2], 0, 8) != "title=s:":
            drv_fail()
        if length(args[3]) < 10 or substring(args[3], 0, 10) != "payload=b:":
            drv_fail()
        if length(args[4]) < 4 or substring(args[4], 0, 4) != "seq=":
            drv_fail()
        let title, tok1 = drv_unhex(substring(args[2], 8, length(args[2]) - 8))
        let payload, tok2 = drv_unhex(substring(args[3], 10, length(args[3]) - 10))
        let seq, tok3 = drv_int(substring(args[4], 4, length(args[4]) - 4))
        if not tok1 or not tok2 or not tok3:
            drv_fail()
        let st, bytes, bits = t04_encode(title, payload, seq)
        if st == 0:
            print "ok " + bits + " " + drv_hex(bytes)
        elif st == 1:
            print "refuse invalid_value"
        else:
            drv_fail()
    elif args[0] == "decode" and length(args) == 3 and args[1] == "Note":
        let raw, ok = drv_unhex(args[2])
        if not ok and args[2] != "-":
            drv_fail()
        let st, title, payload, seq, bits = t04_decode(raw)
        if st == 0:
            print "ok title=s:" + drv_hex(title) + " payload=b:" + drv_hex(payload) + " seq=" + seq + " " + bits
        elif st == 1:
            print "refuse wire_damaged"
        elif st == 2:
            print "refuse out_of_range"
        elif st == 3:
            print "refuse length_over_bound"
        elif st == 4:
            print "refuse message_form_as_file"
        elif st == 5:
            print "refuse newer_form"
        elif st == 6:
            print "refuse kind_mismatch"
        else:
            drv_fail()
    else:
        drv_fail()

drv_main()
