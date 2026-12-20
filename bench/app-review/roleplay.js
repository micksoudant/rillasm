// Included only for the matching Last Berth example. No scores or telemetry.
const brief = byId("brief");
const startButton = byId("beginCase");
const timing = byId("timing");
const timingHome = timing.parentNode;
const originalPosition = timing.nextSibling;
let previous;

function action(label, handler, secondary=false) {
    const button = item("button", label, secondary ? "secondary" : "");
    button.type = "button";
    button.onclick = handler;
    return button;
}

function scene(stage, title, prompt) {
    const header = item("div","","inline caseHeader");
    header.append(item("span","The Last Berth · Simulated review · " + stage,"tag"),
                  action("Exit to explorer", closeCase, true));
    const heading = item("h1", title);
    heading.tabIndex = -1;
    const controls = item("div","","inline");
    const feedback = item("p","");
    feedback.id = "feedback";
    feedback.setAttribute("role","status");
    brief.replaceChildren(header, heading, item("p",prompt), controls, feedback);
    heading.focus({preventScroll:true});
    brief.scrollIntoView({block:"nearest"});
    return controls;
}

function resetLayout() {
    timingHome.insertBefore(timing, originalPosition);
}

function closeCase() {
    resetLayout();
    brief.hidden = true;
    byId("intro").hidden = false;
    historyStack.splice(0, historyStack.length, ...previous.history);
    show(previous.name,false);
    startButton.focus();
}

function beginCase() {
    if (brief.hidden) previous = {name:current, history:[...historyStack]};
    resetLayout();
    historyStack.length = 0;
    byId("intro").hidden = true;
    brief.hidden = false;
    show("strike",false);
    const controls = scene("1 of 3", "Would you approve a combat rewrite?",
        "You’re the game designer on release duty. A teammate says, “Players report stuttering in battles. Let’s rewrite strike.” Start at strike. Which function uses it to update a real duel? Explore the Used by column, then confirm your selection.");
    const confirm = action("", () => {
        if (current === "duelTick") return damage();
        byId("feedback").textContent = current === "loadTest" ?
            "loadTest adds up synthetic examples. Go back to strike and look for the function that changes the ship’s hull." :
            "Find the caller that updates g.hp or g.foe. Use Reset view to return to strike.";
    });
    confirm.id = "confirmSymbol";
    controls.append(confirm, action("Reset view", () => show("strike"),true));
    syncSelection();
}

function syncSelection() {
    const confirm = byId("confirmSymbol");
    confirm.disabled = current === "strike";
    confirm.textContent = confirm.disabled ? "Select a caller below" : "Choose " + current;
    byId("feedback").textContent = "";
}

function damage() {
    show("one_strike");
    const controls = scene("2 of 3","Check the damage report",
        "You found duelTick. It calls strike, which uses one_strike for a single hit. The ship has 18 hull. An enemy attacks with 14 power against 8 guard. How much hull remains? The rule is visible below.");
    const form = item("form","","inline");
    const input = document.createElement("input");
    input.type = "number";
    input.placeholder = "Hull left";
    input.min = 0;
    input.max = 18;
    input.required = true;
    input.setAttribute("aria-label","Remaining hull");
    const check = item("button","Check hull");
    form.onsubmit = event => {
        event.preventDefault();
        if (input.valueAsNumber === 12) return verdict();
        byId("feedback").textContent = input.valueAsNumber === 6 ?
            "Six is the damage. Subtract it from the ship’s starting hull." :
            "Guard absorbs up to 8 of the 14 power. Only the remaining power damages the hull.";
    };
    form.append(input, check, action("Show hint", () => {
        show("one_strike");
        byId("feedback").textContent = "min(a,b) takes the smaller value. The inner min limits blocked damage. The outer min keeps the hull from going below zero.";
    },true));
    controls.append(form);
}

function verdict() {
    const controls = scene("3 of 3","What would you tell the team?",
        "The ship has 12 hull left. Guard blocked 8 and the hit dealt 6. Your teammate points to rill_strike in the heatmap below. Does that evidence justify rewriting the combat rule to fix the stutter?");
    brief.after(timing);
    controls.append(action("Approve the rewrite", () => conclude(true)),
                    action("Request a frame profile", () => conclude(false)));
}

function conclude(approved) {
    const controls = scene("Debrief", approved ? "The rewrite needs stronger evidence" : "You found the missing evidence",
        "The heatmap times rill_strike on arrays. In combat, duelTick uses strike and its single-hit helper one_strike. Neither the diagram nor the array measurements tell us how much time a frame spends on damage. Reproduce the stutter, measure tick and render separately, then investigate the slow path.");
    controls.append(action("Inspect paint", () => {
        closeCase();
        show("paint");
        byId("network").scrollIntoView({block:"center"});
    }), action("Play again",beginCase,true));
}

document.addEventListener("selection-changed", () => {
    if (byId("confirmSymbol")) syncSelection();
});
startButton.hidden = false;
startButton.onclick = beginCase;
if (start_case) beginCase();
