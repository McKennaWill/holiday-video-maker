// Plays the built quiz on a small phone: node test_page.js DIR   (DIR holds index.html; pictures go to DIR/check)
const path=require('path'),fs=require('fs'),assert=require('assert'),{chromium}=require('playwright');
(async()=>{
const dir=path.resolve(process.argv[2]),shots=path.join(dir,'check'),url='file://'+path.join(dir,'index.html');fs.mkdirSync(shots,{recursive:true});
const b=await chromium.launch(),c=await b.newContext({viewport:{width:360,height:680},hasTouch:true,isMobile:true,deviceScaleFactor:2}),p=await c.newPage(),errs=[];
p.on('pageerror',e=>errs.push(e.message));await p.goto(url);
const D=JSON.parse(await p.locator('#data').textContent()),pts=xs=>xs.reduce((n,x)=>n+D.points[x.level],0);
const shot=async n=>{await p.waitForTimeout(150);const w=await p.evaluate(()=>document.documentElement.scrollWidth);assert(w<=360,`${n} is ${w}px wide`);
 const small=await p.$$eval('button,nav a',e=>e.filter(x=>x.getBoundingClientRect().height<44).length);assert.equal(small,0,n+' has small buttons');await p.screenshot({path:path.join(shots,n+'.png')})};
await shot('1-start');await p.click('[data-go=find]');
for(const f of D.find)await p.click('#'+f.id);
await p.click('#'+D.find[0].id);                                        // tapping again takes it back
let want=pts(D.find.slice(1));assert((await p.textContent('#tally')).includes(`for ${want} points`));
await p.evaluate(()=>scrollTo(0,0));await shot('2-find');
await p.click('nav a[href="#recall"]');assert.equal(await p.locator('.opt').count(),0,'Game 2 must start closed');await shot('3-closed');await p.click('[data-open]');
for(const [i,q] of D.recall.entries()){const right=i%4!==1,pick=right?q.answer:q.options.find(o=>o!==q.answer);
 await p.locator('.opt').nth(q.options.indexOf(pick)).click();if(right)want+=D.points[q.level];
 assert.equal(await p.locator('.opt.right').count(),1);assert.equal(await p.locator('.opt.wrong').count(),right?0:1);
 if(i<2)await shot('4-'+(right?'right':'wrong'));
 if(i===5){await p.reload();assert.equal(await p.locator('.opt.right').count(),1,'progress must survive a reload')}
 await p.click('[data-next]')}
await p.click('[data-go=score]');assert.equal(+(await p.textContent('.num')),want);await shot('5-score');
await p.click('[data-ask]');await p.click('[data-keep]');assert.equal(+(await p.textContent('.num')),want);
await p.click('[data-ask]');await p.click('[data-wipe]');await p.click('nav a[href="#score"]');assert.equal(+(await p.textContent('.num')),0);
assert.deepEqual(errs,[]);await b.close();console.log('PLAY_OK whole quiz played, score',want,'as expected; look at the pictures in',shots);
})().catch(e=>{console.error('FAILED',e.message);process.exit(1)});
