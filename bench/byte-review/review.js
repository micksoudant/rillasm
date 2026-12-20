"use strict";
const byId = id => document.getElementById(id);
const report = JSON.parse(byId("data").textContent);
const programs = report.programs;
const comparing = programs.length === 2;
const mapping = programs[0].mode === "map";
const outputs = programs.map(p => p.nodes[p.root].values);
const domain = Array.from({length: 256}, (_, i) => i);
const green = "#00745f", orange = "#bc4518", gray = "#73868a";
let byte = report.changes[0] ?? 82;
let view = "flow";

function element(tag, text, style) {
    const item = document.createElement(tag);
    if (text !== undefined) item.textContent = text;
    if (style) item.className = style;
    return item;
}

function shape(parent, tag, attributes, text) {
    const item = document.createElementNS("http://www.w3.org/2000/svg", tag);
    for (const [key, value] of Object.entries(attributes)) item.setAttribute(key, value);
    if (text !== undefined) item.textContent = text;
    parent.append(item);
    return item;
}

function display(value) {
    const n = Number(value);
    return n >= 33 && n <= 126 ? value + " ‘" + String.fromCharCode(n) + "’" : value;
}

function formula(nodes, id, references = false) {
    const {op, literal, edges} = nodes[id];
    const child = i => references ? "#" + i : formula(nodes, i);
    if (op === "const" || op === "load") return literal;
    if (op === "select") return "(" + child(edges.condition) + " ? " + child(edges.true) + " : " + child(edges.false) + ")";
    const a = child(edges.left), b = child(edges.right);
    if (op === "min" || op === "max") return op + "(" + a + ", " + b + ")";
    return "(" + a + " " + op + " " + b + ")";
}

// Describe sets by their exact runs. A letter range stays within one ASCII case.
function ranges(inputs) {
    const runs = [];
    for (const i of inputs) {
        const last = runs.at(-1);
        if (last && last[1] + 1 === i) last[1] = i;
        else runs.push([i, i]);
    }
    return runs.map(([a, b]) => {
        const letters = (65 <= a && b <= 90) || (97 <= a && b <= 122);
        const label = i => letters ? String.fromCharCode(i) : String(i);
        return a === b ? label(a) : label(a) + "–" + label(b);
    });
}

function rotation(values) {
    const offset = Number(values[65]) - 65;
    if (offset < 1 || offset > 25) return 0;
    for (const i of domain) {
        const start = i >= 65 && i <= 90 ? 65 : i >= 97 && i <= 122 ? 97 : null;
        const expected = start === null ? i : start + (i - start + offset) % 26;
        if (values[i] !== String(expected)) return 0;
    }
    return offset;
}

function describe() {
    const values = outputs[0];
    const delta = mapping ? rotation(values) : 0;
    const changed = domain.filter(i => values[i] !== String(i));
    const distinct = new Set(values).size;
    const ones = domain.filter(i => values[i] === "1");
    const binary = values.every(v => v === "0" || v === "1");
    const accepted = ranges(ones);
    let title, intro, summary;
    if (comparing) {
        const count = report.changes.length;
        title = count === 1 ? "Only byte " + report.changes[0] + " gives a different result" : count + " of 256 inputs give a different result";
        intro = count ? "Select a changed byte to see both calculations." : "Both expressions agree on every single byte.";
        summary = (256 - count) + " inputs give the same result.";
    } else if (mapping) {
        title = delta ? "Rotate letters by " + delta + (delta === 1 ? " place" : " places") :
            changed.length ? "Map each byte to " + (distinct === 1 ? "one fixed value" : "one of " + distinct + " values") : "Keep every byte unchanged";
        intro = delta ? "Uppercase and lowercase letters wrap around separately. Every other byte stays the same." :
            "Each byte in the input produces one output byte, in the same order.";
        summary = changed.length + " changed · " + (256 - changed.length) + " unchanged";
    } else {
        const shortRule = binary && accepted.length && accepted.length <= 3;
        const squares = domain.every(i => values[i] === String(i*i));
        title = squares ? "Add the squares of the input bytes" : shortRule ? "Count bytes in " + accepted.join(" or ") : "Add up the results for each byte";
        intro = "Each byte contributes one value. The final result is the sum, wrapping at 2⁶⁴.";
        summary = binary ? ones.length + " inputs add one. All others add zero." : distinct + " distinct contributions across 256 inputs.";
    }
    byId("mode").textContent = mapping ? "Byte map" : "64-bit sum";
    byId("title").textContent = title;
    byId("intro").textContent = intro;
    byId("summary").textContent = summary;
    byId("plotTitle").textContent = mapping ? "Output for every input" : "Contribution for every input";
    byId("resultTitle").textContent = comparing ? "Before → After" : mapping ? "Input → Output" : "Input → Added to sum";
    if (!mapping && !comparing) {
        byId("example").hidden = false;
        byId("example").querySelector("label").textContent = "Try a list of bytes";
        const input = byId("message");
        input.value = "2, 3, 4";
        input.oninput = () => {
            const items = input.value.split(",").map(s => s.trim());
            const valid = items.every(s => /^[0-9]+$/.test(s) && Number(s) <= 255);
            const total = valid ? items.reduce((sum,i) => sum + BigInt(values[Number(i)]), 0n) : 0n;
            byId("translated").textContent = valid ? String(BigInt.asUintN(64, total)) : "Enter bytes from 0 to 255";
        };
        input.oninput();
    }
    if (mapping && !comparing) {
        byId("example").hidden = false;
        const update = () => {
            const text = byId("message").value;
            byId("translated").textContent = /[^\x00-\x7f]/.test(text) ? "Use ASCII only" :
                Array.from(text, c => {
                    const value = Number(values[c.charCodeAt(0)]);
                    return value >= 32 && value <= 126 ? String.fromCharCode(value) : "⟨" + value + "⟩";
                }).join("");
        };
        byId("message").oninput = update;
        update();
    }
}

const names = {
    "+":"Add", "-":"Subtract", "*":"Multiply", "/":"Divide and round down", "%":"Take the remainder",
    "&":"Keep bits set in both numbers", "|":"Keep bits set in either number", "^":"Keep bits that differ",
    "<<":"Shift left", ">>":"Shift right", "min":"Take the smaller value", "max":"Take the larger value",
    ">":"Greater than", "<":"Less than", ">=":"At least", "<=":"At most", "==":"Equal to", "!=":"Different from"
};
const comparisons = new Set([">","<",">=","<=","==","!="]);

function explanation(nodes, n) {
    const value = i => nodes[i].values[byte];
    const {op, edges} = n;
    if (op === "load") return "Read " + display(byte) + " as " + n.literal;
    if (op === "const") return "Use the constant " + n.literal;
    if (op === "select") return "Choose the " + (value(edges.condition) === "0" ? "no" : "yes") + " result";
    const a = value(edges.left), b = value(edges.right);
    if (comparisons.has(op)) return "Is " + a + " " + names[op].toLowerCase() + " " + b + "? " + (value(n.id) === "0" ? "No" : "Yes");
    if (op === "<<" || op === ">>") {
        const bits = n.width === "u8" ? 8n : 64n;
        return names[op] + " by " + (BigInt(b) % bits) + " bits (distance modulo " + bits + ")";
    }
    let raw;
    if (op === "+") raw = BigInt(a) + BigInt(b);
    if (op === "-") raw = BigInt(a) - BigInt(b);
    if (op === "*") raw = BigInt(a) * BigInt(b);
    return names[op] + (raw !== undefined && raw !== BigInt(value(n.id)) ? " and wrap " + raw + " to " + value(n.id) : "");
}

// Follow only dependencies of the chosen value. This is a logical explanation,
// independent of the order in which a CPU evaluates operands.
function trace(p) {
    const path = [];
    function follow(i) {
        const node = p.nodes[i], e = node.edges;
        if (node.op === "select") {
            follow(e.condition);
            follow(e[p.nodes[e.condition].values[byte] !== "0"]);
        } else {
            for (const id of Object.values(e)) follow(id);
        }
        path.push(node);
    }
    follow(p.root);
    return path;
}

function walkthrough(p) {
    const list = element("ol", undefined, "trace");
    for (const n of trace(p)) {
        if (n.op === "const" && n.id !== p.root) continue;
        const item = element("li", explanation(p.nodes, n));
        const get = i => p.nodes[i].values[byte];
        let calc = formula(p.nodes, n.id, true);
        if (n.op === "select") {
            const pass = get(n.edges.condition) !== "0";
            calc = "Test #" + n.edges.condition + (pass ? " passed" : " failed") +
                ", use " + get(n.edges[pass]);
        }
        if (n.edges.left !== undefined) {
            const a = get(n.edges.left), b = get(n.edges.right);
            calc = ["min","max"].includes(n.op) ? n.op + "(" + a + ", " + b + ")" : a + " " + n.op + " " + b;
        }
        item.append(element("code", "#" + n.id + "   " + calc + " → " + get(n.id)));
        list.append(item);
    }
    return list;
}

function table(nodes) {
    const table = element("table");
    const header = table.insertRow();
    for (const text of ["ID", "Type", "Expression", "Value"]) header.append(element("th", text));
    for (const n of nodes) {
        const row = table.insertRow();
        for (const text of ["#" + n.id, n.width, formula(nodes, n.id, true), n.values[byte]]) {
            row.append(element("td", text));
        }
    }
    return table;
}

// A branch label describes only the inputs that reach this node.
function effect(n, inputs) {
    if (!inputs.length) return "Unreachable";
    const delta = BigInt(n.values[inputs[0]]) - BigInt(inputs[0]);
    if (inputs.every(i => n.values[i] === n.values[inputs[0]])) {
        const value = n.values[inputs[0]];
        return value.length <= 10 ? "Return " + value : "Fixed result";
    }
    if (inputs.every(i => BigInt(n.values[i]) - BigInt(i) === delta)) {
        if (delta === 0n) return "Keep input";
        if (delta > -100000n && delta < 100000n) return delta > 0n ? "Add " + delta : "Subtract " + (-delta);
    }
    return names[n.op]?.length <= 17 ? names[n.op] : "Calculate #" + n.id;
}

function treeModel(p) {
    let leaves = 0, depth = 0;
    function build(id, inputs, level) {
        const n = p.nodes[id];
        const node = {id, inputs, level, children:[]};
        depth = Math.max(depth, level);
        if (n.op === "select") {
            const test = p.nodes[n.edges.condition];
            const yes = inputs.filter(i => test.values[i] !== "0");
            const no = inputs.filter(i => test.values[i] === "0");
            const rule = ranges(yes).join(" or ");
            node.title = !inputs.length ? "Unreachable" : !yes.length ? "Always no" : !no.length ? "Always yes" :
                rule.length <= 17 ? rule + "?" : "Test #" + test.id;
            node.children = [build(n.edges.true, yes, level+1), build(n.edges.false, no, level+1)];
            node.x = (node.children[0].x + node.children[1].x) / 2;
            node.ref = test.id;
        } else {
            node.title = effect(n, inputs);
            node.x = 86 + 178 * leaves++;
            node.ref = id;
        }
        node.y = 107 + 112 * level;
        return node;
    }
    const root = build(p.root, domain, 0);
    const hidden = p.nodes.filter(n => n.op === "select").length - (leaves - 1);
    return {root, width:Math.max(350, leaves * 178), height:depth * 112 + 160, leaves, hidden};
}

function diagram(p, model) {
    const wrap = element("div", undefined, "drawing");
    const {root, width, height, leaves} = model;
    const svg = shape(wrap, "svg", {viewBox:"0 0 " + width + " " + height, width, height,
        role:"group", "aria-label":"Flowchart for byte " + byte});
    if (leaves > 3) svg.style.minWidth = leaves * 145 + "px";
    const label = (parent, x, y, text, fill, size=14, weight=600) =>
        shape(parent, "text", {x,y,fill,"font-size":size,"font-weight":weight,"text-anchor":"middle"}, text);
    const x = n => n.x;
    const active = n => n.inputs.includes(byte);
    const inputX = x(root);
    shape(svg, "rect", {x:inputX-70,y:7,width:140,height:34,rx:17,fill:"#103e39"});
    label(svg, inputX,29, "Input  " + display(byte), "white");
    shape(svg, "path", {d:"M"+inputX+" 41v35",stroke:green,"stroke-width":3});

    function draw(n) {
        const on = active(n), split = n.children.length > 0;
        const center = x(n), top = n.y-30;
        if (split) shape(svg,"path",{d:"M"+center+" "+(n.y+30)+"v25",fill:"none",
            stroke:on?green:"#a8bab4","stroke-width":on?3:1.6,"stroke-dasharray":on?"none":"5 4"});
        for (const [index, child] of n.children.entries()) {
            const selected = active(child), color = selected ? green : "#a8bab4";
            const a = center, b = x(child), y = n.y+55;
            shape(svg, "path", {d:"M"+a+" "+y+" H"+b+" V"+(child.y-34),
                fill:"none", stroke:color, "stroke-width":selected?3:1.6,"stroke-dasharray":selected?"none":"5 4"});
            shape(svg, "path", {d:"M"+(b-5)+" "+(child.y-38)+"h10l-5 8z",fill:color});
            const mid = (a+b)/2;
            shape(svg,"rect",{x:mid-18,y:y-10,width:36,height:20,rx:8,fill:selected?"#d1f4df":"#f2f5f4"});
            label(svg,mid,y+4,index?"No":"Yes", selected?green:"#52666b",12);
        }
        const g = shape(svg,"g",{});
        const text = n.title + " · " + n.inputs.length + " inputs";
        const detail = formula(p.nodes,n.ref);
        shape(g, "title", {}, text + " · " + detail);
        if (n.inputs.length) {
            g.setAttribute("role","button");
            g.setAttribute("tabindex","0");
            g.setAttribute("aria-label",text + ". Try byte " + n.inputs[0]);
            g.onclick = () => {
                choose(n.inputs[0]);
                byId("slider").focus({preventScroll:true});
            };
            g.onkeydown = e => {
                if (e.key === "Enter" || e.key === " ") { e.preventDefault(); g.onclick(); }
            };
        }
        const filled = on && !split;
        shape(g,"rect",{x:center-80,y:top,width:160,height:60,rx:12,
            fill:filled?"#006756":on?"#e2f6ec":"#fff",stroke:on?green:"#bdcbc8","stroke-width":on?2:1.2});
        label(g,center,top+24,n.title,filled?"white":"#173e39",14,700);
        if (filled) g.classList.add("selected-leaf");
        const info = filled ? "→ " + p.nodes[n.id].values[byte] :
            n.inputs.length + (n.inputs.length === 1 ? " input" : " inputs") + " · #" + n.ref;
        label(g,center,top+44, info,filled?"#e5fff2":"#475f5a",12,500);
        for (const child of n.children) draw(child);
    }
    draw(root);
    return wrap;
}

function calculation(p) {
    const stack = element("div", undefined, "calculation");
    const value = i => p.nodes[i].values[byte];
    const chip = i => {
        const node = p.nodes[i];
        const from = node.op === "load" ? "Input" : node.op === "const" ? "Constant" : "Step #" + i;
        return element("span", from + " · " + value(i));
    };
    for (const n of trace(p)) {
        const row = element("div", undefined, "operation");
        if (n.op === "load" || n.op === "const") {
            if (n.id !== p.root) continue;
            row.append(chip(n.id));
        } else if (n.op === "select") {
            const pass = value(n.edges.condition) !== "0";
            row.append(chip(n.edges.condition), chip(n.edges[pass]));
        } else {
            row.append(chip(n.edges.left), chip(n.edges.right));
        }
        const block = element("div", undefined, "block");
        block.append(row, element("div", "↓", "arrow"), element("b", explanation(p.nodes,n)),
                     element("div", "↓", "arrow"), element("div", "Step #" + n.id + "  →  " + value(n.id), "answer"));
        stack.append(block);
    }
    return stack;
}

function flow(p, model, section) {
    if (model.leaves === 1) {
        section.append(calculation(p));
        return;
    }
    section.append(diagram(p, model));
    const note = element("div","Solid lines follow this input. Select a box to try its first byte.", "caption");
    if (model.hidden) {
        note.append(element("p","This chart omits " + model.hidden + (model.hidden === 1 ?
            " choice inside a calculation." : " choices inside calculations.")));
        const link = element("button","Follow the selected steps");
        link.onclick = () => byId("explain").click();
        note.append(link);
    }
    section.append(note);
}

// Plot one sample per input. The marker uses the same scale as the dots.
// Only plotted heights are approximate. All displayed values stay exact.
function plot() {
    const graph = byId("graph");
    const svg = shape(graph,"svg",{viewBox:"0 0 420 224", role:"img",
        "aria-label":"All 256 input bytes. Use the input slider to inspect exact values."});
    const max = outputs.flat().reduce((m,v) => BigInt(v) > m ? BigInt(v) : m, 1n);
    const left = max > 99999n ? 82 : 47;
    if (max > 9007199254740991n) {
        byId("summary").append(" Large values can overlap on this scale. See the exact numbers above.");
    }
    const span = 400-left, x = i => left + i*span/255;
    const y = v => 193 - Number(v)/Number(max)*167;
    const tick = (a,b,text,align) => shape(svg,"text",{x:a,y:b,"font-size":12,fill:"#52666b","text-anchor":align},text);
    const ticks = new Set([0n, max/2n, max]);
    for (const v of ticks) {
        shape(svg,"line",{x1:left,x2:400,y1:y(v),y2:y(v),stroke:"#dce4e1"});
        tick(left-7,y(v)+4,v>99999n ? "≈"+Number(v).toExponential(1) : String(v),"end");
    }
    for (const i of [0,64,128,192,255]) tick(x(i),214,i,"middle");
    const key = (name,color) => {
        const item = element("span",name);
        item.style.setProperty("--dot",color);
        byId("legend").append(item);
    };
    if (comparing) {
        key("Before", orange); key("After", green);
        for (const i of report.changes) {
            shape(svg,"rect",{x:x(i)-.8,y:22,width:1.6,height:175,fill:"#ffdbbd"});
        }
    } else if (mapping) {
        key("Changed", green); key("Unchanged", gray);
    } else key("Added to sum", green);
    const color = (k,i) => comparing ? (k ? green : orange) : (mapping && outputs[k][i] === String(i) ? gray : green);
    outputs.forEach((values,k) => {
        for (const i of domain) {
            shape(svg,"circle",{cx:x(i),cy:y(values[i]),r:comparing && !k ? 2.9 : 1.8,fill:color(k,i)});
        }
    });
    const marker = shape(svg,"g",{});
    shape(marker,"line",{y1:18,y2:194,stroke:"#193c39","stroke-dasharray":"3 3"});
    const points = outputs.map((_,k) => shape(marker,"circle",{cx:0,r:comparing && !k ? 8 : 5,stroke:"white","stroke-width":1.6}));
    svg.onclick = event => {
        const point = new DOMPoint(event.clientX,event.clientY).matrixTransform(svg.getScreenCTM().inverse());
        choose(Math.max(0,Math.min(255,Math.round((point.x-left)*255/span))));
    };
    return () => {
        marker.setAttribute("transform","translate("+x(byte)+" 0)");
        points.forEach((point,k) => {
            point.setAttribute("cy",y(outputs[k][byte]));
            point.setAttribute("fill",color(k,byte));
        });
    };
}

function outcome(p) {
    const path = trace(p);
    const final = path.filter(n => n.op !== "select").at(-1);
    const result = final.values[byte];
    const label = mapping ? "Output" : "Contribution";
    if (final.op === "load") return "The selected result is the original byte.";
    if (final.op === "const") return label + " is the constant " + result + ".";
    if (comparisons.has(final.op)) return explanation(p.nodes,final) + ". " + label + " is " + result + ".";
    const a = p.nodes[final.edges.left].values[byte], b = p.nodes[final.edges.right].values[byte];
    const expr = ["min","max"].includes(final.op) ? final.op+"("+a+", "+b+")" : a+" "+final.op+" "+b;
    return explanation(p.nodes,final) + ". " + expr + " → " + result + ".";
}

function draw() {
    byId("byte").value = byId("slider").value = byte;
    for (const id of ["flow","steps","explain","replay","memory","optimize"]) byId(id).setAttribute("aria-pressed",view === id);
    for (const button of document.querySelectorAll("button[data-byte]")) {
        button.setAttribute("aria-pressed", Number(button.dataset.byte) === byte);
    }
    moveMarker();
    const format = value => mapping ? display(value) : value;
    const before = comparing ? format(outputs[0][byte]) : display(byte);
    const after = format(outputs.at(-1)[byte]);
    byId("values").replaceChildren(element("div",before),element("span","→"),element("strong",after));
    byId("reason").textContent = comparing ? "Input " + display(byte) + (outputs[0][byte] === outputs[1][byte] ?
        " gives the same result in both versions." : " gives different results in these versions.") : outcome(programs[0]);
    byId("charts").replaceChildren();
    programs.forEach((p,k) => {
        const section = element("section",undefined, view === "flow" && models[k].leaves > 1 ? "" : "panel");
        if (comparing) section.append(element("h2",(k ? "After" : "Before") + " · " + format(outputs[k][byte])));
        if (view === "replay") replay(p,section);
        else if (view === "memory") memory(p,section);
        else if (view === "optimize") simplification(p,section);
        else if (view === "steps") {
            section.append(element("p","All operands, including unselected alternatives. # identifies a step in this expression."));
            section.append(table(p.nodes));
        } else if (view === "explain") {
            section.append(element("p","Only the steps needed to explain this result are shown."));
            section.append(walkthrough(p));
        } else flow(p, models[k], section);
        byId("charts").append(section);
        const leaf = section.querySelector(".selected-leaf");
        if (leaf) {
            const area = section.querySelector(".drawing");
            const target = leaf.getBoundingClientRect(), viewport = area.getBoundingClientRect();
            if (target.right > viewport.right) area.scrollLeft = target.right - viewport.right + 12;
        }
    });
}

function choose(n) {
    if (Number.isInteger(n) && n >= 0 && n <= 255) {
        byte = n;
        draw();
    }
}

function shortcut(id,n) {
    const button = element("button",display(n));
    if (id === "changes") button.textContent = "Byte " + n + " · " + outputs[0][n] + " → " + outputs[1][n];
    button.dataset.byte = n;
    button.onclick = () => choose(n);
    byId(id).append(button);
}

function source(p,k) {
    const section = element("section",undefined,"source");
    const name = comparing ? (k ? "After" : "Before") : "Original source";
    section.append(element("div",name + " · main · line " + p.line,"tag"),element("pre",p.source.trimEnd()));
    const reads = p.input + " is the input byte. ";
    const mode = mapping ? "Each result is written to " + p.output + ". Arithmetic wraps modulo 256." :
        "The byte widens to 64 bits before arithmetic. Contributions add modulo 2⁶⁴.";
    section.append(element("p", reads + mode));
    if (p.source.includes("?")) section.append(element("p","In test ? a : b, a is chosen when the test succeeds and b otherwise."));
    byId("sources").append(section);
}

describe();
const models = programs.map(treeModel);
const moveMarker = plot();
programs.forEach(source);
byId("fingerprints").textContent = programs.map((p,i) => "Source " + (i+1) + " SHA-256 " + p.sha256)
    .concat(["parser","evaluator","generator","renderer"].map(name => name + " SHA-256 " + report[name+"_sha256"])).join("\n");
for (const n of report.changes) shortcut("changes",n);
for (const n of [33,65,82,127]) shortcut("samples",n);
byId("byte").onchange = e => { choose(e.target.valueAsNumber); e.target.value = byte; };
byId("slider").oninput = e => choose(e.target.valueAsNumber);
for (const id of ["flow","steps","explain","replay","memory","optimize"]) byId(id).onclick = () => { view = id; draw(); };
draw();
