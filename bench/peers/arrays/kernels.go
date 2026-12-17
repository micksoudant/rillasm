package main

//go:noinline
func dot(x, y []uint32) uint32 {
	var sum uint32
	y = y[:len(x)]
	for i, v := range x {
		sum += v * y[i]
	}
	return sum
}

//go:noinline
func clip(o, x []uint32, k uint32) {
	o = o[:len(x)]
	for i, v := range x {
		o[i] = min(k, v)
	}
}

//go:noinline
func gain(x, o []uint16, m, b uint16) {
	o = o[:len(x)]
	for i, v := range x {
		o[i] = v*m + b
	}
}
