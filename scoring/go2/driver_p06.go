// Trial driver for go2 p06-strings-bytes: speaks the token line of
// tools/line_bridge.py over the candidate's p06Decode/p06Encode.
package main

import (
	"encoding/hex"
	"os"
	"strconv"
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
	if len(args) != 4 {
		trialDie()
	}
	var isString bool
	switch args[1] {
	case "string":
		isString = true
	case "bytes":
	default:
		trialDie()
	}
	max, err := strconv.ParseInt(args[2], 10, 32)
	if err != nil || max < 0 {
		trialDie()
	}
	in := trialUnhex(args[3])
	var out []byte
	var bits int
	var reason string
	switch args[0] {
	case "decode":
		out, bits, reason = p06Decode(isString, int(max), in)
	case "encode":
		out, bits, reason = p06Encode(isString, int(max), in)
	default:
		trialDie()
	}
	switch reason {
	case "":
	case "value_out_of_range", "past_end", "trailing_data", "nonzero_padding", "embedded_nul", "invalid_utf8":
		trialSay("refuse " + reason)
	default:
		trialDie()
	}
	if bits < 0 || (args[0] == "encode" && (bits+7)/8 != len(out)) {
		trialDie()
	}
	trialSay("ok " + strconv.Itoa(bits) + " " + trialHexOut(out))
}
