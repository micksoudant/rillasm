# RillASM 1.0 target matrix

The [0.5.0 baseline](https://github.com/micksoudant/rillasm/blob/232c2d033b4c306397c104fb70a486a2688eff36/bench/surface/conformance.json) ran on a Linux x86-64 host with Python 3.14.10. The 0.9.0 candidate and [1.0.0](https://github.com/micksoudant/rillasm/blob/v1.0.0/bench/stable/conformance.json) reproduced its fixture hashes, compiler flags and outcomes. A target row covers 18 cases from 17 programs, plus a separate [C caller](../tools/conformance.py). Input and output digests and compiler flags are in the log. The 18 cases exercise every non-graphical application, including both image and weather migrations. The caller checks arithmetic with wrap, a sentinel after the output, non-vector-aligned starts, every length from 0 to 257 and a little-endian wire read at byte offset 1.

| OS and CPU | Route | Evidence |
|---|---|---|
| Linux x86-64 | x86-64 and portable, GCC 16.2.1 | Both 18/18 native, both C callers passed |
| Linux AArch64 | aarch64, ARMv8-A, GCC 16.2.0, static glibc | 18/18 and C caller passed under QEMU user 11.1.4 |
| macOS arm64 | portable C through Zig 0.17.1 | All cases and caller cross-linked as Mach-O executables, execution unverified |
| Other OS and CPU pairs | No supported route established | Untested |

Both executed Linux targets reported little endian. There are no ARM performance measurements. The x86 host selects its own baseline by default. On Linux AArch64 the compiler selects the aarch64 target with host GCC. A native ARM compiler host still needs validation. Cross compilation from x86 uses aarch64-linux-gnu-gcc and its matching sysroot with static libraries. For cross execution put qemu-aarch64-static or qemu-aarch64 on PATH. The portable target always uses host GCC without x86 intrinsics. No switch makes a host binary portable across architectures.

Optional dispatch, AVX2, direct assembly and tuning are x86-64 features. GCC handles portable functions, imported kernels and AArch64. Native tuning is host-specific. SDL3 graphics require development libraries and have been tested on Linux x86-64 separately from this matrix. No cross SDL support. The macOS row is a feasibility check of the C backend and has no dedicated CLI target.

## Run

Install Python 3.10+, GCC, GNU binutils, file, GNU coreutils, grep, Netpbm, libjpeg-turbo and LZ4 on Linux x86-64. For the entire matrix add the cross compiler, QEMU user and Zig. The harness fails if a requested tool is absent. Omit macos-arm64 or aarch64 to run a narrower check.

```sh
python3 -B tools/conformance.py x86-64 portable aarch64 macos-arm64 > matrix.json
printf 'a\nb\n' | ./rill run examples/lines.rill --target aarch64
./rill asm examples/kernels.rill --target aarch64 -o kernels.s
./rill header examples/kernels.rill -o kernels.h
```

The C ABI is the target's standard C calling convention (System V AMD64 or AAPCS64 on Linux). Supply matching C11 headers and link for the same target. In a separate C translation unit use the generated header as follows.

```c
#include "kernels.h"
int main(void) {
    uint32_t a[] = {2,3}, b[] = {5,7};
    return rill_dot(a,b,2) != 31;
}
```

Save as caller.c. Run `aarch64-linux-gnu-gcc -static caller.c kernels.s -o verify` followed by `qemu-aarch64-static ./verify`. See the [contract](../skills/rillasm/references/contract.md) for lifetimes, alignment and symbol visibility. The [project tests](https://github.com/micksoudant/rillasm/blob/232c2d033b4c306397c104fb70a486a2688eff36/tests/test_projects.py) and [invalid lifetime examples](https://github.com/micksoudant/rillasm/blob/232c2d033b4c306397c104fb70a486a2688eff36/tests/test_records.py) also exercise rejection paths.

The [0.3 run](https://github.com/micksoudant/rillasm/blob/232c2d033b4c306397c104fb70a486a2688eff36/bench/conformance.json) and [0.4.0 repeat](https://github.com/micksoudant/rillasm/blob/232c2d033b4c306397c104fb70a486a2688eff36/bench/lanes/conformance.json) reproduced all recorded results above with the same fixtures, compilers and limitations. The [lane probes](https://github.com/micksoudant/rillasm/blob/232c2d033b4c306397c104fb70a486a2688eff36/bench/lanes/README.md) additionally execute explicit AVX2 and cross-compiled high-product cases.
