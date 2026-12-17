package main

import (
	"io"
	"os"
)

func main() {
	var table [256]byte
	for i := range table {
		b := byte(i)
		switch v := (b - 65) & 223; {
		case v < 13:
			b += 13
		case v < 26:
			b -= 13
		}
		table[i] = b
	}
	var buf [65536]byte
	for {
		n, err := os.Stdin.Read(buf[:])
		if n > 0 {
			for i, b := range buf[:n] {
				buf[i] = table[b]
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
