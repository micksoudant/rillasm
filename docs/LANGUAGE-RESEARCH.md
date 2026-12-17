# Which ideas should RillASM borrow?

Use [ADR-0042](adr/0042-agent-priority.md) when ranking proposals. A familiar construct earns its place when fresh agents reliably use it with less total context and the compiler keeps the required behavior and speed. The [1.2 roadmap](ROADMAP-1.2.md) prioritizes the next experiments. These are investigations from three independent reviews. Only the existing ordinary forms and documented CLI features ship in 1.1.

## Test first

| Candidate | Why it could help | What would disqualify it |
|---|---|---|
| Focused repair information | Show the argument order at a broken call. Explain the difference between allocating an array and initializing a scalar. | More retries, unexplained guesses or higher total traffic |
| Top-level CLI statements | Save a repeated wrapper on small standalone programs. | Ambiguous entry points, altered diagnostics, changed exit status or learning cost above the saving |
| Typed adjacent values | Remove manual offset math, odd-tail handling and bounds reasoning. | Hidden allocation, undefined alias behavior or lost vectorization |
| Explicit wide reductions | Keep byte operations narrow and make the accumulator width explicit. | A changed caller contract, accidental lane overflow or slower generated code |
| Record methods | Reuse a definition and invoke it with a named receiver. | Ambiguous names, stale method resolution or hidden allocations |

### Repair assistance

[Kotlin's named arguments](https://kotlinlang.org/docs/functions.html#named-arguments) suggest a lighter intervention here. At a failing positional call, show the declared names in order with their types. The short diagnostic already does this. A future query could align actual arguments with names even when swapped same-type arguments compile. Test a swapped height and width against hidden output. Never reorder expressions silently.

The [GHC typed-hole diagnostic](https://ghc.gitlab.haskell.org/ghc/doc/users_guide/exts/typed_holes.html) suggests reporting expected types and relevant local bindings. Limit suggestions to a small number and require an explicit edit. Do not guess narrowing, ownership changes or replacement buffers. Test the cost of the new hints on both solved and abandoned sessions.

### Implicit entry point

[C# top-level statements](https://learn.microsoft.com/en-us/dotnet/csharp/fundamentals/program-structure/top-level-statements) supply an entry point for a short executable. A possible opt-in script mode could accept this input.

```rill
b=slurp()
n=0
for x in b:n+=u64(x)
print(n)
```

The [projection](../bench/transfer/ideas.json) removes only the outer main and terminal zero return on all 24 short-profile CLI programs. It reconstructs the syntax tree and compares headers and both assembly hashes. The 48 target comparisons matched.

| Model | Authored → body, o200k | Authored → body, cl100k | Projected total, fixed other traffic |
|---|---:|---:|---:|
| Astra | 851 → 738 | 862 → 749 | 2,169 → 2,056 |
| Sol | 921 → 806 | 932 → 817 | 2,248 → 2,133 |

A 5% reduction in total cost under this assumption would still miss the Go comparison. Keep this experimental. A real parser needs to retain locations, string contents, explicit exits and all normal lifetime checks. Reject mixed entry points and script bodies in imports. Test the instruction and mode-selection cost on unseen programs.

### Values and loops

[Rust exact chunks](https://doc.rust-lang.org/std/primitive.slice.html#method.chunks_exact) and [overlapping windows](https://doc.rust-lang.org/std/primitive.slice.html#method.windows) suggest iteration over complete little-endian pairs. The proposed spelling is `for a,x in adjacent(words16le(b)):n+=x>a`. A full program would cost 34 / 35 source tokens against 52 / 53 for the [existing previous-value loop](../bench/transfer/tuned/3.rill). The supported indexed form below costs 48 / 49.

```rill
def main():
 b=slurp();n=0
 for i in range(1,len(b)//2):n+=load16(b,i*2)>load16(b,i*2-2)
 print(n);return 0
```

Specify complete words only and no extra allocation. Test lengths 0–5, offset slices, early exit, partial words and mutated aliases. A streaming version must carry the partial word and the previous value. Keep this separate from grouping output or parallel iteration.

[ISPC foreach](https://ispc.github.io/ispc.html) and [Zig reductions](https://ziglang.org/documentation/master/#reduce) motivate a wide accumulation test for pure lanes. The proposed `@kernel` function `def hits(a:In[u8],k:u8)->u64:return sum64(a>k)` would cost 24 / 24 against 36 / 37 for the scalar module. Evaluate each lane at its declared width then zero-extend into a wrapping u64 sum. Test 255, 256 and 257 matches, partial vectors and the addition of one to a 255 byte. Inspect assembly and compare actual timings against optimized scalar code. No runtime improvement is established by these sketches.

### Static record operations

[Nim's method-call syntax](https://nim-lang.org/docs/manual.html#procedures-method-call-syntax) and [Zig struct functions](https://ziglang.org/documentation/0.15.2/#struct) offer concise ways to supply a receiver. [Go scopes method names to receiver types](https://go.dev/ref/spec#Method_declarations). [Rust's method lookup](https://doc.rust-lang.org/reference/expressions/method-call-expr.html) illustrates the complexity of multiple candidate receiver types. For a future experiment, resolve the exact declared record layout and method name, and reject ambiguous matches. Check two identically shaped records with different behavior and one borrowed subspan.

The [working research adapter](../agent/README.md#static-blueprint-experiment) uses a globally unique name and a typed span. A method takes an existing array or view. The authored arity diagnostic excludes the hidden receiver. The [repair study](../bench/blueprints/README.md) shows why a shorter declaration alone cannot justify changing the language.

## Reproduce

Use the [transfer prerequisites](../bench/transfer/README.md) with both Linux targets. Run `python3 -B bench/transfer/ideas.py > "$scratch/ideas.json"` and compare against [ideas.json](../bench/transfer/ideas.json). The indexed loop and scalar reduction parse in the current compiler. The proposed pairs and sum64 spellings are lexical cost estimates only. New defaults still require blind new workloads, complete failure accounting and the [syntax gate](adr/0015-syntax-gate.md).
