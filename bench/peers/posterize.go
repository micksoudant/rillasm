package main

import (
	"io"
	"os"
)

func main() {
	var buf [65536]byte
	for {
		n, err := os.Stdin.Read(buf[:])
		if n > 0 {
			for i, b := range buf[:n] {
				buf[i] = (b >> 6) * 85
			}
			if _, e := os.Stdout.Write(buf[:n]); e != nil {
				os.Exit(1)
			}
		}
		if err == io.EOF {
			return
		}
		if err != nil {
			os.Exit(1)
		}
	}
}
