'use strict';
const test=require('node:test');
const assert=require('node:assert/strict');
const {plan,read}=require('../research/v2/quarter-plan.cjs');
const {structure,wordPattern}=require('../lib/structure');
const {windows}=require('../lib/signals');
const prose=n=>Array.from({length:n},(_,i)=>['blue','green','red','orange','black','white','clear'][i%7]).join(' ');
test('30-word targets partition the original prose without counting overlap',()=>{
  const text='Results\n'+prose(63)+' $1+x^2$ '+prose(99)+' \\cite{Brown} '+prose(438);
  const doc=structure(text,'latex'),s=windows(doc),a=plan(s);
  assert.equal(a.windows,5);
  assert.equal(a.targets.length,20);
  assert.equal(a.inputs.length,17);
  const entire=doc.tokens.map(t=>text.slice(t.start,t.end));
  for(const [i,t] of a.targets.entries()){
    assert.equal(t.start,doc.tokens[30*i].start);
    assert.equal(t.end,doc.tokens[30*i+29].end);
    assert.equal(t.contexts.length,Math.min(i+1,4,a.targets.length-i));
    for(const [j,w] of t.contexts){
      const input=a.inputs[j],start=input.slot*120+input.offset;
      const words=input.text.match(wordPattern);
      assert.deepEqual(words,entire.slice(start,start+120));
      assert.equal(w,[1,3,3,1][i-start/30]);
    }
  }
});
test('30-word map respects missing neighbors, distinct sections, and 90–149-word peers',()=>{
  const s=windows(structure('Results\n'+prose(720)));
  const disjoint=plan(s.map((b,i)=>({...b,section:i<3?0:1,eligible:i!==1})));
  assert.equal(disjoint.windows,5);
  assert.equal(disjoint.inputs.length,11);
  assert.ok(disjoint.targets.filter(t=>t.slot<=2).every(t=>t.contexts.length===1&&!t.neighbors.length));
  const edges=plan(windows(structure('Results\n'+prose(220))));
  assert.equal(edges.targets.length,4);
  for(const t of edges.targets){
    assert.equal(t.neighbors.length,1);
    assert.equal(t.contexts.length,1);
    assert.deepEqual(read(t,[9,3]),{single:9,adjacent:7,rolling:9});
  }
});
test('quarter scores preserve constants and distinguish target weights from peer averages',()=>{
  const a=plan(windows(structure('Results\n'+prose(600))));
  for(const t of a.targets)assert.deepEqual(read(t,a.inputs.map(()=>2)),{single:2,adjacent:2,rolling:2});
  const scores=a.inputs.map(({slot,offset})=>4*slot+offset/30);
  const r=read(a.targets[7],scores);
  assert.equal(r.single,4);
  assert.equal(r.adjacent,4);
  assert.equal(r.rolling,(4+3*5+3*6+7)/8);
  scores[a.targets[7].source]=NaN;
  assert.throws(()=>read(a.targets[7],scores),/Missing/);
});

const {targetsView,prepareTargets}=require('../lib/quarters');
const {analyze,createCache,makeRunner}=require('../lib/manuscript');
const {createReport}=require('../lib/audit');
const {parse,run}=require('../scripts/analyze.cjs');
const {bodyValue}=require('../lib/signals');
const {contrast}=require('../lib/contrast');
const profile=require('../lib/body-statistics.json')['120'];
const sample=require('node:fs').readFileSync(require('node:path').join(__dirname,'../examples/long-form.md'),'utf8').replace(/\r\n?/g,'\n').trim();
test('the optional 30-word view uses only portable inputs, leaving the primary signals and scientific checks intact',()=>{
  const a=analyze(sample),b=analyze(sample,'auto',{targets:true});
  assert.equal(a.targetStudy,null);
  assert.deepEqual(a.blocks,b.blocks);
  assert.deepEqual(a.checks,b.checks);
  const s=targetsView(b.targetStudy);
  assert.equal(s.state,'experimental');
  assert.equal(s.contexts.length,11);
  assert.equal(s.total,600);
  assert.equal(s.targets.length,20);
  assert.equal(s.above,0,'Retain the false negative on this session-authored example');
  const baseline=plan(a.blocks);
  const scores=baseline.inputs.map(({text})=>bodyValue(text,contrast(text,profile)).raw);
  for(const [i,x] of s.targets.entries()){
    assert.equal(x.raw,read(baseline.targets[i],scores).rolling);
    const used=x.contexts.map(([k,w])=>[s.contexts[k],w]);
    assert.ok(used.every(([r,w])=>r.start<=x.start&&r.end>=x.end&&(w===1||w===3)));
    assert.equal(x.raw,used.reduce((n,[r,w])=>n+r.raw*w,0)/used.reduce((n,[r,w])=>n+w,0));
  }
  assert.equal(JSON.stringify(s).includes('acquisition log'),false);
  assert.equal(s.validation.any[0],254);
  assert.equal(s.validation.any[1],464);
  assert.ok(targetsView(b.targetStudy,'p01').cutoff>s.cutoff);
  assert.throws(()=>targetsView(b.targetStudy,'p10'),/Unknown/);
});
test('a revised draft reuses only identical text and rebases every target to new UTF-16 offsets',()=>{
  const cache=createCache();
  const a=analyze(sample,'auto',{targets:true},cache);
  const b=analyze(sample,'auto',{targets:true},cache);
  assert.equal(b.targetStudy.evaluated,0);
  const after='🟠\n\n'+sample.replace('The simulated readout','The fabricated record');
  const c=analyze(after,'auto',{targets:true},cache);
  const d=analyze(after,'auto',{targets:true});
  assert.deepEqual(c.targetStudy.targets,d.targetStudy.targets);
  assert.deepEqual(c.targetStudy.contexts,d.targetStudy.contexts);
  assert.ok(c.targetStudy.evaluated>0&&c.targetStudy.evaluated<a.targetStudy.evaluated);
  assert.notEqual(a.targetStudy.targets[0].start,c.targetStudy.targets[0].start);
  const shortened=targetsView(prepareTargets(a.blocks.filter(b=>b.kind!=='discussion')));
  assert.equal(shortened.state,'too-short');
  assert.equal(shortened.aboveWords,null);
  assert.deepEqual(shortened.targets,[]);
});
test('worker, exported JSON and CLI reproduce source positions and preserve independent denominators',async()=>{
  const runner=makeRunner();
  const opts={targets:true,budget:'p01'};
  const {result}=runner({id:19,text:sample,format:'auto',options:opts});
  const audit=createReport({source:sample,result,blocks:result.blocks,options:opts});
  const report=await run(parse(['examples/long-form.md','--budget','p01','--targets']));
  assert.equal(report.settings.targets,true);
  assert.deepEqual(audit.research.targets.targets,report.research.targets.targets);
  assert.deepEqual(audit.research.targets.contexts,report.research.targets.contexts);
  const v=report.research.targets;
  assert.ok(v.total<v.body);
  for(const t of v.targets){
    const lines=sample.slice(0,t.start).split('\n');
    assert.equal(t.line,lines.length);assert.equal(t.column,lines.at(-1).length+1);
    assert.equal(sample.slice(t.start,t.end).match(wordPattern).length,30);
  }
  for(const c of v.contexts)assert.equal(sample.slice(c.start,c.end).match(wordPattern).length,120);
  assert.equal(runner({id:20,text:sample,format:'auto',options:{}}).result.targetStudy,null);
  assert.equal(runner({id:21,text:sample,format:'auto',options:opts,reset:true}).result.targetStudy.evaluated,11);
});
