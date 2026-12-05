package main

import "encoding/hex"

func trialObserve(req trialRequest, in []byte) trialObservation {
	var data []byte
	var bits int
	var reason string
	switch req.Op {
	case "inspect-encode":
		data, bits, reason = p06Encode(req.Params.Layout == "string", req.Params.Capacity, in)
	case "inspect-decode":
		data, bits, reason = p06Decode(req.Params.Layout == "string", req.Params.Capacity, in)
	default:
		panic("unexpected operation")
	}
	if reason != "" {
		return trialObservation{Status: reason}
	}
	return trialObservation{Bytes: hex.EncodeToString(data), Bits: bits}
}
