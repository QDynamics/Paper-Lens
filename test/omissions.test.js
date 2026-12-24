'use strict';
const test=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const {structure,compact}=require('../lib/structure');
const {omissions}=require('../lib/omissions');
const {score,selected,abstractValue}=require('../lib/signals');
const {local}=require('../lib/detect');
const {parse,run}=require('../scripts/analyze.cjs');
const fiction=path.join(__dirname,'../examples/manuscript.md');
const text=fs.readFileSync(fiction,'utf8');
const sample=structure(text);
const first=score(sample)[0];

test('Seven aligned effects use the selected original statistic, no recomputed authorship labels',()=>{
  for(const name of ['rank','combined','shift']){
    const b=selected([first],null,'p05','physics',name)[0];
    const prev=JSON.stringify(b);
    const list=omissions(b,sample);
    assert.equal(list.evaluated,7);
    for(const y of list.rows){
      const t=compact(sample.masked.slice(b.start,y.start)+' '+sample.masked.slice(y.end,b.end));
      const rank=local(t,'masked').meanRank;
      const after=name==='rank'?rank:abstractValue(t,rank,name).raw;
      assert.ok(Math.abs(after-y.after)<1e-10);
      assert.equal(y.change,y.after-b.raw);
      assert.equal(y.words+y.remaining,b.n);
      assert.ok(!('above' in y||'check' in y));
    }
    assert.equal(JSON.stringify(b),prev);
    assert.ok(!JSON.stringify(list).includes('temperature'));
  }
});
test('A clipped sentence and a short remainder stay open. A partial sentence is still selectable.',()=>{
  const s='The spectral response changes under a probe that couples to the vibrating boundary and the two reservoirs. ';
  const d=structure('# Results\n\n'+s.repeat(24));
  const b=score(d)[0];
  assert.equal(b.n,120);
  for(const mode of ['contrast','edits','cross']){
    const q=selected([b],null,'p05','physics','rank',mode)[0];
    assert.equal(q.engine,mode);
    const values=omissions(q,d);
    assert.ok(values.evaluated>0);
    assert.equal(values.rows.at(-1).reason,'part');
    assert.ok(values.rows.every(x=>x.start>=b.start&&x.end<=b.end));
  }
  const z=structure('# Abstract\n\nWe agree. '+s.repeat(2));
  const v=omissions(score(z)[0],z);
  assert.equal(v.evaluated,0);
  assert.deepEqual(v.rows.map(r=>r.reason),['short','remaining','remaining']);
});
test('No sensitivity for external channels, stale blocks or unscored inputs',()=>{
  for(const bad of [null,{...first,engine:'luca'},{...first,engine:'desklib'},{...first,view:undefined},
    {...first,eligible:false},{...first,raw:NaN}])assert.equal(omissions(bad,sample),null);
});
test('TeX math stays masked. UTF-16 offsets identify the original sentences.',()=>{
  const d=structure('\\begin{abstract}\r\nWe compare $x^2$ for two beams 🔬 from the same source. '+
    'The measurement gives an increase when the power raises the temperature. '.repeat(4)+'\\end{abstract}','latex');
  const b=score(d)[0];
  const m=omissions(b,d);
  assert.ok(m.evaluated>=2);
  assert.equal(m.rows[1].start,d.sentences[1].start);
  assert.equal(m.rows.reduce((a,r)=>a+r.words,0),b.n);
});
test('CLI explicitly requests all omission rows, default unchanged and components only by selection',async()=>{
  const a=await run(parse([fiction]));
  const b=await run(parse([fiction,'--sentence-effects','--abstract','shift']));
  assert.ok(a.research.windows.every(x=>!x.sentenceEffects));
  assert.ok(b.research.windows.every(x=>x.sentenceEffects));
  const f=b.research.windows[0].sentenceEffects;
  assert.equal(f.engine,'shift');
  assert.equal(f.rows[0].line,3);
  assert.match(text.slice(f.rows[0].start,f.rows[0].end),/^Can alternating/);
  for(const engine of ['desklib','luca']){
    const v=parse([fiction,'--sentence-effects','--engine',engine]);
    assert.equal(v.engine,engine);
    assert.equal(v['sentence-effects'],true);
  }
});

test('Omitting a different sentence keeps every surviving hyphenated compound joined',()=>{
  const {analyze,compactReview}=require('../lib/manuscript');
  const {inspect}=require('../lib/abstract-scan');
  const {omit}=require('../lib/omissions');
  const {context,without}=require('../lib/context');
  const t=fs.readFileSync(path.join(__dirname,'../examples/spacing.tex'),'utf8');
  const bare=t.replace('\\emph{linear}','linear');
  const calc=s=>{
    const v=compactReview(analyze(s));
    const b=inspect(v.blocks)[0];
    return {b,lines:context(b,v.doc),data:omissions(b,v.doc,undefined,s)};
  };
  const before=calc(bare),after=calc(t);
  assert.ok(after.b.joined);
  assert.ok(before.data.evaluated>1);
  assert.equal(before.b.text,after.b.text);
  assert.equal(before.b.raw,after.b.raw);
  assert.deepEqual(before.data.rows.map(x=>x.after),after.data.rows.map(x=>x.after));
  for(const [i,r] of after.lines.entries()){
    const z=omit(after.b,r,t);
    assert.equal(z.raw,without(before.b,before.lines[i]).raw);
    assert.equal(z.raw,omit(after.b,r,t).raw);
  }
  assert.equal(omit(after.b,after.lines[0],''),null);
  assert.equal(omit(after.b,{start:0,end:after.b.end},t),null);
  assert.equal(omit(after.b,after.lines[0].words[0],t).raw,without(before.b,before.lines[0].words[0]).raw);
});
