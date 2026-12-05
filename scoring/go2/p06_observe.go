// The protected parent compares the observation obtained from the submitted Go runtime.
package main

import (
	"encoding/hex"
	"encoding/json"
	"os"
)

type trialRequest struct {
	Op     string
	Params struct {
		Layout     string
		Capacity   int
		PrefixBits int
		Prefix     int
		SuffixBits int
		Suffix     int
		Count      int
	}
	Input struct{ Bytes string }
}

type trialObservation struct {
	Status string `json:"status"`
	Bytes  string `json:"bytes"`
	Bits   int    `json:"bits"`
	Prefix int    `json:"prefix"`
	Suffix int    `json:"suffix"`
}

func main() {
	f, err := os.Open(os.Getenv("SPRINT_BENCH_REQUEST"))
	if err != nil {
		panic(err)
	}
	defer f.Close()
	var req trialRequest
	if err = json.NewDecoder(f).Decode(&req); err != nil {
		panic(err)
	}
	in, err := hex.DecodeString(req.Input.Bytes)
	if err != nil {
		panic(err)
	}
	reply := struct {
		Ok    bool             `json:"ok"`
		Value trialObservation `json:"value"`
	}{true, trialObserve(req, in)}
	if err = json.NewEncoder(os.Stdout).Encode(reply); err != nil {
		panic(err)
	}
}
