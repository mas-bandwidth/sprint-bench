// Trusted template driver for the Go2 P02 helpers. Built as package main with the
// rendered shared runtime and the rendered slot template, apart from the
// standalone file (tools/trial_other.py), it answers the token line that ends in
// "template" (tools/line_bridge.py):
//
//	decode WIDTHS HEX KINDS template | encode WIDTHS V1,...,Vn KINDS template
package main

import (
    "encoding/hex"
    "os"
    "strconv"
    "strings"
)

func trialDie() { os.Exit(1) }

func trialSay(s string) {
    _, _ = os.Stdout.WriteString(s + "\n")
    os.Exit(0)
}

func trialUnhex(tok string) []byte {
    if tok == "-" {
        return []byte{}
    }
    b, err := hex.DecodeString(tok)
    if err != nil || len(b) == 0 {
        trialDie()
    }
    return b
}

func trialHexOut(b []byte) string {
    if len(b) == 0 {
        return "-"
    }
    return hex.EncodeToString(b)
}

func main() {
    args := os.Args[1:]
    if len(args) != 5 || args[4] != "template" {
        trialDie()
    }
    var widths []int
    for _, w := range strings.Split(args[1], ",") {
        n, err := strconv.Atoi(w)
        if err != nil {
            trialDie()
        }
        widths = append(widths, n)
    }
    trialTemplate(args[0], strings.Split(args[3], ","), widths, args[2])
}

func trialTemplate(op string, fields []string, widths []int, raw string) {
    if len(fields)!=len(widths) { trialDie() }
    if op == "encode" {
        values:=strings.Split(raw,",")
        if len(values)!=len(fields) { trialDie() }
        total:=0
        for _,w:=range widths { if w>0 && w<=64 { total+=w } }
        writer:=NewBitWriter(make([]byte, ((total+63)/64+1)*8))
        for i,kind:= range fields {
            var err error
            switch kind {
            case "int":
                n,e:=strconv.ParseInt(values[i],10,64); if e!=nil { trialDie() }
                err=p02WriteInt(writer,n,widths[i])
            case "bool":
                b,e:=strconv.ParseBool(values[i]); if e!=nil { trialDie() }; err=p02WriteBool(writer,b)
            case "bits","uint":
                n,e:=strconv.ParseUint(values[i],10,64); if e!=nil { trialDie() }
                if kind=="bits" { err=p02WriteBits(writer,n,widths[i]) } else { err=p02WriteUint(writer,n,widths[i]) }
            default: trialDie()
            }
            if err!=nil {
                if _,ok:=err.(*InvalidValue); ok { trialSay("refuse invalid_value") }
                trialSay("refuse other_error")
            }
        }
        trialSay("ok "+strconv.FormatInt(writer.BitsWritten(),10)+" "+trialHexOut(writer.Finish()))
    }
    r:=NewBitReader(trialUnhex(raw))
    values:=make([]string,0,len(fields))
    for i,kind:=range fields {
        var value string
        var err error
        switch kind {
        case "int":
            var v int64; v,err=p02ReadInt(r,widths[i]); value=strconv.FormatInt(v,10)
        case "bool":
            var v bool; v,err=p02ReadBool(r); value=strconv.FormatBool(v)
        case "bits","uint":
            var v uint64
            if kind=="bits" { v,err=p02ReadBits(r,widths[i]) } else { v,err=p02ReadUint(r,widths[i]) }
            value=strconv.FormatUint(v,10)
        default: trialDie()
        }
        if err!=nil {
            if _,ok:=err.(*Refused); ok { trialSay("refuse refused") }
            trialSay("refuse other_error")
        }
        values=append(values,value)
    }
    if !r.Finish() { trialSay("refuse refused") }
    trialSay("ok "+strconv.FormatInt(r.BitsRead(),10)+" "+strings.Join(values," "))
}
