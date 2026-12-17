const {chromium}=require('playwright')
const {execFileSync}=require('child_process')
const assert=require('node:assert/strict')
const path=require('path')
const {pathToFileURL}=require('url')
process.chdir(path.join(__dirname,'../../bin/last-berth'))
let report=[]
function record(...args){console.log(...args); report.push(args.map(x=>typeof x==='object'?JSON.stringify(x):String(x)).join(' '))}
const file=pathToFileURL(path.resolve('The Last Berth.html')).href
function reference(seed,seq){
 let s=execFileSync('./berth',['--replay',String(seed),seq],{encoding:'utf8'}).trim()
 return parseInt(s.split(' ')[2],16)
}
;(async()=>{
 const b=await chromium.launch({executablePath:process.env.CHROMIUM||'/usr/bin/chromium',headless:true})
 try{
 let errors=[]
 const p=await b.newPage({viewport:{width:960,height:540},offline:true,reducedMotion:'reduce'})
 p.on('pageerror',e=>{console.error(e);errors.push(e.message)})
 p.on('request',r=>{if(!r.url().startsWith('file:'))errors.push(r.url())})
 const press=async keys=>{for(let k of keys)await p.keyboard.press(k==='8'?'Space':k)}
 const click=(x,y)=>p.mouse.click(x*.75,y*.75)
 const shot=name=>p.screenshot({path:'web-'+name+'.png'})
 const check=async(seed,seq)=>{
 let [log,d]=await p.evaluate(()=>[read(game.historyText()),game.summary()>>>0])
 assert.equal(log,seq)
 assert.equal(d,reference(seed,seq))
 record(seed,log,d.toString(16))
 }
 await p.goto(file+'?seed=17')
 await shot('start')
 assert.equal(await p.evaluate(()=>game.verifyRules()),65620)
 await click(188,566);await click(145,147);await shot('plan')
 await click(1032,553);await shot('battle')
 await press('4133');await shot('reload')
 await press('21');await shot('learn')
 await click(325,542);await shot('parcel')
 await click(788,511);await shot('pier')
 await press('111');await shot('rescue')
 await press('2112');await shot('crew')
 await press('11');await shot('gate')
 await press('32141');await shot('home')
 await check(17,'11111321111111211211132141')
 await press('1');await check(17,'1')
 await press('11'+'1111'+'1'+'11'+'11'+'2'+'112'+'11'+'1');await shot('lost')
 await check(17,'1111111111111121121111')
 await p.goto(file+'?seed=1')
 await press('111'+'1321'+'2'+'11'+'11'+'111');await shot('apprentice')
 await press('22'+'11'+'321431211')
 await check(1,'1111'+'1321'+'2'+'11'+'111'+'111'+'22'+'111'+'321431211')
 const cases=['11111321111111211211132141','111113212111112112111321431211','1111111111111121121111','11111321111111211211111']
 let count=0
 for(let seed of [0,1,3,17,100,4815,4294967295]){
 for(let log of cases){
 let result=await p.evaluate(([seed,log])=>{
 game.launch(seed,1)
 for(let m of log)if(!game.step(+m))throw Error('rejected '+log)
 return game.summary()>>>0
 },[seed,log])
 assert.equal(result,reference(seed,log));count++
 }}
 record(count,'cross-platform headless matches')
 await p.emulateMedia({reducedMotion:'no-preference'})
 await p.goto(file+'?seed=17')
 await press('1118')
 await press('18382818'+'111'+'118'+'2112'+'118'+'3828184818')
 await check(17,cases[0])
 await p.goto(file+'?seed=17')
 await press('m1111321111m11')
 await p.mouse.move(1020*.75,550*.75)
 await p.mouse.down()
 await p.waitForFunction(()=>read(game.historyText())==='11111321111111')
 await p.mouse.up()
 await check(17,'11111321111111')
 await p.goto(file)
 await press('111')
 // A skip press must not become an attack on release across a transition.
 await p.mouse.move(1020*.75,560*.75)
 await p.mouse.down()
 await p.waitForFunction(()=>read(game.historyText())==='1111')
 await p.mouse.up()
 await check(7,'1111')
 await press('1')
 await p.waitForTimeout(1200)
 await press('3')
 await check(7,'111113')
 await p.keyboard.press('m')
 for(let sample=0;sample<3;sample++)record(await p.evaluate(()=>{
 game.launch(7,1)
 game.paint(0)
 let t=performance.now(),a=game.loadTest(1e6),t1=performance.now(),b=game.replays(1e5),t2=performance.now()
 game.launch(17,1)
 for(let m of '1111')game.step(+m)
 game.paint(0)
 let c=canvas.getContext('2d')
 c.getImageData(0,0,1,1)
 let t3=performance.now()
 for(let i=0;i<100;i++){game.paint(0);c.getImageData(0,0,1,1)}
 return {kernelMs:t1-t,a,simulationMs:t2-t1,b:b>>>0,cold:t3-t2,warm:(performance.now()-t3)/100}
 }))
 assert.deepEqual(errors,[])
 record('Offline Chromium input and replay tests passed. No page errors or external requests.')
 require('fs').writeFileSync('browser.log',report.join('\n')+'\n')
 }finally{await b.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
