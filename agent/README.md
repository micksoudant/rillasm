# Dense RillASM experiment

[ADR-0011](../docs/adr/0011-agent-first.md) gives human readability zero weight. These two direct authoring formats use the same RillASM type rules and backend. Keep the 0.2.1 source interface as a control until the [trial](../bench/density/) replicates beyond simple tasks. Files use UTF-8. There is no model-specific tokenizer dependency to compile them.

```sh
python3 -B agent/dense.py pack apps/grep.rill --short -o /tmp/g.rd
python3 -B agent/dense.py check /tmp/g.rd
python3 -B agent/dense.py build /tmp/g.rd -o /tmp/g
printf 'abc\nxyz\n' | /tmp/g bc
python3 -B agent/dense.py asm /tmp/g.rd -o /tmp/g.s
python3 -B agent/dense.py unpack /tmp/g.rd
```

Pass `--mode han` to each command for the Han spelling. Use `--short` only during packing to rename function-local variables. Names, layout and comments are lost. Keep the original file if source round trips matter. Packing rechecks a normalized syntax tree and type checks the expansion. Benchmarking checks exact assembly separately.

| Construct | ASCII | Han |
|---|---|---|
| Record | `class Pair{x:u32;y:i64}` | `class Pair{x:u32;y:i64}` |
| Entry point | `{...}` | `{...}` |
| Branch | `?x{...}??y{...}:{...}` | `如x{...}再y{...}别{...}` |
| While | `!x{...}` | `当x{...}` |
| Range | `@i 0,n,2{...}` | `每i 0,n,2{...}` |
| Iterate bytes or chunks | `@x:b{...}` | `每x:b{...}` |
| Return | `=x` | `回x` |
| u64, i64, load64, save64, load32, save32 calls | `U I L S R T` | `无 整 取 存 读 写` |

Separate statements with a semicolon or newline. A closing brace ends a statement. Use `x++` or `x--` as standalone increments. The single-line string syntax preserves delimiters inside literals. No comments, triple-quoted strings or embedded newlines inside a statement. Ordinary functions use `def f(a,b)->u64{=a+b}` in ASCII. Keep typed parameters for scalars in kernels. A shorthand reduction is `dot a b=a*b`. A store is `mix out a b gain:u32:=a*gain+b`, with destination first. Preserve unambiguous ASCII identifiers and avoid functions and records named U I L S R T. See [the reference](../skills/rillasm/references/apps.md) for types and operations. This is a research front end. Compiler diagnostics refer to expanded source. Run only trusted programs.

## Lane spelling experiments

For the latest [compact ternary experiment](KERNEL.md), use `./rill-k` from the repository root. Grouped u32 reserves k for a scalar and o for output. Named signatures cover all six kernel types and mark scalars and outputs explicitly. It is separate from the historical adapters below.

[ADR-0015](../docs/adr/0015-syntax-gate.md) compares compact u32 kernel forms. Use `from agent.implicit import expand` from the repository root in Python to translate these research formats to checked RillASM. They are separate experiments. Never auto-detect a dialect from a file.

- Inferred `expand("hits=a>k")` gives `def hits(a,k:u32):return sum(a>k)`. Use := for a map. Dropping a reference can silently drop an argument.
- Declared `expand("clip abk:=a if a>k else k",declared=True)` preserves b even though unused. The grouped letters declare consecutive input arrays a to d and optional scalar k. An output o always comes first for := and the native count is always last. This is the preferred form for further kernel trials. The one-character roles restrict the interface.

Both require one kernel per line. Use the existing compiler for other interfaces, scalar functions and programs. See the [experiment](../bench/lanes/README.md) for executable examples, limitations and results.

For the [multi-file trial](../bench/heatmap/README.md), unpack accepts `from view import render` and `@export` at top level. Call the Python function `agent.dense.unpack(text,mode)` separately for each module, save the translated files as .rill siblings and run `./rill check` on the entry file. The single-file CLI validates without a module path, so even its unpack command rejects imports. It cannot pack a project. No automatic switching between dense and ordinary files is supported.

## Static blueprint experiment

Use [the adapter](blueprint.py) on an explicit .bp input. The [comparison](../bench/blueprints/README.md) includes the equivalent ordinary .rill file. This single-file experiment supports scalar fields followed by methods.

```rill
class Counter:
    total:u64
    def add(rows,index,value):
        rows[index].total+=value

def main():
    rows=Counter(2)
    rows.add(1,7)
    print(rows[1].total)
    return 0
```

```sh
python3 -B agent/blueprint.py < bench/blueprints/score.bp
```

The first untyped method parameter denotes a named span of the enclosing record type. Expansion declares a regular @record, moves the operation to a typed function and supplies the receiver first, exactly once. An array or borrowed span can receive calls. A local value created with Counter() cannot. A method chooses which elements it accesses. The same bounds and lifetime rules apply to empty spans and aliases. All method names must be unique across the file and distinct from fields, top-level names and built-ins. Imports, decorators, default arguments, inheritance, overloading and dynamic dispatch are unavailable. A missing method argument reports the authored call. Errors from subsequent compiler checks refer to the displayed expansion. Use the normal .rill language for projects.
