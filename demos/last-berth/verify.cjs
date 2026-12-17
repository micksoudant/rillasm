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
 // Freeze the wall clock for precise frame-by-frame control of live encounters.
 await p.clock.install({time:new Date('2026-01-01T10:00:00Z')})
 await p.clock.pauseAt(new Date('2026-01-01T10:00:02Z'))
 const wait=async n=>p.evaluate(n=>{game.steps(n);game.paint(0)},n)
 const status=async n=>assert.equal(await p.evaluate(()=>game.status()),n)
 await p.goto(file+'?seed=17')
 assert.equal(await p.evaluate(()=>game.verifyRules()),65620)
 assert.equal(await p.evaluate(()=>game.verifyPigment()),65536)
 await shot('start')
 await click(400,636);await status(41);await wait(48);await shot('sea')
 await p.keyboard.down('d');await wait(90);await p.keyboard.up('d')
 await shot('turn')
 await press('2');await status(4);await press('p');await status(84);await shot('pause')
 await press('p5');await status(41);await press('1')
 await click(153,144);await shot('plan')
 await click(945,551);await status(3);await shot('course')
 await press('1');await status(4)
 await click(950,645);await wait(90);await p.keyboard.press('Space');await wait(12)
 await shot('fire');await wait(145);await shot('warning');await wait(23)
 await press('12');await wait(120)
 await p.keyboard.down('a');await wait(30);await p.keyboard.up('a');await wait(60)
 await press('1');await wait(60);await status(5);await shot('learn')
 await check(17,'11113.90;1.180;12.120;b.30;a.60;1.30;')
 await press('1');await shot('chart');await press('1');await shot('pier')
 await press('13');await status(11);await shot('deck')
 await click(332,405);await wait(71);await status(31)
 await press('11');await shot('talk');await press('33111');await status(6);await shot('rescue')
 await press('21123');await status(11);await shot('crew')
 await press('2');await wait(80);await status(31);await press('2');await shot('skills')
 await press('33111');await status(4);await press('3');await wait(90);await press('1');await wait(180)
 await press('12');await wait(30);await press('4');await wait(10);await shot('storm')
 await wait(50);await press('3');await wait(90);await shot('home')
 const good='11113.90;1.180;12.120;b.30;a.60;1.30;11111121121113.90;1.180;12.30;4.60;3.29;'
 await check(17,good)
 await press('1111');await wait(3000);await status(9);await shot('defeat')
 const loss=await p.evaluate(()=>read(game.historyText()))
 await check(17,loss);await press('1');await check(17,'1')
 const cases=[good,loss,'1111.220;b.120;','1111.220;3.60;']
 const extra=require('fs').readFileSync('native.log','utf8').split('\n').filter(l=>l.startsWith('1 11113.')&&l.includes('screen=9')).map(l=>l.split(' ')[1])
 assert.equal(extra.length,3)
 let count=0
 for(let seed of [0,1,3,7,17,100,4815,4294967295]){
 for(let log of seed===1?cases.concat(extra):cases){
 let result=await p.evaluate(([seed,log])=>{
 game.launch(seed,1)
 new Uint8Array(game.memory.buffer,game.payload()).set(new TextEncoder().encode(log+'\0'))
 if(!game.runLog())throw Error('rejected '+log)
 return game.summary()>>>0
 },[seed,log])
 assert.equal(result,reference(seed,log));count++
 }}
 record(count,'cross-platform headless matches')
 await p.emulateMedia({reducedMotion:'no-preference'})
 await p.goto(file)
 await press('111');await wait(1100);await status(4)
 await press('p');await wait(500);await status(84)
 await p.clock.resume()
 for(let sample=0;sample<3;sample++)record(await p.evaluate(good=>{
 game.launch(7,1)
 game.paint(0)
 new Uint8Array(game.memory.buffer,game.payload()).set(new TextEncoder().encode(good+'\0'))
 let t=performance.now(),a=game.loadTest(1e6),t1=performance.now(),b=game.replays(1000),t2=performance.now()
 game.launch(17,1)
 for(let m of '1111')game.key(+m)
 game.paint(0)
 let c=canvas.getContext('2d')
 c.getImageData(0,0,1,1)
 let t3=performance.now()
 for(let i=0;i<100;i++){game.paint(1/60);c.getImageData(0,0,1,1)}
 return {kernelMs:t1-t,a,simulationMs:t2-t1,b:b>>>0,cold:t3-t2,warm:(performance.now()-t3)/100}
 },good))
 assert.deepEqual(errors,[])
 record('Offline Chromium input and replay tests passed. No page errors or external requests.')
 require('fs').writeFileSync('browser.log',report.join('\n')+'\n')
 }finally{await b.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
