package main

import (
	"bytes"
	"fmt"
	"io"
	"os"
)

func main() {
	b := make([]byte, 65536)
	var lines uint64
	for {
		n, err := os.Stdin.Read(b)
		lines += uint64(bytes.Count(b[:n], []byte{'\n'}))
		if err == io.EOF {
			break
		}
		if err != nil {
			panic(err)
		}
	}
	if _, err := fmt.Println(lines); err != nil {
		panic(err)
	}
}
