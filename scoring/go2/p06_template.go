package main

import "encoding/hex"

func trialObserve(q trialRequest, in []byte) trialObservation {
	p := q.Params
	stringField := p.Layout == "string"
	if q.Op == "inspect-encode" {
		// The storage starts nonzero to expose failure to initialize padding.
		buf := make([]byte, ((len(in)+15+7)/8)*8)
		for i := range buf {
			buf[i] = 255
		}
		w := NewBitWriter(buf)
		if p.PrefixBits > 0 {
			w.PutBits(uint64(p.Prefix), p.PrefixBits)
		}
		if p.Layout == "raw" {
			p06WriteBytes(w, in)
		} else if err := p06Write(w, stringField, p.Capacity, in); err != nil {
			e, ok := err.(*InvalidValue)
			if !ok || e == nil {
				return trialObservation{Status: "wrong_error_type"}
			}
			return trialObservation{Status: e.Reason}
		}
		if p.SuffixBits > 0 {
			w.PutBits(uint64(p.Suffix), p.SuffixBits)
		}
		bits := int(w.BitsWritten())
		return trialObservation{Bytes: hex.EncodeToString(w.Finish()), Bits: bits}
	}
	if q.Op != "inspect-decode" {
		panic("unexpected operation")
	}
	r := NewBitReader(in)
	var prefix, suffix uint32
	if p.PrefixBits > 0 {
		v, ok := r.GetBits(p.PrefixBits)
		if !ok {
			return trialObservation{Status: "prefix_short"}
		}
		prefix = v
	}
	var result []byte
	var err error
	if p.Layout == "raw" {
		result, err = p06ReadBytes(r, p.Count)
	} else {
		result, err = p06Read(r, stringField, p.Capacity)
	}
	if err != nil {
		e, ok := err.(*Refused)
		if !ok || e == nil {
			return trialObservation{Status: "wrong_error_type"}
		}
		return trialObservation{Status: e.Reason}
	}
	if p.SuffixBits > 0 {
		v, ok := r.GetBits(p.SuffixBits)
		if !ok {
			return trialObservation{Status: "suffix_short"}
		}
		suffix = v
	}
	bits := int(r.BitsRead())
	if !r.Finish() {
		return trialObservation{Status: "packet_end"}
	}
	return trialObservation{Bytes: hex.EncodeToString(result), Bits: bits, Prefix: int(prefix), Suffix: int(suffix)}
}
