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
// preserve both the current bit count and any existing packet prefix, and must
// leave no byte of output: Finish returns nothing on the empty writer and the
// caller's buffer holds no bit of the refused field.
package main

import (
	"bytes"
	"encoding/hex"
	"math/bits"
	"os"
	"slices"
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

// trialZero reports whether every byte of buf is zero.
func trialZero(buf []byte) bool {
	for _, b := range buf {
		if b != 0 {
			return false
		}
	}
	return true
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

// trialEnvelope copies the logical field bits into an enclosing packet. The
// suffix starts immediately after the field, including at a non-byte boundary.
func trialEnvelope(field []byte, fieldBits int64, prefix int) []byte {
	if fieldBits < 0 || fieldBits > int64(len(field))*8 {
		trialDie()
	}
	wire := make([]byte, (int64(prefix)+fieldBits+8+7)/8)
	if prefix != 0 {
		wire[0] = 5
	}
	for i := int64(0); i < fieldBits; i++ {
		if field[i/8]&(1<<uint(i%8)) != 0 {
			dst := int64(prefix) + i
			wire[dst/8] |= 1 << uint(dst%8)
		}
	}
	for i := 0; i < 8; i++ {
		if 0x5a&(1<<uint(i)) != 0 {
			dst := int64(prefix+i) + fieldBits
			wire[dst/8] |= 1 << uint(dst%8)
		}
	}
	return wire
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
		emptyBuf := make([]byte, bufSize)
		writer := NewBitWriter(emptyBuf)
		if err := write(writer); err != nil {
			if _, ok := err.(*InvalidValue); !ok {
				trialSay("refuse unexpected_write_error")
			}
			// A refused write produces no output: no bit counted, no byte
			// returned, and no bit left behind in the caller's buffer once the
			// writer is flushed (a helper that writes and then rewinds the
			// cursor is caught here).
			if writer.BitsWritten() != 0 || len(writer.Finish()) != 0 || !trialZero(emptyBuf) {
				trialSay("refuse writer_modified_on_refusal")
			}
			// Repeat on a nonempty writer. Restoring the cursor to zero would
			// pass the empty-writer check but discard an earlier field.
			prefixedBuf := make([]byte, bufSize)
			prefixed := NewBitWriter(prefixedBuf)
			prefixed.PutBits(5, 3)
			before := prefixed.BitsWritten()
			if _, ok := write(prefixed).(*InvalidValue); !ok {
				trialSay("refuse inconsistent_write_error")
			}
			if prefixed.BitsWritten() != before {
				trialSay("refuse writer_modified_on_refusal")
			}
			prefix := prefixed.Finish()
			if len(prefix) != 1 || prefix[0] != 5 || !trialZero(prefixedBuf[1:]) {
				trialSay("refuse writer_modified_on_refusal")
			}
			trialSay("refuse invalid_value")
		}
		bits := writer.BitsWritten()
		out := writer.Finish()
		for _, prefix := range []int{0, 3} {
			packet := NewBitWriter(make([]byte, bufSize))
			if prefix != 0 {
				packet.PutBits(5, prefix)
			}
			if write(packet) != nil || packet.BitsWritten() != int64(prefix)+bits {
				trialSay("refuse writer_field_composition")
			}
			packet.PutBits(0x5a, 8)
			if packet.BitsWritten() != int64(prefix)+bits+8 ||
				!bytes.Equal(packet.Finish(), trialEnvelope(out, bits, prefix)) {
				trialSay("refuse writer_field_composition")
			}
		}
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
		read := func(r *BitReader) ([]uint64, error) {
			if args[1] == "fixed" {
				return p07ReadFixedU16(r, int(lo))
			}
			return p07ReadCountedU16(r, int(lo), int(hi))
		}
		values, err := read(reader)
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
		for _, prefix := range []int{0, 3} {
			packet := NewBitReader(trialEnvelope(data, bits, prefix))
			if prefix != 0 {
				_, _ = packet.GetBits(prefix)
			}
			got, err := read(packet)
			if err != nil || !slices.Equal(got, values) || packet.BitsRead() != int64(prefix)+bits {
				trialSay("refuse reader_field_composition")
			}
			suffix, ok := packet.GetBits(8)
			if !ok || suffix != 0x5a || packet.BitsRead() != int64(prefix)+bits+8 || !packet.Finish() {
				trialSay("refuse reader_field_composition")
			}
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
