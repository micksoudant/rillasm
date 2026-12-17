"""Render the README benchmark table from the archived studies, without rerunning timings."""
import argparse
import json
from pathlib import Path
from statistics import geometric_mean, median

ROOT = Path(__file__).resolve().parents[1]
LANGUAGES = ("plain", "rust", "go")
LABELS = ("RillASM", "Rust", "Go")
TASKS = (
    "Wrapping checksum", "Rotate 16-bit words", "Count digit runs", "Encode byte deltas",
    "Validate frames", "Transform a byte buffer", "Mirror and invert pixels",
    "Update a running sum", "Aggregate records", "Update two record layouts",
)


def dataset():
    rows = json.loads((ROOT / "bench/stable/ten.json").read_text())["results"]
    scores = json.loads((ROOT / "bench/ten/metrics.json").read_text())
    tokens = scores["tokens"]["o200k_base"]
    if [r["task"] for r in rows] != list(range(1, 11)):
        raise ValueError("Expected the ten frozen tasks")
    for lang in LANGUAGES:
        if scores["outcomes"][lang]["final"] != 30 or any(r["by_mode"][lang]["n"] != 3 for r in rows):
            raise ValueError("Revisit the trial description and denominators")

    def aggregate(key, fn=geometric_mean):
        return [fn(r["by_mode"][lang][key] for r in rows) for lang in LANGUAGES]

    metrics = [
        ("Build time", "ms · fresh directory", aggregate("build_ms"), ".1f"),
        ("Run time", "ms · 2 MiB input", aggregate("runtime_ms"), ".2f"),
        ("Peak memory", "KiB · median peak RSS", aggregate("peak_kib", median), ",.0f"),
        ("Source tokens", "total · 30 solutions", [tokens[m]["source_all"] for m in LANGUAGES], ",d"),
        ("Visible tokens", "per correct solution", [tokens[m]["per_correct"]["value"] for m in LANGUAGES], ".1f"),
    ]
    return rows, metrics


def chart(metrics):
    colors = ("#62f4cd", "#ffae85", "#80caff")
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="452" viewBox="0 0 1000 452" role="img" aria-labelledby="title description">',
           '<title id="title">RillASM, Rust and Go across ten tasks</title>',
           '<desc id="description">Lower is better. Each row has its own scale. '
           + " ".join(f'{name} ({unit}) in column order {", ".join(format(x, fmt) for x in values)}.'
                      for name, unit, values, fmt in metrics) + '</desc>',
           '<rect width="1000" height="452" rx="20" fill="#0c1522"/>',
           '<rect x="304" y="12" width="216" height="428" rx="13" fill="#123132"/>',
           '<g font-family="DejaVu Sans, Arial, sans-serif">']

    def label(x, y, value, size, color, weight=400, anchor="start"):
        svg.append(f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-weight="{weight}" '
                   f'font-size="{size}" fill="{color}">{value}</text>')

    label(32, 46, "Lower is better", 20, "#b8c5d6")
    centers = (412, 640, 868)
    for x, name, color in zip(centers, LABELS, colors):
        label(x, 47, name, 25, color, 700, "middle")
    for row, (name, unit, values, fmt) in enumerate(metrics):
        y = 68 + row * 74
        svg.append(f'<path d="M28 {y}H972" stroke="#304050"/>')
        label(32, y+32, name, 22, "#f5f8ff", 700)
        label(32, y+56, unit, 17, "#b8c5d6")
        for x, value, color in zip(centers, values, colors):
            label(x, y+36, format(value, fmt), 26, "#f5f8ff", 700, "middle")
            for width, fill in ((154, "#344557"), (154*value/max(values), color)):
                svg.append(f'<rect x="{x-77}" y="{y+49}" width="{width:.2f}" height="6" rx="3" fill="{fill}"/>')
    return "\n".join(svg + ["</g>", "</svg>", ""])


def tables(rows, metrics):
    lines = ["| Lower is better | RillASM | Rust | Go |", "|:--|--:|--:|--:|"]
    for name, unit, values, fmt in metrics:
        lines.append(f'| {name} ({unit}) | ' + " | ".join(format(x, fmt) for x in values) + " |")
    for field, title in (("runtime_ms", "Run time"), ("build_ms", "Build time")):
        lines += ["", f"**{title} in milliseconds**", "", "| Task | RillASM | Rust | Go |", "|:--|--:|--:|--:|"]
        for name, row in zip(TASKS, rows, strict=True):
            values = [row["by_mode"][m][field] for m in LANGUAGES]
            cells = [f"**{x:.3f}**" if x == min(values) else f"{x:.3f}" for x in values]
            lines.append(f'| {name} | ' + " | ".join(cells) + " |")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="Update the SVG and marked tables")
    args = parser.parse_args()
    rows, metrics = dataset()
    readme = ROOT / "README.md"
    start, end = "<!-- benchmark-tables -->", "<!-- /benchmark-tables -->"
    before, rest = readme.read_text().split(start)
    _, after = rest.split(end)
    content = before + start + "\n\n" + tables(rows, metrics) + "\n\n" + end + after
    for path, data in ((ROOT / "docs/benchmarks.svg", chart(metrics)), (readme, content)):
        if args.write:
            path.write_text(data)
        elif path.read_text() != data:
            raise SystemExit(f"Stale {path.name}. Run python3 tools/readme_bench.py --write")


if __name__ == "__main__":
    main()
