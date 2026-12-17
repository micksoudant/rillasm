package main

import (
	"encoding/binary"
	"io"
	"os"
)

func main() {
	var buf [65536]byte
	for {
		n, err := os.Stdin.Read(buf[:])
		if n > 0 {
			i := 0
			for ; i+8 <= n; i += 8 {
				v := binary.LittleEndian.Uint64(buf[i : i+8])
				binary.LittleEndian.PutUint64(buf[i:i+8], ((v>>6)&0x0303030303030303)*85)
			}
			for ; i < n; i++ {
				buf[i] = (buf[i] >> 6) * 85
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
