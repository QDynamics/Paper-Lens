'use strict';
// Offline stress check of the actual HTML -> Python CLI -> HTML score exchange.
// Run after test/long-local.cjs with the same CUDA system, in a new scratch directory.
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {createHash}=require('node:crypto');
const {execFileSync}=require('node:child_process');
const {pathToFileURL}=require('node:url');
const {chromium}=require('playwright');
const {defaultPython}=require('../lib/deep');
const {analyze}=require('../lib/manuscript');
const {prepareLocal,localPayload}=require('../lib/local-sentences');
const sha=d=>createHash('sha256').update(d).digest('hex');
const json=name=>JSON.parse(fs.readFileSync(name,'utf8'));
const html=path.resolve('dist','Paper Lens.html');
async function main([dir,target]){
  const byEngine=['desklib','luca'];
  if(!dir||!target)throw Error('Use PUBLIC_SCRATCH NEW_BROWSER_DIRECTORY');
  fs.mkdirSync(target);
  const release=require('../research/v2/speed-release.json');
  const r=release.trials.find(v=>v.words===8397&&v.windows===76);
  const text=fs.readFileSync(path.join(dir,r.id+'.txt'),'utf8');
  assert.equal(sha(text),r.hash);
  const direct=analyze(text);
  const plan=prepareLocal(direct,text,{sentenceEffects:true});
  const expected=localPayload(plan);
  const result={utc:new Date().toISOString(),app:sha(fs.readFileSync(html)),draft:r.hash,
    words:r.words,windows:r.windows,engines:[],workers:0,errors:0,requests:0};
  const browser=await chromium.launch({headless:true,executablePath:process.env.EDGE_EXE||undefined,
    args:['--disable-background-networking','--disable-sync','--no-first-run']});
  try{
    result.version=browser.version();
    const ctx=await browser.newContext({offline:true,viewport:{width:1410,height:960}});
    await ctx.route(/^https?:/,route=>{result.requests++;return route.abort();});
    for(const name of byEngine){
      const previous=json(path.join(dir,name+'-cuda.json')).articles[0];
      assert.equal(previous.id,r.id);
      const page=await ctx.newPage();
      page.on('pageerror',()=>result.errors++);
      page.on('console',m=>{if(m.type()==='error')result.errors++;});
      page.on('worker',()=>result.workers++);
      page.setDefaultTimeout(20000);
      const click=s=>page.locator(s).first().click();
      const settle=()=>page.waitForFunction(()=>document.querySelector('#computing').hidden);
      const take=async button=>{
        const downloading=page.waitForEvent('download');
        await click(button);
        return await downloading;
      };
      await page.goto(pathToFileURL(html).href);
      await page.fill('#draft',text);
      await settle();
      await click('#tab-detector');
      await click('#openLocal');
      await page.selectOption('#localEngine',name);
      await page.check('#withSentenceScores');
      const stem=path.join(target,name),req=stem+'.request.json',resp=stem+'.scores.json';
      await (await take('#exportWindows')).saveAs(req);
      const request=json(req);
      assert.deepEqual(request.texts,expected.texts);
      assert.equal(request.primary,r.windows);
      assert.equal(sha(JSON.stringify(request.texts)),previous.omit.fingerprint);
      console.log(name,'request verified',request.texts.length);
      execFileSync(defaultPython(),['-I','-B','scripts/score_file.py',name,req,'--output',resp],
        {windowsHide:true,timeout:240000,env:{...process.env,HF_HUB_OFFLINE:'1',TRANSFORMERS_OFFLINE:'1'}});
      const raw=json(resp);
      assert.equal(raw.device,'cuda');
      assert.equal(raw.fingerprint,previous.omit.fingerprint);
      await page.setInputFiles('#scoreFile',resp);
      await page.waitForFunction(()=>!document.querySelector('#localDialog').open);
      await click('#exportReview');
      const report=json(await (await take('#saveReview')).path());
      assert.equal(report.settings.detector.engine,name);
      assert.equal(report.inputs.sha256.draft,r.hash);
      assert.equal(report.inputs.characters,text.length);
      const windows=report.research.windows;
      assert.equal(windows.length,r.windows);
      let omissions=0,excluded=0;
      for(const [i,w] of windows.entries()){
        assert.equal(w.start,direct.blocks[i].start);
        assert.equal(w.end,direct.blocks[i].end);
        assert.equal(w.raw,raw.rows[i].margin);
        assert.deepEqual([w.raw,w.reference?.threshold??null,w.state],previous.cli.rows[i]);
        const fromFile=w.sentenceEffects.rows;
        assert.equal(fromFile.length,plan.tables[i].rows.length);
        for(const [j,item] of fromFile.entries()){
          const line=plan.tables[i].rows[j];
          assert.equal(line.start,item.start);
          assert.equal(line.end,item.end);
          assert.ok(item.start>=w.start&&item.end<=w.end);
          const prefix=text.slice(0,item.start).split('\n');
          assert.equal(item.line,prefix.length);
          assert.equal(item.column,prefix.at(-1).length+1);
          if(line.reason){
            assert.equal(item.reason,line.reason);
            excluded++;
            continue;
          }
          const alt=raw.rows[line.slot];
          assert.deepEqual(item.rawChannels,alt.raw);
          assert.equal(item.after,alt.margin);
          assert.equal(item.change,alt.margin-w.raw);
          omissions++;
        }
      }
      assert.equal(omissions,previous.omit.omissions);
      assert.equal(omissions,337);
      // Change one unmasked body sentence, refuse stale scores, undo and accept only on the same draft.
      const edited=text.slice(0,r.at)+'Specifically, '+text.slice(r.at);
      await page.fill('#draft',edited);await settle();
      await click('#openLocal');await page.check('#withSentenceScores');
      await page.setInputFiles('#scoreFile',resp);
      await page.waitForFunction(()=>document.querySelector('#deepStatus').textContent.includes('do not match'));
      await page.keyboard.press('Escape');
      await click('#undo');await settle();
      assert.equal(await page.inputValue('#draft'),text);
      await click('#openLocal');await page.check('#withSentenceScores');
      await page.setInputFiles('#scoreFile',resp);
      await page.waitForFunction(()=>!document.querySelector('#localDialog').open);
      await click('#exportReview');
      const restored=json(await (await take('#saveReview')).path());
      assert.deepEqual(restored.research.windows,windows);
      assert.deepEqual(restored.inputs.sha256,report.inputs.sha256);
      result.engines.push({name,device:raw.device,revision:raw.revision,inputs:raw.rows.length,omissions,
        excluded,matchingPrimary:windows.length,fingerprint:raw.fingerprint,
        above:report.research.summary.above,rejectAfterEdit:true,restoreAfterUndo:true});
      console.log(name,'verified',omissions,'omissions, skipped',excluded,'sentence fragments');
      await page.close();
    }
    assert.ok(result.workers>=2);
    assert.equal(result.errors,0);
    assert.equal(result.requests,0);
    fs.writeFileSync(path.join(target,'result.json'),JSON.stringify(result,null,2)+'\n',{flag:'wx'});
    console.log('Offline score exchange, edit and undo passed.');
  }finally{await browser.close();}
}
main(process.argv.slice(2)).catch(e=>{console.error(e);process.exitCode=1;});
