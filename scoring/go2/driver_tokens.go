// Trial driver for the go2 token slots. Speaks the token line over the
// candidate's run. Compiled as driver.go beside runtime/slot_<slot>.go.
package main

import (
	"io"
	"os"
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

func main() {
	tokens := os.Args[1:]
	raw, err := io.ReadAll(io.LimitReader(os.Stdin, 1<<20+1))
	want := strings.Join(tokens, " ")
	if err != nil || len(raw) == 0 || len(raw) > 1<<20 || raw[len(raw)-1] != 10 || string(raw[:len(raw)-1]) != want {
		trialDie()
	}
	reply := run(tokens)
	if !trialASCII(reply) {
		trialDie()
	}
	_, _ = os.Stdout.WriteString(reply)
	_, _ = os.Stdout.Write([]byte{10})
}
