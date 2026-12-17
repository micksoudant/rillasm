package main

import (
	"fmt"
	"io"
	"os"
)

func square(x byte) uint32 { return uint32(x) * uint32(x) }

// One block fits a uint32 even when all 65536 bytes are 255.
func energy(b []byte) uint64 {
	var a, c, d, e uint32
	for len(b) >= 8 {
		a += square(b[0]) + square(b[4])
		c += square(b[1]) + square(b[5])
		d += square(b[2]) + square(b[6])
		e += square(b[3]) + square(b[7])
		b = b[8:]
	}
	for _, x := range b {
		a += square(x)
	}
	return uint64(a + c + d + e)
}

func main() {
	var buf [65536]byte
	var total uint64
	for {
		n, err := os.Stdin.Read(buf[:])
		total += energy(buf[:n])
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
