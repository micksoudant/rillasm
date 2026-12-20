"""Opt-in Chromium interaction checks on fixed, local review reports."""
import argparse
from pathlib import Path
import subprocess
import tempfile

import review

CASES = {
    "rotation": [(review.ROOT / "demos/rot13.rk").read_bytes()],
    "comparison": [b"u64=x>127", b"u64=x>=127"],
    "nested": [b":=x<128?(x<32?1:2)+3:x"],
    "wide": [b"u64=18446744073709551360+x"],
    "square": [b"u64=x*x"],
    "near_miss": [b":=x==255?0:x-65&223<13?x+13:x-65&223<26?x-13:x"],
}


def check(directory, evaluator, case, width):
    doc = review.document(CASES[case], evaluator)
    page = review.render(doc, "html")
    checks = (review.HERE / "browser_test.js").read_text(encoding="utf-8")
    script = f'<script>\n{checks}\ncheckReport("{case}")\n</script>'
    page = page.replace("</html>", script + "</html>")
    path = directory / "report.html"
    path.write_text(page, encoding="utf-8")
    result = subprocess.run([
        "chromium", "--headless", "--no-first-run", "--disable-background-networking",
        f"--user-data-dir={directory / 'profile'}", f"--window-size={width},1150",
        "--dump-dom", path.as_uri(),
    ], capture_output=True, text=True, timeout=40, check=True)
    if "<title>Checks passed</title>" not in result.stdout:
        title = result.stdout.partition("<title>")[2].partition("</title>")[0]
        raise AssertionError(f"{case} at {width}px failed, page title {title!r}")
    print(f"{case} at {width}px passed")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evaluator", type=Path, required=True)
    args = parser.parse_args()
    for case in CASES:
        for width in ([1280, 375] if case == "rotation" else [1280]):
            with tempfile.TemporaryDirectory() as temp:
                check(Path(temp), args.evaluator.resolve(), case, width)
