package main

import (
	"bytes"
	"encoding/hex"
	"encoding/json"
	"io"
	"os"
	"strconv"
)

func die() { os.Exit(1) }

func parseValue(dec *json.Decoder) (any, error) {
	tok, err := dec.Token()
	if err != nil {
		return nil, err
	}
	delim, ok := tok.(json.Delim)
	if !ok {
		return tok, nil
	}
	switch delim {
	case '{':
		m := map[string]any{}
		for dec.More() {
			keyTok, err := dec.Token()
			if err != nil {
				return nil, err
			}
			key, ok := keyTok.(string)
			if !ok {
				return nil, io.ErrUnexpectedEOF
			}
			if _, dup := m[key]; dup {
				return nil, io.ErrUnexpectedEOF
			}
			val, err := parseValue(dec)
			if err != nil {
				return nil, err
			}
			m[key] = val
		}
		end, err := dec.Token()
		if err != nil || end != json.Delim('}') {
			return nil, io.ErrUnexpectedEOF
		}
		return m, nil
	case '[':
		var items []any
		for dec.More() {
			val, err := parseValue(dec)
			if err != nil {
				return nil, err
			}
			items = append(items, val)
		}
		end, err := dec.Token()
		if err != nil || end != json.Delim(']') {
			return nil, io.ErrUnexpectedEOF
		}
		return items, nil
	default:
		return nil, io.ErrUnexpectedEOF
	}
}

func obj(v any) (map[string]any, bool) {
	m, ok := v.(map[string]any)
	return m, ok
}

func str(v any) (string, bool) {
	s, ok := v.(string)
	return s, ok
}

func exactKeys(m map[string]any, keys ...string) bool {
	if len(m) != len(keys) {
		return false
	}
	for _, key := range keys {
		if _, ok := m[key]; !ok {
			return false
		}
	}
	return true
}

func parseI64(s string) (int64, bool) {
	if s == "" || s[0] == '+' {
		return 0, false
	}
	body := s
	if s[0] == '-' {
		body = s[1:]
		if body == "" {
			return 0, false
		}
	}
	if len(body) > 1 && body[0] == '0' {
		return 0, false
	}
	n, err := strconv.ParseInt(s, 10, 64)
	if err != nil {
		return 0, false
	}
	return n, true
}

func say(s string) { _, _ = os.Stdout.WriteString(s) }

func sayWire()  { say("{\"ok\":false,\"reason\":\"wire\"}\n") }
func sayRange() { say("{\"ok\":false,\"reason\":\"range\"}\n") }

func sayInt(v int64, bits int) {
	say("{\"ok\":true,\"value\":{\"integer\":\"" + strconv.FormatInt(v, 10) + "\",\"bits\":" + strconv.Itoa(bits) + "}}\n")
}

func sayBytes(b []byte, bits int) {
	say("{\"ok\":true,\"value\":{\"bytes\":\"" + hex.EncodeToString(b) + "\",\"bits\":" + strconv.Itoa(bits) + "}}\n")
}

func main() {
	raw, err := io.ReadAll(io.LimitReader(os.Stdin, 1<<20+1))
	if err != nil || len(raw) == 0 || len(raw) > 1<<20 || raw[len(raw)-1] != '\n' || bytes.Count(raw, []byte("\n")) != 1 {
		die()
	}
	dec := json.NewDecoder(bytes.NewReader(raw[:len(raw)-1]))
	dec.UseNumber()
	top, err := parseValue(dec)
	if err != nil {
		die()
	}
	if _, err = dec.Token(); err != io.EOF {
		die()
	}
	req, ok := obj(top)
	if !ok || !exactKeys(req, "v", "slot", "op", "params", "input") {
		die()
	}
	ver, ok := req["v"].(json.Number)
	if !ok || ver.String() != "1" {
		die()
	}
	slot, ok := str(req["slot"])
	if !ok || slot != "p03-ranged-int" {
		die()
	}
	op, ok := str(req["op"])
	if !ok {
		die()
	}
	params, ok := obj(req["params"])
	if !ok || !exactKeys(params, "min", "max") {
		die()
	}
	minS, ok1 := str(params["min"])
	maxS, ok2 := str(params["max"])
	if !ok1 || !ok2 {
		die()
	}
	lo, ok1 := parseI64(minS)
	hi, ok2 := parseI64(maxS)
	if !ok1 || !ok2 {
		die()
	}
	input, ok := obj(req["input"])
	if !ok {
		die()
	}
	switch op {
	case "decode":
		if !exactKeys(input, "bytes") {
			die()
		}
		hx, ok := str(input["bytes"])
		if !ok {
			die()
		}
		rawBytes, err := hex.DecodeString(hx)
		if err != nil {
			sayWire()
			return
		}
		value, bits, refuse := p03Decode(lo, hi, rawBytes)
		if refuse {
			sayWire()
			return
		}
		sayInt(value, bits)
	case "encode":
		if !exactKeys(input, "integer") {
			die()
		}
		text, ok := str(input["integer"])
		if !ok {
			die()
		}
		value, ok := parseI64(text)
		if !ok {
			sayRange()
			return
		}
		out, bits, refuse := p03Encode(lo, hi, value)
		if refuse {
			sayRange()
			return
		}
		sayBytes(out, bits)
	default:
		die()
	}
}
