// Trial driver for go2 p07-packet-arrays. Speaks the token line over the
// candidate's run. Compiled as driver.go beside runtime/slot_p07-packet-arrays.go.
//
// The card gives every refused packet exactly one of past_end, trailing_data
// and nonzero_padding, decided by the bounds, the count code and the packet's
// length. The line bridge folds the three into one ledger reason, so which of
// them was returned is checked here: another of the three is passed on as a
// token the bridge does not know, which fails the case.
package main

import (
	"io"
	"math/bits"
	"os"
	"strconv"
	"strings"
)

func trialDie() { os.Exit(1) }

func trialASCII(s string) bool {
	for i := 0; i < len(s); i++ {
		if s[i] < 0x20 || s[i] >= 0x80 {
			return false
		}
	}
	return true
}

func trialNibble(c byte) (byte, bool) {
	switch {
	case c >= '0' && c <= '9':
		return c - '0', true
	case c >= 'a' && c <= 'f':
		return c - 'a' + 10, true
	}
	return 0, false
}

// trialEndToken is the packet-end token the card assigns to a decode request,
// or "" when the request is none of its business: not a decode, a count code
// above the span (the ledger names that refusal), or a well-formed packet.
func trialEndToken(tokens []string) string {
	if len(tokens) != 5 || tokens[0] != "decode" || (tokens[1] != "fixed" && tokens[1] != "counted") {
		return ""
	}
	lo, err := strconv.ParseUint(tokens[2], 10, 32)
	if err != nil {
		return ""
	}
	hi, err := strconv.ParseUint(tokens[3], 10, 32)
	if err != nil || lo > hi {
		return ""
	}
	var data []byte
	if text := tokens[4]; text != "-" {
		if len(text)%2 != 0 {
			return ""
		}
		for i := 0; i < len(text); i += 2 {
			a, ok1 := trialNibble(text[i])
			b, ok2 := trialNibble(text[i+1])
			if !ok1 || !ok2 {
				return ""
			}
			data = append(data, a<<4|b)
		}
	}
	total := uint64(len(data)) * 8
	count, used := lo, uint64(0)
	if tokens[1] == "counted" {
		width := uint64(bits.Len64(hi - lo))
		if width > total {
			return "past_end"
		}
		var window uint64
		for i := 0; i < len(data) && i < 8; i++ {
			window |= uint64(data[i]) << (8 * i)
		}
		code := window & (uint64(1)<<width - 1)
		if code > hi-lo {
			return ""
		}
		count, used = lo+code, width
	}
	used += 16 * count
	if total < used {
		return "past_end"
	}
	if total-used >= 8 {
		return "trailing_data"
	}
	if used%8 != 0 && data[used/8]>>(used%8) != 0 {
		return "nonzero_padding"
	}
	return ""
}

func main() {
	tokens := os.Args[1:]
	raw, err := io.ReadAll(io.LimitReader(os.Stdin, 1<<20+1))
	want := strings.Join(tokens, " ")
	if err != nil || len(raw) == 0 || len(raw) > 1<<20 || raw[len(raw)-1] != 10 || string(raw[:len(raw)-1]) != want {
		trialDie()
	}
	end := trialEndToken(tokens) // from the driver's own copy of the tokens, before the call
	reply := run(append([]string(nil), tokens...))
	if !trialASCII(reply) {
		trialDie()
	}
	switch reply {
	case "refuse past_end", "refuse trailing_data", "refuse nonzero_padding":
		if end != "" && reply != "refuse "+end {
			reply = "refuse wrong_refusal_token"
		}
	}
	_, _ = os.Stdout.WriteString(reply)
	_, _ = os.Stdout.Write([]byte{10})
}
