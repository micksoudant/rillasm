package main

import (
	"encoding/binary"
	"fmt"
	"io"
	"math/bits"
	"os"
)

func main() {
	var buf [65536]byte
	var total uint64
	for {
		n, err := os.Stdin.Read(buf[:])
		i := 0
		for ; i+8 <= n; i += 8 {
			word := binary.LittleEndian.Uint64(buf[i : i+8])
			total += uint64(bits.OnesCount64(word & 0x8080808080808080))
		}
		for _, x := range buf[i:n] {
			total += uint64(x >> 7)
		}
		if err == io.EOF {
			break
		}
		if err != nil {
			os.Exit(1)
		}
	}
	if _, err := fmt.Println(total); err != nil {
		os.Exit(1)
	}
}
