package main

import (
	"fmt"
	"io"
	"os"
)

func main() {
	var buf [65536]byte
	var total uint64
	for {
		n, err := os.Stdin.Read(buf[:])
		for _, x := range buf[:n] {
			total += uint64(x) * uint64(x)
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
