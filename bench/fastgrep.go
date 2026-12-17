package main

import (
	"bytes"
	"fmt"
	"io"
	"os"
)

func hits(b, key []byte) int {
	if len(key) == 0 {
		n := bytes.Count(b, []byte{10})
		if len(b) > 0 && b[len(b)-1] != 10 {
			n++
		}
		return n
	}
	n, k := 0, len(key)-1
	for i := k; i < len(b); i++ {
		delta := bytes.IndexByte(b[i:], key[k])
		if delta < 0 {
			break
		}
		i += delta
		if b[i-k] == key[0] && bytes.Equal(b[i-k:i+1], key) {
			n++
			lf := bytes.IndexByte(b[i:], 10)
			if lf < 0 {
				break
			}
			i += lf + k
		}
	}
	return n
}
func main() {
	key := []byte(os.Args[1])
	b := make([]byte, 131072)
	used, count := 0, 0
	for {
		if used == len(b) {
			b = append(b, make([]byte, used)...)
		}
		n, err := os.Stdin.Read(b[used:])
		if err != nil && err != io.EOF {
			panic(err)
		}
		end := used + n
		if err != io.EOF {
			p := bytes.LastIndexByte(b[used:end], 10)
			if p < 0 {
				used += n
				continue
			}
			end = used + p + 1
		}
		count += hits(b[:end], key)
		if err == io.EOF {
			break
		}
		used = copy(b, b[end:used+n])
	}
	if _, err := fmt.Println(count); err != nil {
		panic(err)
	}
	if count == 0 {
		os.Exit(1)
	}
}
