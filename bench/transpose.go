package main

import (
	"fmt"
	"io"
	"os"
)

func main() {
	b, err := io.ReadAll(os.Stdin)
	if err != nil {
		panic(err)
	}
	if string(b[:2]) != "P6" {
		panic("expected P6")
	}
	i := 2
	number := func() int {
		for b[i] <= 32 || b[i] == '#' {
			if b[i] == '#' {
				for b[i] != 10 {
					i++
				}
			}
			i++
		}
		start := i
		n := 0
		for b[i] >= '0' && b[i] <= '9' {
			if n > 10000000 {
				panic("dimension too large")
			}
			n = n*10 + int(b[i]-48)
			i++
		}
		if start == i {
			panic("number")
		}
		return n
	}
	w, h := number(), number()
	if w == 0 || h == 0 || number() != 255 || b[i] > 32 {
		panic("expected RGB8")
	}
	s := b[i+1:]
	if len(s) != w*h*3 {
		panic("bad length")
	}
	d := make([]byte, len(s))
	for by := 0; by < h; by += 32 {
		for bx := 0; bx < w; bx += 32 {
			for y := by; y < min(h, by+32); y++ {
				for x := bx; x < min(w, bx+32); x++ {
					a, o := (y*w+x)*3, (x*h+y)*3
					copy(d[o:o+3], s[a:a+3])
				}
			}
		}
	}
	if _, err := fmt.Printf("P6\n%d %d\n255\n", h, w); err != nil {
		panic(err)
	}
	if _, err := os.Stdout.Write(d); err != nil {
		panic(err)
	}
}
