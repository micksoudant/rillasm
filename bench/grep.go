package main

import (
	"bufio"
	"bytes"
	"fmt"
	"io"
	"os"
)

func main() {
	r := bufio.NewReaderSize(os.Stdin, 131072)
	needle := []byte(os.Args[1])
	count := 0
	var tail []byte
	for {
		b, err := r.ReadSlice('\n')
		if err == bufio.ErrBufferFull {
			tail = append(tail, b...)
			continue
		}
		if err != nil && err != io.EOF {
			panic(err)
		}
		if len(tail) > 0 {
			b = append(tail, b...)
			tail = tail[:0]
		}
		if len(b) > 0 && bytes.Contains(b, needle) {
			count++
		}
		if err == io.EOF {
			break
		}
	}
	if _, err := fmt.Println(count); err != nil {
		panic(err)
	}
	if count == 0 {
		os.Exit(1)
	}
}
