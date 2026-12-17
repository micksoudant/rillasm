One declaration/line. No calls/state. Unsigned `min(x,k) max(x,k)`. Tight→loose:
`* / %`, `+ -`, `<< >>`, `&`, `^`, `|`, comparison (0/1), `?:`. `(x&k)>0?x:0`
`./rill header f.rk -o f.h` + `./rill obj f.rk -o f.o`. C11 `rill_NAME`(ordered arguments, uint64_t count). Disjoint arrays. Small fixed counts use `header --inline` alone with `-O2 -ffp-contract=off` and no fast math.
Clang: `obj --target wasm32`. With wasm-ld: `wasm f.rk -o f.wasm` exports kernels, memory, __heap_base.
