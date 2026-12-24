'use strict';
// Offline interaction timing, using real input events in the generated app.
// The first completed animation frame plus a second frame are a paint proxy,
// not a measurement of the monitor or the OS input queue.
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const {createHash}=require('node:crypto');
const {readFileSync,mkdirSync,writeFileSync}=require('node:fs');
const {resolve}=require('node:path');
const {pathToFileURL}=require('node:url');
const {tokenize}=require('../lib/prose');
const fixtures=require('./fixtures/generated.json');
const sha=d=>createHash('sha256').update(d).digest('hex');
function sample(n){
  const prose=fixtures.map(x=>x.text).join('\n\n');
  const raw=prose.repeat(1+Math.ceil(n/tokenize(prose).length));
  const w=Array.from(raw.matchAll(/[\p{L}\p{N}]+(?:['’][\p{L}\p{N}]+)*/gu))[n-1];
  return raw.slice(0,w.index+w[0].length)+'.';
}
const median=arr=>arr.slice().sort((a,b)=>a-b)[Math.ceil(arr.length/2)-1];
async function run(){
  const app=resolve('dist','Paper Lens.html');
  const browser=await chromium.launch({headless:true,executablePath:process.env.EDGE_EXE||undefined,
    args:['--disable-background-networking','--disable-sync','--no-first-run']});
  const errors=[],external=[],records=[];
  try{
    const c=await browser.newContext({offline:true,viewport:{width:1430,height:960}});
    await c.route(/^https?:/,r=>{external.push(r.request().url());return r.abort();});
    for(const words of [129,2000,8409,32000]){
      const p=await c.newPage();
      let workers=0;
      p.on('pageerror',e=>errors.push(e.message));
      p.on('worker',()=>{workers++;});
      await p.goto(pathToFileURL(app).href);
      await p.locator('#draft').waitFor();
      await p.evaluate(()=>{
        const area=document.querySelector('#draft'),status=document.querySelector('#computing');
        let k=0;
        window.records=[];
        window.nextTrial=()=>window.records.push({sync:0,total:0,maxFrameGap:0,frames:0,complete:false,events:0});
        window.nextTrial();
        let start=0,previous=0;
        let previousValue=area.value;
        area.addEventListener('input',e=>{
          const current=++k,received=performance.now();
          const result=window.records.at(-1);
          if(previousValue!==area.value)result.changed=(result.changed||0)+1;
          previousValue=area.value;
          result.input=e.inputType;
          if(result.events===0)previous=start=received;
          result.events++;
          result.complete=false;
          window.addEventListener('input',()=>{result.sync+=performance.now()-received;},{once:true});
          function tick(){
            if(k!==current)return;
            const now=performance.now();
            result.maxFrameGap=Math.max(result.maxFrameGap,now-previous);
            previous=now;
            result.frames++;
            if(status.hidden&&!document.querySelector('#scroller').hidden){
              requestAnimationFrame(()=>{
                if(k!==current)return;
                result.total=performance.now()-start;
                result.complete=true;
              });
            }else requestAnimationFrame(tick);
          }
          requestAnimationFrame(tick);
        },true);
      });
      const t=sample(words);
      const ready=async i=>{
        try{await p.waitForFunction(n=>window.records[n]?.complete,i,{timeout:45000});}
        catch(e){
          console.error(i,errors,await p.evaluate(()=>({state:window.records,status:document.querySelector('#computing').textContent,
            shown:!document.querySelector('#scroller').hidden,chars:document.querySelector('#draft').value.length,
            counts:document.querySelector('#counts').textContent})));
          throw e;
        }
      };
      const initial=await p.inputValue('#draft');
      await p.fill('#draft',t);await ready(0);
      await p.click('#undo');
      const restored=await p.inputValue('#draft')===initial;
      assert.ok(restored,'Undo must restore the original document after a multi-line input.');
      await p.click('#redo');
      await p.waitForFunction(()=>document.querySelector('#computing').hidden);
      assert.equal(await p.inputValue('#draft'),t);
      console.log('one-step undo',words,restored,await p.evaluate(()=>window.records[0]));
      const original=await p.textContent('#counts');
      assert.match(original,/word/);
      await p.locator('#draft').evaluate(n=>{n.focus();n.setSelectionRange(n.value.length,n.value.length);});
      for(let i=1;i<=10;i++){
        await p.evaluate(()=>window.nextTrial());
        if(i%2)await p.keyboard.insertText(' trace');
        else await p.keyboard.press('Control+Backspace');
        await ready(i);
        const input=await p.inputValue('#draft');
        assert.equal(input.trimEnd(),t+(i%2?' trace':''));
        if(!(i%2))assert.equal(await p.textContent('#counts'),original);
        else assert.notEqual(await p.textContent('#counts'),original);
        if(!(i%2))await p.locator('#draft').evaluate(n=>n.setSelectionRange(n.value.trimEnd().length,n.value.length));
      }
      const [load,...edits]=await p.evaluate(()=>window.records);
      assert.equal(edits.length,10);
      assert.ok(edits.every(v=>Number.isFinite(v.sync)&&v.complete&&v.total>v.sync));
      if(words>=2000)assert.ok(workers>0);
      const values={};
      for(const k of ['sync','total','maxFrameGap','frames','events']){
        const a=edits.map(v=>v[k]);values[k]={median:median(a),max:Math.max(...a)};
      }
      records.push({words,sha256:sha(t),restored,original,workers,load,values,edits});
      console.log(words,JSON.stringify(values));
      await p.close();
    }
    assert.deepEqual(errors,[]);assert.deepEqual(external,[]);
    const info={browser:browser.version(),script:sha(readFileSync(__filename)),runtime:sha(readFileSync(app)),errors,
      requests:external.length,records};
    mkdirSync('test-output/benchmark',{recursive:true});
    writeFileSync('test-output/benchmark/interaction.json',JSON.stringify(info,null,2)+'\n');
  }finally{await browser.close();}
}
run().catch(e=>{console.error(String(e.stack||e).slice(0,780));process.exitCode=1;});
