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
			i := 0
			for ; i+4 <= n; i += 4 {
				q := buf[i : i+4]
				q[0], q[1], q[2], q[3] = table[q[0]], table[q[1]], table[q[2]], table[q[3]]
			}
			for ; i < n; i++ {
				buf[i] = table[buf[i]]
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
