package schema_runtime
import "core:os"
import "core:fmt"
import "core:unicode/utf8"
run_p06 :: proc() -> Packet_Error {
    op, layout, bound, h := os.args[1], os.args[2], os.args[3], os.args[4]
    if bound!="8" || len(h)%2!=0 { return .Refused }
    nibble :: proc(c:u8)->u8 { if c<='9' {return c-'0'}; return c-'a'+10 }
    raw:=make([]u8,len(h)/2)
    for _,i in raw { raw[i]=nibble(h[2*i])*16+nibble(h[2*i+1]) }
    p:=raw
    if op=="decode" {
        if len(raw)==0 {fmt.println("refuse wire"); return .None}
        if raw[0]&15>8 {fmt.println("refuse length_out_of_range"); return .None}
        if int(raw[0])!=len(raw)-1 {fmt.println("refuse wire"); return .None}
        p=raw[1:]
    }
    if len(p)>8 {fmt.println("refuse length_out_of_range"); return .None}
    if layout=="string" {
        for b in p {if b==0 {fmt.println("refuse interior_null"); return .None}}
        if !utf8.valid_string(string(p)) {fmt.println("refuse invalid_utf8"); return .None}
    }
    fmt.printf("ok %d ",8*(len(p)+1))
    if op=="encode" {fmt.printf("%02x",len(p))}
    for b in p {fmt.printf("%02x",b)}
    fmt.println()
    return .None
}
