// Trial driver for the go2 p07-packet-arrays template helpers. It is built in
// its own package with the rendered shared runtime and the rendered slot
// template (package main), apart from the standalone file, and answers the
// token line that ends in "template":
//
//	encode|decode fixed|counted MIN MAX PAYLOAD template
//
// encode calls p07WriteFixedU16 or p07WriteCountedU16 on a fresh BitWriter and
// replies "ok BITS HEX" (BitsWritten before Finish); decode calls
// p07ReadFixedU16 or p07ReadCountedU16 on a BitReader over the packet, then the
// shared read-side END (Finish), and replies "ok BITS VALUES" (BitsRead after
// the helper). A write error must be *InvalidValue; a read error must be
// *Refused with Reason value_out_of_range or past_end; any other error is
// passed on as a reply the bridge does not accept. A refused write must
// preserve both the current bit count and any existing packet prefix.
package main

import (
	"encoding/hex"
	"math/bits"
	"os"
	"strconv"
	"strings"
)

func trialDie() { os.Exit(1) }

func trialSay(s string) {
	_, _ = os.Stdout.WriteString(s + "\n")
	os.Exit(0)
}

func trialDecimal(s string) uint64 {
	if s == "" || (s[0] == '0' && len(s) > 1) {
		trialDie()
	}
	v, err := strconv.ParseUint(s, 10, 64)
	if err != nil {
		trialDie()
	}
	return v
}

// trialCheckSpare observes the helper through the BASE reader's public methods.
func trialCheckSpare(reader *BitReader, start, width int64) {
	if reader.BitsRead() != start+width {
		trialSay("refuse wrong_cursor_on_spare_count")
	}
	if _, readable := reader.GetBits(1); readable {
		trialSay("refuse reader_live_after_spare_count")
	}
}

// trialPrefixedReader positions the same packet after a three-bit field.
func trialPrefixedReader(data []byte) *BitReader {
	wire := make([]byte, len(data)+1)
	wire[0] = 5
	for i, b := range data {
		wire[i] |= b << 3
		wire[i+1] = b >> 5
	}
	reader := NewBitReader(wire)
	_, _ = reader.GetBits(3)
	return reader
}

func main() {
	args := os.Args[1:]
	if len(args) != 6 || args[5] != "template" || (args[1] != "fixed" && args[1] != "counted") {
		trialDie()
	}
	lo, hi := trialDecimal(args[2]), trialDecimal(args[3])
	if lo > hi || hi > 1<<20 || (args[1] == "fixed" && lo != hi) {
		trialDie()
	}
	switch args[0] {
	case "encode":
		var values []uint64
		if args[4] != "-" {
			for _, s := range strings.Split(args[4], ",") {
				values = append(values, trialDecimal(s))
			}
		}
		write := func(w *BitWriter) error {
			input := append([]uint64(nil), values...)
			if args[1] == "fixed" {
				return p07WriteFixedU16(w, int(lo), input)
			}
			return p07WriteCountedU16(w, int(lo), int(hi), input)
		}
		bufSize := (len(values)/4 + 3) * 8
		writer := NewBitWriter(make([]byte, bufSize))
		if err := write(writer); err != nil {
			if _, ok := err.(*InvalidValue); !ok {
				trialSay("refuse unexpected_write_error")
			}
			if writer.BitsWritten() != 0 {
				trialSay("refuse writer_modified_on_refusal")
			}
			// Repeat on a nonempty writer. Restoring the cursor to zero would
			// pass the empty-writer check but discard an earlier field.
			prefixed := NewBitWriter(make([]byte, bufSize))
			prefixed.PutBits(5, 3)
			before := prefixed.BitsWritten()
			if _, ok := write(prefixed).(*InvalidValue); !ok {
				trialSay("refuse inconsistent_write_error")
			}
			if prefixed.BitsWritten() != before {
				trialSay("refuse writer_modified_on_refusal")
			}
			prefix := prefixed.Finish()
			if len(prefix) != 1 || prefix[0] != 5 {
				trialSay("refuse writer_modified_on_refusal")
			}
			trialSay("refuse invalid_value")
		}
		bits := writer.BitsWritten()
		out := writer.Finish()
		text := "-"
		if len(out) > 0 {
			text = hex.EncodeToString(out)
		}
		trialSay("ok " + strconv.FormatInt(bits, 10) + " " + text)
	case "decode":
		data := []byte{}
		if args[4] != "-" {
			b, err := hex.DecodeString(args[4])
			if err != nil || strings.ToLower(args[4]) != args[4] {
				trialDie()
			}
			data = b
		}
		reader := NewBitReader(data)
		start := reader.BitsRead()
		var values []uint64
		var err error
		if args[1] == "fixed" {
			values, err = p07ReadFixedU16(reader, int(lo))
		} else {
			values, err = p07ReadCountedU16(reader, int(lo), int(hi))
		}
		if err != nil {
			if r, ok := err.(*Refused); ok && (r.Reason == "value_out_of_range" || r.Reason == "past_end") {
				if args[1] == "counted" && r.Reason == "value_out_of_range" {
					countBits := int64(bits.Len64(hi - lo))
					trialCheckSpare(reader, start, countBits)
					prefixed := trialPrefixedReader(data)
					prefixStart := prefixed.BitsRead()
					_, e := p07ReadCountedU16(prefixed, int(lo), int(hi))
					if repeated, ok := e.(*Refused); !ok || repeated.Reason != r.Reason {
						trialSay("refuse inconsistent_read_error")
					}
					trialCheckSpare(prefixed, prefixStart, countBits)
				}
				trialSay("refuse " + r.Reason)
			}
			trialSay("refuse other_error")
		}
		bits := reader.BitsRead()
		if !reader.Finish() {
			trialSay("refuse end_not_met")
		}
		parts := make([]string, len(values))
		for i, v := range values {
			if v > 0xffff {
				trialSay("refuse element_not_uint16")
			}
			parts[i] = strconv.FormatUint(v, 10)
		}
		text := "-"
		if len(parts) > 0 {
			text = strings.Join(parts, ",")
		}
		trialSay("ok " + strconv.FormatInt(bits, 10) + " " + text)
	}
	trialDie()
}
