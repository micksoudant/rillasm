# Which alphabet should agents write?

This independent analysis preceded the direct-authoring trial. It recommended testing frequent multi-token types and operations first. A small Han alphabet can encode many distinct operations cheaply in isolation. Its advantage depends on which expressions it replaces and the punctuation surrounding them. A fair comparison gives the same operation to each alphabet.

## Local measurements

The study counted source tokens using js-tiktoken 1.0.21, encoding each of the 11 authored `apps/*.rill` files at Git revision `8a59e2440f8cf5b55446af9712628630b4aca17d` separately and summing. Each row starts from the original. Python's tokenize module located NAME spans for replacements. Comments, strings, indentation and final newlines stayed intact. The aliases are hypothetical. The study measured the spellings only.

| Change | Code points | o200k_base | cl100k_base |
|---|---:|---:|---:|
| Original | 44,140 | 14,102 | 14,093 |
| Single ASCII letter per keyword | 42,245 | 14,102 | 14,093 |
| Single Han character per keyword | 42,245 | 14,211 | 14,564 |
| Same Han keywords without adjacent internal spaces | 41,068 | 14,106 | 14,282 |
| Chinese word or phrase per keyword | 42,865 | 14,392 | 14,507 |
| Six names replaced with Han | 43,171 | 14,009 | 14,028 |
| Six names replaced with Greek | 43,171 | 13,966 | 13,975 |
| Six names replaced with ASCII words | 44,489 | 13,888 | 13,875 |
| Six names replaced with ASCII letters | 43,171 | 13,834 | 13,810 |

Substitutions in order, one row at a time, with no attempt to design a final vocabulary or enforce type semantics.

- 916 occurrences of `if or for in and else while def return not break continue elif True`. The three alphabets used `I O F N J K M G R X P S L T`, `如 或 每 在 与 别 当 定 回 非 断 下 再 真` and `如果 或 对于 在 和 否则 当 定义 返回 非 中断 继续 否则如果 真`. The squeezed version reserves those Han characters as delimiters, which requires a different lexer.
- 309 occurrences of `u64 i64 load64 save64 load32 save32`. The four rows used `无 整 取 存 读 写`, `υ ι λ σ ρ τ`, `unsigned long load save fetch send` and `U I L S R T`. The best savings were 1.90% and 2.01% across the corpus. Two apps saved zero on both. Width and signedness cues would need to be taught or recovered from context.

## Why the surrounding text matters

[OpenAI's encoding definitions](https://github.com/openai/tiktoken/blob/main/tiktoken_ext/openai_public.py) use distinct splitting rules and merge tables. The study counted code points where encoding the entire test string yielded exactly one token. Over U+4E00–U+9FFF (20,992 code points), 2,515 qualified alone on o200k_base, 549 on cl100k_base and 549 on both. Prefixing one space reduced the shared count to 43. Prefixing an equals sign reduced it to zero. Each of the 14 single Han keyword aliases above passed the isolated test. Among U+2200–U+22FF mathematical operators only one code point passed alone on both. These ranges cover selected blocks, not all Han or all mathematical symbols.

Both tokenizers split `a=load64(b,i)` into seven tokens, `a=取(b,i)` into six and `a=L(b,i)` into five. The last gains a merged `=L` token. Conversely, both `如果` and `返回` each fit in one token even though they have two characters. Count complete programs.

## Familiarity requires generation tests

[Miceli-Barone and colleagues](https://arxiv.org/abs/2305.15507) found that swapping familiar Python function names impaired code generation. [Haslett](https://aclanthology.org/2025.cl-3.3/) found worse performance for single-token characters in specific Chinese character tasks. Neither experiment ranks RillASM spellings. Knowledge of Chinese prose, familiarity with a programming idiom and faithful emission of a new instruction are separate questions. Token rank or length cannot establish them.

Compare original, meaningful ASCII, Han and arbitrary aliases with the same semantics, examples, fresh sessions and held-out tasks. Include copying, new programs and repairs. Record exact spelling errors, first-pass compile and behavioral success, wrong operations that pass type checks, repairs, latency and all agent tokens per passing solution including teaching and failures. Separate results by model and tokenizer. For a vocabulary that compresses a whole idiom into one name, give the ASCII control the same idiom. A gain shared across scripts supports the operation itself.

RillASM currently checks ASCII names in language.py. A prototype should recognize exact reserved tokens before Python's [NFKC identifier normalization](https://docs.python.org/3/reference/lexical_analysis.html#non-ascii-characters-in-names), preserve literals, and map [UTF-8 AST offsets](https://docs.python.org/3/library/ast.html#ast.AST.col_offset) back to original source spans for repairs. Require round-trip and equivalent lowering checks before blind trials.
