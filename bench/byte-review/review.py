"""Export a standalone review of one checked RillASM byte kernel."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "compiler"))
import core


def digest(data):
    return hashlib.sha256(data).hexdigest()


def inspect_program(source, evaluator):
    kernels = core.parse(source.decode("ascii"))
    if len(kernels) != 1 or kernels[0].name != "main":
        raise ValueError("expected exactly one byte stream kernel named main")
    kernel = kernels[0]
    width = "u8" if kernel.output else "u64"
    # Reuse the checked grammar to recover the input to core.simplify. The parser
    # already normalizes division and remainder by powers of two at this point.
    line = source.decode("ascii").splitlines()[kernel.line - 1]
    prefix = core.STREAM.match(line) or core.NAMED.match(line) or core.DECL.match(line)
    raw = core.Expression(kernel.line, line, prefix.end(), kernel.params, width).read()
    if core.simplify(raw, kernel.line, kernel.width) != kernel.lane:
        raise ValueError("could not reconstruct simplifier input")
    nodes = evaluate(kernel.lane, width, evaluator)
    root = len(nodes) - 1
    before = None
    if raw != kernel.lane:
        earlier = evaluate(raw, width, evaluator)
        check_equivalence(earlier[-1]["values"], nodes[root]["values"])
        before = dict(nodes=earlier, root=len(earlier) - 1)
    return dict(source=source.decode("ascii"), sha256=digest(source), line=kernel.line,
                before=before, mode="map" if kernel.output else "sum", root=root, nodes=nodes,
                input=kernel.params[0].name, output=kernel.output)


def check_equivalence(before, after):
    for byte, (left, right) in enumerate(zip(before, after, strict=True)):
        if left != right:
            raise ValueError(f"simplifier disagreement on byte {byte}: {left} vs {right}")


def evaluate(expression, width, evaluator):
    nodes = []
    instructions = [width]

    def visit(lane):
        if lane.width != width:
            raise ValueError("mixed computation widths are unsupported")
        children = [visit(child) for child in lane.args]
        roles = ["condition", "true", "false"] if lane.kind == "select" else ["left", "right"]
        edges = dict(zip(roles, children, strict=True)) if children else {}
        operands = [str(child) for child in children]
        if lane.kind == "const":
            operands.append(str(lane.value))
        instructions.append(" ".join([lane.kind, *operands]))
        index = len(nodes)
        nodes.append(dict(id=index, op=lane.kind, edges=edges, width=width,
                          literal=str(lane.value) if lane.value is not None else None))
        return index

    visit(expression)
    result = subprocess.run([evaluator], input="\n".join(instructions) + "\n",
                            capture_output=True, text=True)
    if result.returncode:
        raise ValueError(result.stderr.strip() or "evaluator failed")
    limit = 1 << int(width[1:])
    for node, row in zip(nodes, result.stdout.splitlines(), strict=True):
        # Keep u64 values exact when the browser loads the document.
        values = row.split()
        if len(values) != 256 or any(not v.isdecimal() or int(v) >= limit for v in values):
            raise ValueError("invalid byte table")
        node["values"] = values
    return nodes


def renderer():
    template = (HERE / "review.html.in").read_text(encoding="utf-8")
    style = (HERE / "style.css").read_text(encoding="utf-8")
    script = "\n".join((HERE / name).read_text(encoding="utf-8")
                       for name in ("review.js", "inspect.js"))
    return template.replace("@STYLE@", style).replace("@SCRIPT@", script)


def document(sources, evaluator):
    programs = [inspect_program(source, evaluator) for source in sources]
    changes = []
    if len(programs) == 2:
        if programs[0]["mode"] != programs[1]["mode"]:
            raise ValueError("cannot compare a byte map with a sum")
        before, after = [p["nodes"][p["root"]]["values"] for p in programs]
        changes = [i for i in range(256) if before[i] != after[i]]
    return dict(schema="rillasm.byte-review.1", programs=programs, changes=changes,
                stage="checked-and-simplified", locations="whole-declaration-line",
                generator_sha256=digest(Path(__file__).read_bytes()),
                renderer_sha256=digest(renderer().encode()),
                parser_sha256=digest(Path(core.__file__).read_bytes()),
                evaluator_sha256=digest(Path(evaluator).read_bytes()))


def render(doc, fmt):
    data = json.dumps(doc, separators=(",", ":"), sort_keys=True)
    if fmt == "json":
        return data
    if fmt == "html":
        return renderer().replace("@DOCUMENT@", data.replace("<", "\\u003c"))
    lines = ["Checked and simplified. Whole-line locations. Values for inputs 0 through 255."]
    lines.append("Arithmetic wraps at each width. Sum inputs widen to u64 before arithmetic.")
    for p in doc["programs"]:
        lines += [f'{p["mode"]} main, line {p["line"]}, SHA-256 {p["sha256"]}', p["source"]]
        for n in p["nodes"]:
            args = n["literal"] or " ".join(f"{role}=#{i}" for role, i in n["edges"].items())
            lines.append(f'#{n["id"]} {n["width"]} {n["op"]} {args}')
        label = "Mapped bytes" if p["mode"] == "map" else "Per-byte contributions to u64 sum"
        lines.append(label + "\n" + " ".join(p["nodes"][p["root"]]["values"]))
    if len(doc["programs"]) == 2:
        before, after = [p["nodes"][p["root"]]["values"] for p in doc["programs"]]
        lines.append(f'{len(doc["changes"])} of 256 inputs changed')
        for i in doc["changes"]:
            lines.append(f'Byte {i}  {before[i]} -> {after[i]}')
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--compare", type=Path)
    parser.add_argument("--format", choices=("json", "text", "html"), default="html")
    parser.add_argument("--evaluator", type=Path, required=True)
    args = parser.parse_args()
    try:
        sources = [args.source.read_bytes()]
        if args.compare:
            sources.append(args.compare.read_bytes())
        print(render(document(sources, args.evaluator.resolve()), args.format))
    except core.Error as error:
        parser.error(f"{error.code} at {error.line}:{error.column} {error}")
    except (ValueError, OSError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
