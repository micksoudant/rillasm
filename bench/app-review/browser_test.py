"""Opt-in browser checks for the fixed demo, with no arbitrary HTML input."""
from pathlib import Path
import subprocess
import tempfile

import explore as e

CHECKS = """
function check(ok, label) {
    if (!ok) {
        document.title = "Failure on " + label;
        throw new Error(label);
    }
}
check(current === "loadTest", "default symbol");
document.querySelector('[data-line="48"]').click();
check(byId("assembly").textContent.includes("loadTest"), "native link");
const openName = name => [...document.querySelectorAll("#network button, #shortcuts button")]
    .find(button => button.textContent === name).click();
openName("paint");
openName("tick");
check(byId("network").textContent.includes("paint"), "reverse reference");
byId("back").click();
check(current === "paint", "history");
openName("loadTest");
openName("strike");
openName("one_strike");
check(byId("mapping").textContent.includes("unavailable"), "unknown attribution");
const buttons = document.querySelectorAll("#heat button");
check(buttons.length === 9, "timing cells");
buttons[0].click();
check(byId("raw").textContent.includes("rill_fare") && byId("raw").textContent.includes("31 elements"), "timing details");
document.title = "Checks passed";
"""
if __name__ == "__main__":
    report = subprocess.check_output(["python3", "-B", e.HERE/"explore.py", "--native", "--recorded"], text=True)
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory)/"check.html"
        path.write_text(report.replace("</html>", f"<script>{CHECKS}</script></html>"))
        dom = subprocess.check_output(["chromium", "--headless", "--no-first-run",
            "--disable-background-networking", f"--user-data-dir={directory}/profile",
            "--dump-dom", path.as_uri()], stderr=subprocess.DEVNULL, text=True, timeout=40)
        title = dom.partition("<title>")[2].partition("</title>")[0]
        if title != "Checks passed":
            raise AssertionError(title)
        print(title)
