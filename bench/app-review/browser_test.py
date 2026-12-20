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
byId("beginCase").click();
check(current === "strike" && !byId("brief").hidden,"begin case");
openName("loadTest");
byId("confirmSymbol").click();
check(byId("feedback").textContent.includes("synthetic"), "caller hint");
openName("strike");
openName("duelTick");
byId("confirmSymbol").click();
check(current === "one_strike" && byId("alias").textContent.includes("rill_strike"), "helper names");
const answer = byId("brief").querySelector("input");
answer.value = 6;
answer.form.requestSubmit();
check(byId("feedback").textContent.includes("damage"), "damage hint");
answer.value = 12;
answer.form.requestSubmit();
check(byId("brief").nextElementSibling === byId("timing"),"show measurements");
const chooseAction = label => [...byId("brief").querySelectorAll("button")]
    .find(button => button.textContent === label).click();
chooseAction("Approve the rewrite");
check(byId("brief").textContent.includes("stronger evidence"),"unsupported rewrite");
chooseAction("Play again");
check(current === "strike" && byId("codeGrid").nextElementSibling === byId("timing"), "reset case");
openName("duelTick");
byId("confirmSymbol").click();
byId("brief").querySelector("input").value = 12;
byId("brief").querySelector("form").requestSubmit();
chooseAction("Request a frame profile");
check(byId("brief").textContent.includes("missing evidence"),"supported verdict");
chooseAction("Inspect paint");
check(current === "paint" && byId("brief").hidden, "follow up");
byId("back").click();
check(current === "one_strike", "restore history");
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
