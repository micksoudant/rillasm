// Each visible event is counted separately, including the final newline of tool replies.
const {getEncoding} = require("js-tiktoken");
const prompt = require("fs").readFileSync(__dirname + "/prompt","utf8").trimEnd();
const events = require("./events.json");
const feedback = require("./feedback.json");
const costs = {};
for (const name of ["o200k_base","cl100k_base"]) {
    const enc = getEncoding(name);
    const count = text => enc.encode(text).length;
    costs[name] = events.map((log,i) => {
        const instruction = count(prompt.replace("ID",String(i+1)));
        const commands = log.reduce((sum,e) => sum + count(e.request),0);
        const replies = log.reduce((sum,e) => sum + count(e.reply),0);
        const recovery = instruction + commands + replies;
        const comment = count(feedback[i]);
        const line = log.at(-1).request.split("'")[1];
        return {id:i+1, instruction, commands, replies, recovery, comment, total:recovery+comment,
            submittedLine:count(line)};
    });
}
console.log(JSON.stringify(costs,null,2));
