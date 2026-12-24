'use strict';
const assert=require('node:assert/strict');
const {test}=require('node:test');
const fs=require('node:fs');
const {run,parse}=require('../scripts/analyze.cjs');
const {analyze}=require('../lib/manuscript');
const {inspect}=require('../lib/abstract-scan');
const file='examples/abstract.txt';
const input=fs.readFileSync(file,'utf8').replace(/\r\n?/g,'\n');
const call=(...args)=>run(parse([file,...args]));
test('a pasted abstract needs a type or heading to enable its own scale and reading map',async()=>{
  const auto=await call(),manual=await call('--profile','abstract');
  const combined=await call('--profile','abstract','--abstract','combined');
  for(const [r,kind,engine] of [[auto,'body','contrast'],[manual,'abstract','rank'],[combined,'abstract','combined']]){
    assert.equal(r.inputs.sha256.draft,auto.inputs.sha256.draft);
    assert.equal(r.research.summary.checked,129);
    const [w]=r.research.windows;
    assert.equal(w.kind,kind);
    assert.equal(w.engine,engine);
    assert.equal(w.state,'at-or-below');
    assert.equal(w.raw>w.reference.threshold,false);
  }
  assert.equal(auto.science.abstractRoles,undefined);
  assert.equal(manual.science.abstractRoles.sections.length,1);
  assert.equal(manual.research.windows[0].raw.toFixed(3),'40.837');
  assert.equal(auto.research.windows[0].raw.toFixed(3),'-2.415');
});
test('an explicit heading restores the same words, raw score and reference at a new location',()=>{
  for(const [kind,prefix] of [['abstract','# Abstract\n\n'],['introduction','# Introduction\n\n']]){
    const manual=analyze(input,'auto',{profile:kind});
    const headed=analyze(prefix+input);
    const loc=(d,start)=>d.doc.tokens.map(v=>[v.start-start,v.end-start]);
    assert.deepEqual(loc(headed,prefix.length),loc(manual,0));
    const readings=r=>inspect(r.blocks).map(v=>[v.kind,v.n,v.engine,v.text,v.raw,v.check]);
    assert.deepEqual(readings(headed),readings(manual));
  }
});
test('the introduction can change the cutoff without changing the contrast and an isolated image summary has no cutoff',async()=>{
  const general=await call(),intro=await call('--profile','introduction');
  const a=general.research.windows[0],b=intro.research.windows[0];
  assert.equal(a.raw,b.raw);
  assert.notEqual(a.reference.threshold,b.reference.threshold);
  const detached=await call('--profile','figure-summary');
  assert.equal(detached.research.summary.checked,0);
  assert.ok(detached.research.windows.every(w=>w.state==='no-reference'&&Number.isFinite(w.raw)));
});
