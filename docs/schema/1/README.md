# RillASM command interface and JSON schema 1

Use the launcher as `rill COMMAND [FILE] [OPTIONS]`. The default path is the working directory. Supply a file, a directory with [rill.json](project.json), a manifest path or `-` for UTF-8 source on stdin. Import resolution needs a named entry. The compiler reads stdin to EOF for `-`. A program launched from that input cannot reuse those bytes as data. Use a named source file for streaming programs.

| Command | Successful output | Options in addition to --json |
|---|---|---|
| ref [NAME,...] | Built-in signatures and short topic examples | No project access |
| edit | Revision and function, or ok and new revision | --name, --apply, -q |
| check | Summary or JSON with files, visibility and C signatures | --target, -o, -q |
| symbols | JSON declarations and layout identities before body checks | --name, -o, -q |
| fmt | Conservative indentation, entry file only | -o |
| compact, expand | Rechecked single-file source | -o, -q on compact |
| header | Public C declarations | -o |
| c | C lowering | --target, -o |
| asm | Assembly | compilation options, -o |
| build | Binary at -o or a.out, JSON report on stdout if requested | compilation options, -o, -q |
| test | Project test count or JSON report | compilation options, -q |
| run | Child process streams and status | compilation options, --args last |
| tune | JSON timings for standalone u32 kernels on x86 AVX2 | --brief, --sizes, --emit-best, -o |

Compilation options are `--target`, `--backend auto|gcc|direct`, `--unroll 1|2|4|8` and `--cache DIR`. Defaults are the host baseline, auto, four and no cache. See the [target matrix](../../PLATFORMS.md) and [language reference](../../../skills/rillasm/references/language.md). A successful check performs front-end validation only. Tune uses fixed variants and its own AVX2 target. Supply one to sixteen comma-separated decimal lengths of at most seven digits, each 1 through 4194304. The default is 31,4096,262144. Saving assembly with --emit-best requires one length.

Use `-o PATH` or `--output PATH` for the binary or to redirect a command's normal text output. Place `--json` before `--args`. Everything following the latter belongs to the application, including literal `--` and empty arguments. Source input and compiler text output use UTF-8 regardless of the terminal encoding. Text-producing commands preserve normal success output. Compiler usage errors exit 2 with E_USAGE and file `<cli>`. Source, project, toolchain and test failures exit 1. Run returns the launched application's status, or 128 plus the signal number. Program output and exit codes can overlap compiler diagnostics. Build and launch separately to distinguish them. Run, test and tune execute trusted code.

## Short replies and lookup

Start with `rill ref start` for the [short profile](../../../skills/rillasm/SHORT.md) or `rill ref repair` for a positional-call reminder. Use `rill ref speed` to investigate branch and output costs on representative data. Confirm semantics before buffering output.

Use `rill compact FILE -q` for tighter single-file context. It may put simple statements together and inline a short block after its header. The compiler checks the compact lowering and compares syntax trees before emitting joined lines. This can move diagnostics and discard comments. Keep the original file and use the readout as a separate view. Imports and exports still require the original source.

Use `rill ref` to list topics or `rill ref io,types` for a streaming example and typing rules. `rill ref read,write` returns the built-in overloads without opening the project. Give comma-separated names as one argument. Use [the application reference](../../../skills/rillasm/references/apps.md) for effects and preconditions. For project declarations, including local functions that shadow built-ins, use `rill symbols . -q --name f`.

Use `-q` on check, symbols, test or build for short text. Choose either `-q` or `--json`. A successful check or build prints `ok`, test adds the count, and symbols prints declarations in positional order. A record shows each field's byte offset after @ and the stride after /. A qualified name in a diagnostic identifies the declaring module. Call an imported function by its local name. Project lookup can inspect declarations before the caller type checks.

A source diagnostic on stderr starts with file, line, column, exclusive end and code. Same-line spans omit the repeated end line. Paths inside the current directory may be relative. On a user function arity error, the message includes its expected positional signature. Short replies are for agent context. Use the existing JSON contract when parsing data.

## Guarded edits

Use `rill edit FILE --name f` to print a revision and a local function. The default name is main. Directories select the project entry. Inspect a syntactically valid source even if the body fails type checking. To change it, repeat the command with `--apply REV` and supply an indented replacement body on stdin, or JSON such as `[["x+1","x+2"]]`. Each pair must match exactly once in order inside the body. The editable span starts at the first statement with its indentation and ends at the last statement, before any trailing comment. Replacing an inline body with indented code moves it below the header. Use LF in JSON strings.

Only --apply writes. It checks the source, imported texts, other declarations and the selected signature, then type checks the file and its imports. Success prints `ok REV`. Use -q or --json for diagnostics. Run project tests separately, especially when editing a dependency with downstream callers.

Use a trusted local directory with no external writers. The revision is a stale edit guard. Cooperating edits lock the source and use same-directory rename. This does not lock the entire project or protect against outside changes racing the final check. Use owned, owner-writable regular .rill files with one link, plain permissions, consistent LF or CRLF and no custom extended attributes. Group and ordinary permission bits are retained. The edit fails if the replacement would change the SELinux label. The inode changes.

## Machine-readable contracts

- [response.json](response.json) describes check, symbols, build, test and the single diagnostic object on stderr when compilation fails with --json. Use schema, ok and the requested command to select fields. Source positions are one-based Unicode code points with exclusive ends. Scope and examples appear in the [contract](../../../skills/rillasm/references/contract.md).
- [tune.json](tune.json) describes the original separate timing report. The optional samples_ns map is omitted under --brief.
- [project.json](project.json) describes project data after JSON decoding. The loader additionally requires unique object keys, valid Unicode, integer tokens for version and exit, and a regular sibling entry without symlinks. Supply at least one test to run test.

Since 0.9, each function in symbols includes an order array of parameter names in source order. Read types by name in args. JSON object order is immaterial. Records use field offsets. Schema 1 permits the older responses without order. For an older compiler read the declaration if the consumer has reordered the object keys. Check that order lists each argument exactly once. Native array counts appear only in the C interface.

Use Node and Ajv 8 (tested with 8.20.0) for independent validation. Run `node tools/check_schemas.cjs --tune` from the repository root on Linux x86-64 with AVX2 and GCC, or omit --tune to skip timing runs. This checks live examples, command status, cache reuse, damaged outputs and invalid manifests. Schema validation cannot establish ABI or execution correctness. The compiler requires neither Node nor Ajv.
