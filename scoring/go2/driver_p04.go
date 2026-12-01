// Trial driver for go2 p04-floats-compressed: speaks the token line of
// tools/line_bridge.py over the candidate's p04 functions.
package main

import (
	"encoding/hex"
	"fmt"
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

func trialRefuse(reason string) {
	switch reason {
	case "non_finite_float", "value_out_of_range", "past_end", "trailing_data", "nonzero_padding":
		trialSay("refuse " + reason)
	}
	trialDie()
}

func trialBitsOut(out []byte, bits int) string {
	if bits < 0 || (bits+7)/8 != len(out) {
		trialDie()
	}
	return "ok " + strconv.Itoa(bits) + " " + trialHexOut(out)
}

func trialF32(s string) float32 {
	v, err := strconv.ParseFloat(s, 32)
	if err != nil {
		trialDie()
	}
	return float32(v)
}

func main() {
	args := os.Args[1:]
	if len(args) < 3 {
		trialDie()
	}
	op, layout := args[0], args[1]
	switch layout {
	case "float32", "float64":
		if len(args) != 3 {
			trialDie()
		}
		width := 32
		if layout == "float64" {
			width = 64
		}
		switch op {
		case "decode":
			in := trialUnhex(args[2])
			if width == 32 {
				bits, reason := p04DecodeFloat32(in)
				if reason != "" {
					trialRefuse(reason)
				}
				trialSay(fmt.Sprintf("ok %08x", bits))
			}
			bits, reason := p04DecodeFloat64(in)
			if reason != "" {
				trialRefuse(reason)
			}
			trialSay(fmt.Sprintf("ok %016x", bits))
		case "encode":
			if len(args[2]) != width/4 {
				trialDie()
			}
			raw, err := strconv.ParseUint(args[2], 16, width)
			if err != nil {
				trialDie()
			}
			var out []byte
			var bits int
			var reason string
			if width == 32 {
				out, bits, reason = p04EncodeFloat32(uint32(raw))
			} else {
				out, bits, reason = p04EncodeFloat64(raw)
			}
			if reason != "" {
				trialRefuse(reason)
			}
			trialSay(trialBitsOut(out, bits))
		}
		trialDie()
	case "compressed_float":
		if len(args) != 6 {
			trialDie()
		}
		lo, hi, res := trialF32(args[2]), trialF32(args[3]), trialF32(args[4])
		switch op {
		case "decode":
			integer, bits, reason := p04DecodeCompressed(lo, hi, res, trialUnhex(args[5]))
			if reason != "" {
				trialRefuse(reason)
			}
			if bits < 0 {
				trialDie()
			}
			trialSay("ok " + strconv.Itoa(bits) + " " + strconv.FormatUint(uint64(integer), 10))
		case "encode":
			integer, err := strconv.ParseUint(args[5], 10, 64)
			if err != nil {
				// a step index past 2^64-1 is above any steps
				trialSay("refuse value_out_of_range")
			}
			out, bits, reason := p04EncodeCompressed(lo, hi, res, integer)
			if reason != "" {
				trialRefuse(reason)
			}
			trialSay(trialBitsOut(out, bits))
		}
		trialDie()
	}
	trialDie()
}
