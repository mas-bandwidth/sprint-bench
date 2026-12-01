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
	if strings.contains(line, "\"op\":\"decode\"") {
		hex := find_str(line, "\"bytes\":\"")
		raw := make([]u8, len(hex) / 2)
		for i in 0..<len(raw) { raw[i] = (hexval(hex[2*i]) << 4) | hexval(hex[2*i+1]) }
		v, bits, ref := rt.decode_p03(min, max, raw)
		if ref == .Wire { fmt.println("{\"ok\":false,\"reason\":\"wire\"}"); return }
		fmt.printf("{{\"ok\":true,\"value\":{{\"integer\":\"%d\",\"bits\":%d}}}}\n", v, bits)
	} else {
		val := parse_i128(find_str(line, "\"integer\":\""))
		out: [64]u8
		length, bits, ref := rt.encode_p03(min, max, val, out[:])
		if ref == .Range { fmt.println("{\"ok\":false,\"reason\":\"range\"}"); return }
		fmt.print("{\"ok\":true,\"value\":{\"bytes\":\"")
		for b in out[:length] { fmt.printf("%02x", b) }
		fmt.printf("\",\"bits\":%d}}}}\n", bits)
	}
}
