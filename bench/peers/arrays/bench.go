package main

import (
	"fmt"
	"runtime/debug"
	"time"
)

const N = (1 << 20) + 3

var x, y, out [N]uint32
var src, dst [N]uint16
var sink uint32

func verify(n int) {
	for i := 0; i < n; i++ {
		if out[i] != min(x[i], 0x80000007) || dst[i] != src[i]*257+17 {
			panic(i)
		}
	}
}
func main() {
	debug.SetGCPercent(-1)
	for i := range x {
		x[i] = uint32(i)*2654435761 + 83
		y[i] = uint32(i)*2246822519 + 13
		src[i] = uint16(x[i])
	}
	for _, n := range []int{0, 1, 7, 8, 15, 16, 31, 32, 33, 255, 4096, N} {
		var sum uint32
		for i := 0; i < n; i++ {
			sum += x[i] * y[i]
		}
		if dot(x[:n], y[:n]) != sum {
			panic(n)
		}
		clip(out[:n], x[:n], 0x80000007)
		gain(src[:n], dst[:n], 257, 17)
		verify(n)
		if n < 4096 {
			continue
		}
		reps := (1 << 24) / n
		for batch := -1; batch < 7; batch++ {
			var check uint32
			start := time.Now()
			for i := 0; i < reps; i++ {
				check += dot(x[:n], y[:n])
			}
			d := time.Since(start)
			sink = check
			if check != sum*uint32(reps) {
				panic(n)
			}
			start = time.Now()
			for i := 0; i < reps; i++ {
				clip(out[:n], x[:n], 0x80000007)
			}
			c := time.Since(start)
			start = time.Now()
			for i := 0; i < reps; i++ {
				gain(src[:n], dst[:n], 257, 17)
			}
			g := time.Since(start)
			verify(n)
			if batch >= 0 {
				fmt.Println(n, reps, d.Nanoseconds(), c.Nanoseconds(), g.Nanoseconds())
			}
		}
	}
}
