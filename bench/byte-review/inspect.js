// Logical replay uses only the checked tables. It cannot observe machine execution.
function replay(p, panel) {
    const path = trace(p);
    let at = 0;
    const toolbar = element("div", undefined, "inline");
    const back = element("button","← Back"), next = element("button","Next →");
    const counter = element("b");
    const slider = element("input");
    slider.type = "range";
    slider.setAttribute("aria-label","Logical step");
    slider.min = 0;
    slider.max = path.length - 1;
    const stage = element("div",undefined,"block");
    const known = element("div",undefined,"operation");
    function step(index) {
        at = index;
        slider.value = at;
        back.disabled = at === 0;
        next.disabled = at === path.length-1;
        counter.textContent = "Step " + (at+1) + " of " + path.length;
        const node = path[at];
        const deps = Object.values(node.edges);
        const inputs = element("div",undefined,"operation");
        const done = path.slice(0,at);
        for (const n of done.filter(n => deps.includes(n.id))) {
            inputs.append(element("span","#" + n.id + " · " + n.values[byte]));
        }
        stage.replaceChildren(element("div",explanation(p.nodes,node)),inputs,
            element("div","↓","arrow"),
            element("div",(next.disabled ? "Result" : "#" + node.id) + " · " + node.values[byte],"answer"));
        known.replaceChildren(...path.slice(0,at+1).map(n => element("span","#" + n.id + " = " + n.values[byte])));
    }
    back.onclick = () => step(at-1);
    next.onclick = () => step(at+1);
    slider.oninput = () => step(slider.valueAsNumber);
    toolbar.append(back,counter,next);
    panel.append(element("p","Follow the selected dependencies for byte " + byte + ". This order explains the value. The CPU may evaluate other operands too."),
        toolbar,slider,stage,element("h3","Values so far"),known);
    step(0);
}

function memory(p, panel) {
    const input = element("input");
    input.value = [byte,65,33,255,0,127].join(", ");
    input.setAttribute("aria-label","Buffer bytes");
    const grid = element("div");
    const status = element("p");
    const bar = element("div",undefined,"inline");
    const back = element("button","Undo byte"), next = element("button","Process byte"), finish = element("button","Finish");
    const values = p.nodes[p.root].values;
    let data, processed;
    function buffer(label, bytes) {
        const cells = element("div",undefined,"cells");
        for (const [i,v] of bytes.entries()) {
            const cell = element("div",undefined,"cell");
            cell.append(element("small","+"+i),element("b",v));
            if (i === processed) cell.classList.add("cursor");
            if (v === "·") cell.classList.add("pending");
            cells.append(cell);
        }
        grid.append(element("h3",label),cells);
    }
    function drawMemory(count) {
        processed = count;
        grid.replaceChildren();
        back.disabled = !count;
        finish.disabled = next.disabled = count === data.length;
        status.textContent = count + " of " + data.length + " bytes processed" +
            (count === data.length ? " · complete" : " · next read at offset +" + count);
        buffer("Input · unchanged", data);
        if (p.mode === "map") {
            buffer("Output · dots mark unwritten bytes",data.map((v,i) => i<count ? values[v] : "·"));
        } else {
            const total = data.slice(0,count).reduce((acc,v) => BigInt.asUintN(64,acc+BigInt(values[v])),0n);
            const bytes = Array.from({length:8},(_,i) => String(Number((total >> BigInt(8*i)) & 255n)));
            grid.append(element("h3","Running sum · "+total), element("code",bytes.join("  ")),
                element("p","Eight bytes, least significant first. This shows the numeric value. Physical stores may differ."));
        }
        if (count) {
            const v = data[count-1];
            grid.append(element("p","Last input at +" + (count-1) + " · " + v + " → " + values[v]));
        }
    }
    input.oninput = () => {
        const fields = input.value.trim() ? input.value.split(",").map(s => s.trim()) : [];
        if (fields.length>32 || fields.some(s => !/^\d+$/.test(s) || Number(s)>255)) {
            grid.replaceChildren();
            back.disabled = finish.disabled = next.disabled = true;
            status.textContent = "Enter up to 32 decimal bytes from 0 to 255.";
            return;
        }
        data = fields.map(Number);
        drawMemory(0);
    };
    next.onclick = () => drawMemory(processed+1);
    back.onclick = () => drawMemory(processed-1);
    finish.onclick = () => drawMemory(data.length);
    bar.append(back,next,finish);
    panel.append(element("p","Edit this separate example buffer. Offsets count bytes from zero. These are logical values. Vectorized code may process many bytes together."),
        input,bar,status,grid);
    input.oninput();
}

function simplification(p, panel) {
    const earlier = p.before || p;
    const operations = graph => graph.nodes.filter(n => n.edges.left !== undefined || n.op === "select").length;
    const old = operations(earlier), current = operations(p);
    panel.append(element("h2", p.before ? "Same results for all 256 inputs" : "No change in this pass"),
        element("p","Checked expressions after parser normalization. Division and remainder by powers of two may already be rewritten."));
    for (const [label,graph,count] of [["Before",earlier,old],["After",p,current]]) {
        const box = element("div",undefined,"rewrite");
        const bar = element("div");
        bar.style.width = (100*count/Math.max(1,old,current)) + "%";
        box.append(element("b",label+" · "+count+" operator"+(count===1?"":"s")),bar,
            element("code",formula(graph.nodes,graph.root)),
            element("p","At byte "+byte+" → "+graph.nodes[graph.root].values[byte]));
        panel.append(box);
    }
    if (p.before) {
        const a = earlier.nodes[earlier.root], b = p.nodes[p.root];
        const rule = a.op === "select" && comparisons.has(b.op) ?
            "The result is a comparison. The explicit choice is gone." :
            a.op === "select" && b.op !== "select" ? "The outer choice disappeared." :
            "The compiler rewrote the expression shown above.";
        panel.append(element("p",rule+" The report generator compared both result tables from Rust."));
    }
    panel.append(element("p","Counts exclude loads and literals. They do not predict machine instruction counts or runtime."));
}
