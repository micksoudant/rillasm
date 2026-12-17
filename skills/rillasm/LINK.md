For hosts, one declaration per line. Unsigned comparisons yield 0/1. `x>k?x-k:0`, `min(x,k)`. No calls or state.
`./rill header f.rk -o f.h` and `./rill obj f.rk -o f.o`. Link with C. `rill_NAME` takes arguments in order then uint64_t count. Use disjoint arrays.
`obj --target wasm32` for Wasm linking. `wasm f.rk -o f.wasm` exports kernels, memory and __heap_base. Wasm needs Clang, linking needs wasm-ld.
