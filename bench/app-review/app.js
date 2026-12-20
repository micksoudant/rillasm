"use strict";
const byId = id => document.getElementById(id);
const {symbols, sources, hashes, native, trial, start_case} = JSON.parse(byId("data").textContent);
const names = Object.keys(symbols);
const historyStack = [];
let current;
function item(type, text, style) {
    const node = document.createElement(type);
    node.textContent = text;
    if (style) node.className = style;
    return node;
}
function link(name) {
    const button = item("button", name);
    button.onclick = () => show(name);
    return button;
}
function group(label, entries) {
    const group = item("div","");
    group.append(item("div", label + " · " + entries.length,"tag"));
    const list = item("div","","list");
    for (const name of entries) list.append(link(name));
    if (!entries.length) list.append(item("p","None indexed"));
    group.append(list);
    return group;
}
function selectLine(file, number) {
    const key = file + ":" + number;
    for (const b of byId("lines").children) b.setAttribute("aria-pressed", Number(b.dataset.line) === number);
    byId("lineTitle").textContent = key;
    byId("sourceText").textContent = sources[file][number-1];
    const records = native?.lines[key] || [];
    byId("assembly").textContent = records.map(([address,fn,op]) => address + "  " + fn + "    " + op).join("\n");
    byId("assembly").scrollTop = 0;
    byId("mapping").textContent = !native ? "No native build" : file.endsWith(".rk") ? "Kernel attribution unavailable" : !records.length ? "No attributed instructions" :
        records.length + " attributed instructions · x86-64";
    byId("limitations").textContent = native ?
        "GCC line records can combine expressions and include inlined copies. Addresses are offsets in .text before linking. References can still need relocation." :
        "Generate with --native on Linux x86-64 for line mappings.";
}
function show(name, remember=true) {
    if (remember && current && current !== name) historyStack.push(current);
    current = name;
    byId("back").disabled = !historyStack.length;
    byId("focus").value = name;
    const row = symbols[name];
    const callable = key => ["function","kernel","host","callback"].includes(symbols[key].kind);
    const uses = row.refs.filter(callable);
    const users = names.filter(key => symbols[key].refs.includes(name));
    const rest = row.refs.filter(key => !callable(key));
    const middle = item("div",name,"center");
    middle.append(item("small", row.kind));
    byId("network").replaceChildren(group("Used by",users), item("div","→","link"), middle,
        item("div","→","link"), group("References",uses));
    byId("others").replaceChildren(...rest.map(link));
    if (row.unresolved.length) byId("others").append(item("p","Unresolved names · " + row.unresolved.join(", ")));
    byId("otherTitle").textContent = rest.length + " other declarations · " + row.unresolved.length + " unresolved names";
    byId("location").textContent = row.file + " · line " + row.line;
    byId("signature").textContent = row.signature;
    const helper = row.kind === "kernel" ? name : uses.find(k => symbols[k].kind === "kernel" && k.startsWith("one_"));
    const rule = helper?.replace(/^(one_|rill_)/, "");
    const alias = byId("alias");
    alias.hidden = !helper || symbols["one_"+rule]?.kind !== "kernel";
    alias.textContent = alias.hidden ? "" : rule + " is the rule. one_" + rule +
        " evaluates one input set. rill_" + rule + " processes an array.";
    byId("guide").textContent = "Select a source line to inspect its attribution.";
    const lines = byId("lines");
    lines.replaceChildren();
    // Use original file lines. The context index may elide long initializers.
    const count = row.end - row.line + 1;
    let selected = row.line, best = 0;
    for (let n = row.line; n < row.line + count; n++) {
        const button = item("button", sources[row.file][n-1]);
        button.dataset.line = n;
        button.onclick = () => selectLine(row.file, n);
        lines.append(button);
        const size = native?.lines[row.file + ":" + n]?.length || 0;
        if (size > best) { best = size; selected = n; }
    }
    selectLine(row.file, selected);
    document.dispatchEvent(new Event("selection-changed"));
    lines.scrollTop = Math.max(0,lines.children[selected-row.line].offsetTop - lines.firstChild.offsetTop - 60);
}
function heatmap() {
    byId("timing").hidden = false;
    const {samples} = trial;
    const sizes = Object.keys(samples.rill_fare);
    const table = document.createElement("table");
    const header = table.insertRow();
    for (const title of ["Kernel", ...sizes]) header.append(item("th",title));
    const max = Math.max(...Object.values(samples).flatMap(row => sizes.map(n => row[n].median)));
    let slowest;
    for (const [name,row] of Object.entries(samples)) {
        const tr = table.insertRow();
        tr.append(item("th",name));
        for (const size of sizes) {
            const cell = row[size];
            const button = item("button",cell.median.toFixed(3));
            button.style.backgroundColor = "hsl(160 40% " + (97-35*cell.median/max) + "%)";
            if (cell.median === max) slowest = button;
            button.onclick = () => {
                for (const b of table.querySelectorAll("button")) b.setAttribute("aria-pressed", b === button);
                const scale = ns => (ns/(size*cell.repeats)).toFixed(3);
                byId("raw").textContent = name + " · " + size + " elements × " + cell.repeats +
                    " calls per sample · " + scale(Math.min(...cell.ns)) + "–" + scale(Math.max(...cell.ns)) +
                    " ns/element\nElapsed ns · " + cell.ns.join(", ");
            };
            tr.insertCell().append(button);
        }
    }
    byId("heat").append(table);
    byId("hardware").textContent = trial.cpu + " · " + trial.gcc;
    slowest.click();
}
byId("count").textContent = names.length + " indexed names";
const functions = names.filter(k => symbols[k].kind === "function");
for (const name of names) byId("focus").add(new Option(name + " · " + symbols[name].kind,name));
byId("focus").onchange = e => show(e.target.value);
byId("back").onclick = () => show(historyStack.pop(), false);
for (const name of ["paint","loadTest","launch","tick"]) if (functions.includes(name)) byId("shortcuts").append(link(name));
if (trial) heatmap();
byId("info").textContent = JSON.stringify({hashes, native:native && {
    flags:native.flags,compiler:native.compiler,object:native.object_sha256,text:native.text_sha256,
    total:native.total,unattributed:native.missing}, trial:trial && {
    object:trial.object_sha256,rules:trial.rules_sha256,harness:trial.harness_sha256}},null,2);
if (names.length) show(functions.includes("loadTest") ? "loadTest" : functions[0] || names[0]);
