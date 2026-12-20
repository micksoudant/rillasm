// Injected into temporary test pages only.
function checkReport(name) {
    const text = id => document.getElementById(id).textContent;
    const assert = (ok, message) => {
        if (!ok) {
            document.title = "Failure on " + message;
            throw new Error(message);
        }
    };
    const slider = i => {
        byId("slider").value = i;
        byId("slider").dispatchEvent(new Event("input"));
    };
    const type = value => {
        byId("message").value = value;
        byId("message").dispatchEvent(new Event("input"));
    };
    const result = () => document.querySelector("#values strong").textContent;
    const chart = document.querySelector("#graph svg");
    assert(chart.querySelectorAll("circle").length === programs.length*257, "marker and samples");
    if (name === "rotation") {
        assert(text("title").includes("13 places"), "rotation recognition");
        type("Hello!");
        assert(text("translated") === "Uryyb!", "ASCII example");
        type("é");
        assert(text("translated").includes("ASCII"), "non-ASCII warning");
        for (let i=0; i<256; i++) {
            slider(i);
            const first = (65<=i && i<=77) || (97<=i && i<=109);
            const second = (78<=i && i<=90) || (110<=i && i<=122);
            const expected = first ? i+13 : second ? i-13 : i;
            const label = first ? "Add 13" : second ? "Subtract 13" : "Keep input";
            assert(parseInt(result()) === expected, "output for " + i);
            const selected = document.querySelector(".selected-leaf");
            assert(selected.querySelector("text").textContent === label, "path for " + i);
            const rect = selected.getBoundingClientRect();
            const area = document.querySelector(".drawing").getBoundingClientRect();
            assert(rect.left >= area.left && rect.right <= area.right, "visible path for " + i);
        }
        const add = document.querySelector('g[aria-label^="Add 13"]');
        add.dispatchEvent(new MouseEvent("click"));
        assert(byId("byte").value === "65", "branch shortcut");
        const firstPoint = chart.querySelector("circle").getBoundingClientRect();
        chart.dispatchEvent(new MouseEvent("click", {clientX:firstPoint.x+firstPoint.width/2,
                                                    clientY:firstPoint.y+firstPoint.height/2}));
        assert(byId("byte").value === "0", "plot selection");
        byId("explain").click();
        assert(text("charts").includes("wrap -65 to 191"), "wrap explanation");
        slider(65);
        byId("replay").click();
        const step = document.querySelector(".panel input");
        step.value = step.max;
        step.dispatchEvent(new Event("input"));
        assert(text("charts").includes("Result · 78") && !text("charts").includes("#19 ="), "selected dependencies");
        document.querySelector(".panel button").click();
        assert(!text("charts").includes("Result · 78"),"reverse step");
        byId("memory").click();
        const buffer = document.querySelector(".panel input");
        buffer.value = "65,82,33";
        buffer.dispatchEvent(new Event("input"));
        const buttons = document.querySelectorAll(".panel button");
        buttons[1].click();
        assert(document.querySelectorAll(".pending").length === 2, "one output");
        buttons[2].click();
        const output = [...document.querySelectorAll(".cells:last-of-type b")].map(b => b.textContent);
        assert(output.join(",") === "78,69,33", "mapped output");
        buttons[0].click();
        assert(document.querySelectorAll(".pending").length === 1, "undo output");
        buffer.value = "";
        buffer.dispatchEvent(new Event("input"));
        assert(buttons[1].disabled && text("charts").includes("0 of 0"), "empty buffer");
    } else if (name === "rewrite") {
        byId("optimize").click();
        assert(text("charts").includes("256 inputs") && text("charts").includes("(x <= 42)"), "inverted predicate");
    } else if (name === "comparison") {
        assert(text("values") === "0→1", "threshold");
        slider(128);
        assert(text("values") === "1→1", "unchanged");
        byId("changes").firstChild.click();
        assert(text("values") === "0→1", "change shortcut");
    } else if (name === "nested") {
        slider(12);
        assert(text("charts").includes("omits 1 choice"), "hidden choice warning");
        document.querySelector(".caption button").click();
        assert(text("charts").includes("use 1") && text("charts").includes("1 + 3"), "nested result");
    } else if (name === "wide") {
        slider(255);
        assert(result() === "18446744073709551615", "full-width integer");
        assert(text("summary").includes("overlap"), "plot precision notice");
        type("255,255");
        assert(text("translated") === "18446744073709551614", "wrapped sum");
        byId("memory").click();
        const buffer = document.querySelector(".panel input");
        buffer.value = "255,255";
        buffer.dispatchEvent(new Event("input"));
        document.querySelectorAll(".panel button")[2].click();
        assert(text("charts").includes("18446744073709551614"), "wrapped memory result");
    } else if (name === "square") {
        type("3,4");
        assert(text("translated") === "25", "sum of squares");
    } else if (name === "near_miss") {
        assert(!text("title").includes("Rotate"), "one changed input invalidates rule");
    }
    const current = result();
    byId("steps").click();
    assert(document.querySelectorAll("table").length === programs.length, "steps");
    byId("flow").click();
    assert(result() === current, "preserved selection");
    document.title = "Checks passed";
}
