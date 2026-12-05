package main

import "core:fmt"
import "core:os"
import "core:strings"
import rt "../runtime"

find_str :: proc(s, key: string) -> string {
	i := strings.index(s, key)
	if i < 0 do return ""
	rest := s[i + len(key):]
	j := strings.index(rest, "\"")
	if j < 0 do return ""
	return rest[:j]
}

parse_i128 :: proc(s: string) -> i128 {
	neg := false
	v: i128 = 0
	for c, idx in s {
		if idx == 0 && c == '-' { neg = true; continue }
		v = v * 10 + i128(c - '0')
	}
	return -v if neg else v
}

hexval :: proc(c: u8) -> u8 {
	switch c {
	case '0'..='9': return c - '0'
	case 'a'..='f': return c - 'a' + 10
	case 'A'..='F': return c - 'A' + 10
	}
	return 0
}

// The refusal a cursor procedure returned, by its own name: a swapped refusal is not the expected one.
refused :: proc(ref: rt.Refusal) {
	fmt.println("{\"ok\":false,\"reason\":\"range\"}" if ref == .Range else "{\"ok\":false,\"reason\":\"wire\"}")
}

// A request names one field (min, max) as a whole packet, or, with lead_min and
// lead_max, a packet of two fields: the lead field, then the field. The second
// form drives read_ranged and write_ranged at the cursor; cap sizes encode's out.
main :: proc() {
	buf: [65536]u8
	total := 0
	for {
		n, err := os.read(os.stdin, buf[total:])
		if n == 0 || err != nil do break
		total += n
	}
	line := strings.trim_space(string(buf[:total]))
	min := parse_i128(find_str(line, "\"min\":\""))
	max := parse_i128(find_str(line, "\"max\":\""))
	two := strings.contains(line, "\"lead_min\":\"")
	lead_min := parse_i128(find_str(line, "\"lead_min\":\""))
	lead_max := parse_i128(find_str(line, "\"lead_max\":\""))
	if strings.contains(line, "\"op\":\"decode\"") {
		hex := find_str(line, "\"bytes\":\"")
		raw := make([]u8, len(hex) / 2)
		for i in 0..<len(raw) { raw[i] = (hexval(hex[2*i]) << 4) | hexval(hex[2*i+1]) }
		if two {
			// Read_Stream wants at least 8 readable bytes past num_bytes.
			padded := make([]u8, len(raw) + 8)
			copy(padded, raw)
			r := rt.Read_Stream{data = padded, num_bytes = len(raw)}
			lead, ref1 := rt.read_ranged(&r, lead_min, lead_max)
			if ref1 != .None do r.failed = true
			v, ref2 := rt.read_ranged(&r, min, max)
			if ref1 != .None && ref2 == .None {
				// A read on a failed stream must refuse, whatever its range.
				fmt.println("{\"ok\":false,\"reason\":\"read after a refused read was accepted\"}")
				return
			}
			if ref1 != .None { refused(ref1); return }
			if ref2 != .None { refused(ref2); return }
			bits := r.bits_read
			if rt.stream_end(&r) != .None { fmt.println("{\"ok\":false,\"reason\":\"wire\"}"); return }
			fmt.printf("{{\"ok\":true,\"value\":{{\"lead\":\"%d\",\"integer\":\"%d\",\"bits\":%d}}}}\n", lead, v, bits)
			return
		}
		v, bits, ref := rt.decode_p03(min, max, raw)
		if ref == .Wire { fmt.println("{\"ok\":false,\"reason\":\"wire\"}"); return }
		fmt.printf("{{\"ok\":true,\"value\":{{\"integer\":\"%d\",\"bits\":%d}}}}\n", v, bits)
	} else {
		val := parse_i128(find_str(line, "\"integer\":\""))
		out: [64]u8
		if two {
			lead := parse_i128(find_str(line, "\"lead\":\""))
			w := rt.write_stream_init(out[:])
			before := 0
			ref := rt.write_ranged(&w, lead_min, lead_max, lead)
			if ref == .None {
				before = w.bits_written
				ref = rt.write_ranged(&w, min, max, val)
			}
			if ref != .None {
				if w.bits_written != before {
					// A refused write must leave the stream as it was.
					fmt.println("{\"ok\":false,\"reason\":\"a refused write wrote bits\"}")
					return
				}
				refused(ref)
				return
			}
			rt.flush_writer(&w)
			fmt.print("{\"ok\":true,\"value\":{\"bytes\":\"")
			for b in out[:rt.bytes_written(&w)] { fmt.printf("%02x", b) }
			fmt.printf("\",\"bits\":%d}}}}\n", w.bits_written)
			return
		}
		capacity := len(out)
		if strings.contains(line, "\"cap\":\"") do capacity = int(parse_i128(find_str(line, "\"cap\":\"")))
		length, bits, ref := rt.encode_p03(min, max, val, out[:capacity])
		if ref == .Range { fmt.println("{\"ok\":false,\"reason\":\"range\"}"); return }
		fmt.print("{\"ok\":true,\"value\":{\"bytes\":\"")
		for b in out[:length] { fmt.printf("%02x", b) }
		fmt.printf("\",\"bits\":%d}}}}\n", bits)
	}
}
