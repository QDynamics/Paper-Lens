'use strict';
const {readFileSync}=require('node:fs');
const {join}=require('node:path');
const {execFileSync}=require('node:child_process');
const {defaultPython}=require('../lib/deep');
const {analyze}=require('../lib/manuscript');
const {inspect}=require('../lib/abstract-scan');
const {lengthGuide,pairNumbers}=require('../ui/length-guide');
const assert=require('node:assert/strict');
const read=f=>readFileSync(f,'utf8').replace(/\r\n?/g,'\n').trim();
const words=n=>Array.from({length:n},(_,i)=>['a','pulse','drives','local','transitions'][i%5]).join(' ')+'.';

async function lengths({ctx,pageUrl,out,offline,results}){
  const p=await ctx.newPage();
  await p.goto(pageUrl);
  const loaded=()=>p.waitForFunction(()=>document.querySelector('#computing').hidden);
  const load=async t=>{await p.fill('#draft',t);await loaded();};
  const setting=async (name,x)=>{await p.selectOption('#'+name,x);await loaded();};
  const menu=p.locator('#scanOverview .lengthGuide');
  const snapshot=()=>p.locator('#scanOverview .measure strong').allTextContents();
  const file=async btn=>{const hold=p.waitForEvent('download');await p.click(btn);return await hold;};
  const report=async()=>{await p.click('#exportReview');return JSON.parse(read(await (await file('#saveReview')).path()));};
  const [a,c]=['a','c'].map(k=>read('examples/selection-'+k+'.md'));
  const exact=async(t,opts={},extra=null)=>{
    const v=lengthGuide(inspect(analyze(t).blocks,extra,opts),opts);
    assert.equal((await menu.getAttribute('data-kind')),v.type);
    assert.equal(await menu.evaluate(n=>n.open),v.changed);
    const observed=await menu.locator('.refLine').allTextContents();
    assert.deepEqual(observed,v.rows.map(r=>{
      const [x,y]=pairNumbers(r.raw,r.cutoff);
      return (r.active?'In use':'Trial')+' · '+r.length+'-word reference'+x+(r.above?' > ':' ≤ ')+y+' cutoff'+
        (r.above?'Above':'At or below');
    }));
  };
  await load(a);await p.click('#tab-detector');
  await exact(a);
  assert.deepEqual(await snapshot(),['0%','100%','0/1']);
  await load(c);await exact(c);
  assert.deepEqual(await snapshot(),['100%','100%','1/1']);
  const first=await report();
  assert.equal(first.research.summary.alertWords,90);
  assert.equal(first.research.windows.length,1);
  assert.ok(!('lengthGuide' in first.research));
  await p.click('#undo');await loaded();
  assert.equal(await p.inputValue('#draft'),a);
  await exact(a);
  await p.click('#redo');await loaded();await exact(c);
  await menu.locator('summary').click();
  assert.equal(await menu.evaluate(n=>n.open),false);
  const after=await report();
  assert.deepEqual(after.research,first.research);
  await setting('budget','p01');await exact(c,{budget:'p01'});
  await setting('domain','general');await exact(c,{domain:'general',budget:'p01'});
  await p.check('#rawOnly');await loaded();
  assert.equal(await menu.count(),0);
  await p.uncheck('#rawOnly');await loaded();
  await setting('bodyMetric','edits');
  assert.equal(await menu.locator('.refLine').count(),0);
  await setting('bodyMetric','contrast');await setting('domain','physics');await setting('budget','p05');
  await exact(c);
  await menu.screenshot({path:join(out,'reference-change.png')});
  for(const width of [1440,900,480,390,320]){
    await p.setViewportSize({width,height:850});
    assert.ok(await menu.evaluate(n=>[n,...n.querySelectorAll('.refLine')].every(x=>x.scrollWidth<=x.clientWidth+1)));
  }
  await p.setViewportSize({width:1420,height:880});
  results.push('same-text reference test, both targets, general, edits, report unchanged, undo and five widths');
  await setting('profile','abstract');
  for(const n of [79,80,360,361]){
    await load(words(n));
    assert.equal(await menu.getAttribute('data-kind'),n>=360?'abstract-end':'abstract-start');
    const r=(await report()).research.summary;
    assert.equal(r.checked,n===80||n===360?n:0);
  }
  await setting('profile','introduction');
  for(const [n,k] of [[44,'body-start'],[45,'body-start'],[149,'split'],[150,'split'],
       [178,'rebalance'],[179,'rebalance'],[180,'rebalance'],[269,'split']]){
    await load(words(n));assert.equal(await menu.getAttribute('data-kind'),k);
    assert.equal(await menu.locator('.refLine').count(),0);
  }
  await setting('profile','auto');
  await load(a+'\n\n## Results\n\n'+words(180));
  assert.equal(await menu.count(),0);
  await p.click('.bandPart [data-window="0"]');
  assert.equal(await p.getAttribute('#windowView .lengthGuide','data-kind'),'reference');
  await p.click('.bandPart [data-window="1"]');
  assert.equal(await p.getAttribute('#windowView .lengthGuide','data-kind'),'rebalance');
  await p.click('#openWindows');
  results.push('eligibility at both ends, disjoint body windows and section-specific guidance');
  // Actual editing events and a simulated paste path. Do not read or write the OS clipboard.
  await load('Two pulses.');
  const draft=p.locator('#draft');
  await draft.evaluate(n=>{n.focus();n.setSelectionRange(n.value.length,n.value.length);});
  const expect=async s=>assert.equal(await p.inputValue('#draft'),s);
  const back=async s=>{await p.keyboard.press('Control+z');await loaded();await expect(s);};
  await p.keyboard.type('abc');
  await p.keyboard.press('ArrowLeft');
  await p.keyboard.type('xyz');
  await back('Two pulses.abc');await back('Two pulses.');
  await p.keyboard.press('Control+y');await expect('Two pulses.abc');
  await p.keyboard.press('Backspace');await p.keyboard.press('Backspace');
  await back('Two pulses.abc');
  await draft.evaluate(n=>n.setSelectionRange(4,10));
  await p.keyboard.insertText('photons');
  await p.keyboard.type(' left');
  await back('Two photons.abc');await back('Two pulses.abc');
  await draft.evaluate(n=>{
    n.setSelectionRange(n.value.length,n.value.length);
    const opts={inputType:'insertFromPaste',data:' new text',bubbles:true};
    n.dispatchEvent(new InputEvent('beforeinput',opts));
    n.setRangeText(opts.data,n.selectionStart,n.selectionEnd,'end');
    n.dispatchEvent(new InputEvent('input',opts));
  });
  await p.keyboard.type('x');await back('Two pulses.abc new text');
  await back('Two pulses.abc');
  await p.keyboard.type('z');await loaded();
  assert.ok(await p.isDisabled('#redo'));
  results.push('rapid replacements, grouped typing, navigation, deletion, simulated paste, keyboard undo and redo');
  if(offline){
    for(const name of ['desklib','luca']){
      const t=name==='desklib'?a:c;
      await load(t);await p.click('#openLocal');await p.selectOption('#localEngine',name);
      const stem=join(out,'length-'+name+'-'+Date.now());
      const input=stem+'.paper-lens-input.json',output=stem+'.paper-lens-scores.json';
      await (await file('#exportWindows')).saveAs(input);
      execFileSync(defaultPython(),['-I','-B','scripts/score_file.py',name,input,'--output',output],
        {windowsHide:true,timeout:180000,env:{...process.env,HF_HUB_OFFLINE:'1',TRANSFORMERS_OFFLINE:'1'}});
      const data=JSON.parse(read(output));
      assert.equal(data.rows.length,1);assert.equal(data.rows[0].clipped,false);
      await p.setInputFiles('#scoreFile',output);
      await p.waitForFunction(()=>!document.querySelector('#localDialog').open);
      await exact(t,{},data);
      assert.match(await menu.textContent(),/score stays fixed/);
      const actual=await report();
      assert.equal(actual.settings.detector.engine,name);
      assert.equal(actual.research.windows[0].raw,data.rows[0].margin);
    }
    results.push('actual Desklib and Lukkinen imports with one unchanged score under both length cutoffs');
  }
  await p.close();
}
module.exports=lengths;
