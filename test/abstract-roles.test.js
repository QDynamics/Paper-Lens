'use strict';
const test=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const {join}=require('node:path');
const {analyze,compactReview,createCache}=require('../lib/manuscript');
const {createReport}=require('../lib/audit');
const {names,extract,profile,cues,decode}=require('../lib/discourse');
const {studyInfo}=require('../lib/abstract-roles');
const source=fs.readFileSync(join(__dirname,'../examples/manuscript.md'),'utf8');
function record(full,options={}){
  const result=analyze(full,'auto',options);
  return createReport({source:full,options,result,blocks:result.blocks});
}
test('role map is local to each labelled abstract and never exported as a source score',()=>{
  const x=analyze(source);
  const [g]=x.sequences;
  assert.equal(x.sequences.length,1);
  assert.equal(g.items.length,7);
  assert.equal(g.offered,4);
  for(const line of g.items){
    const t=x.doc.sentences[line.sentence];
    assert.equal(t.kind,'abstract');
    assert.ok(names.includes(line.leading)&&names.includes(line.alternative)&&line.leading!==line.alternative);
    assert.equal(line.role!==null,line.margin>=studyInfo.margin);
    assert.ok(Math.abs(line.margin-Object.values(line.contributions).reduce((s,t)=>s+t,0))<.0001);
    assert.deepEqual([t.start,t.end],[line.start,line.end]);
    assert.equal(line.role,compactReview(x).sequences[0].items[line.sentence].role);
  }
  const obj=record(source);
  const q=obj.science.abstractRoles.sections[0].items[4];
  assert.equal(source.slice(q.clue.start,q.clue.end),'error');
  assert.equal(q.clue.line,3);
  assert.equal(obj.science.abstractRoles.test.offered,1033);
  assert.equal(obj.research.abstractRoles,undefined);
  assert.ok(!JSON.stringify(obj.science.abstractRoles).includes('two signals'));
});
test('short, oversized or missing abstracts remain open without inviting guesses',()=>{
  const body='Reciprocal coupling creates a soft mode. The shift depends on the detuning.';
  assert.deepEqual(analyze(body).sequences,[]);
  assert.equal(record(body).science.abstractRoles,undefined);
  for(const text of [body,'Ground states decay. '.repeat(17),body+' '+'repeated '.repeat(300)+'.']){
    const r=record(text,{profile:'abstract'}).science.abstractRoles.sections[0];
    assert.equal(r.items.length,0);assert.match(r.skip,/3–16/);
  }
});
test('inserting prose recomputes neighbourhoods and preserves non-BMP offsets',()=>{
  const cache=createCache();
  const a=analyze(source,'auto',{},cache);
  const later=source.replace('Can alternating','🔬 Several investigators reported a shift. Can alternating');
  const v=analyze(later,'auto',{},cache);
  assert.equal(v.sequences[0].items.length,a.sequences[0].items.length+1);
  assert.deepEqual(v.sequences,analyze(later).sequences);
  const line=v.sequences[0].items[5];
  assert.match(later.slice(line.start,line.end),/all four devices/);
  assert.equal(later.slice(line.clue.start,line.clue.end),'error');
  assert.deepEqual(analyze(source,'auto',{},cache).sequences,a.sequences);
});
test('position-only and neutral evidence do not impose an order of sections',()=>{
  const tokens=['We observe a split resonance.','Such a shift is familiar.','Our aim is to find its cause.'];
  const ref=profile(require('../lib/role-reference').counts);
  const rows=tokens.map((s,i)=>cues(extract(s,0,[],i,tokens.length),ref));
  const v=decode(rows,{position:1,tags:0,words:0,prior:1,context:0},ref);
  assert.deepEqual(v.map(t=>t.choice),rows.map(x=>x.position));
  for(const r of v)assert.equal(r.clue,null);
  const empty=decode(rows,{position:0,tags:0,words:0,prior:0,context:0},ref);
  for(const u of empty){assert.notEqual(u.choice,u.other);assert.equal(u.margin,0);}
});
test('max-sum score comparisons equal brute force over every label order',()=>{
  const ref=profile(require('../lib/role-reference').counts);
  const sentence=['We show better recovery.','We ask why.','Previously a model was used.','This remains unclear.'];
  const seq=sentence.map((s,i)=>cues(extract(s,0,[],i,4),ref));
  const rule={position:.5,tags:.2,words:.6,prior:.85,context:.9};
  const v=decode(seq,rule,ref);
  const best=seq.map(()=>names.map(()=>-Infinity));
  for(let id=0;id<5**4;id++){
    const path=seq.map((_,i)=>Math.floor(id/(5**i))%5);
    let s=0;
    for(const [i,k] of path.entries()){
      const row=seq[i];
      s+=row.pos[k]*rule.position+row.phrase[k]*rule.words+row.manual[k]*rule.tags+ref.bias[k]*rule.prior;
      if(i)s+=ref.edges[path[i-1]][k]*rule.context;
    }
    for(const [i,k] of path.entries())best[i][k]=Math.max(best[i][k],s);
  }
  for(const [i,r] of v.entries()){
    const own=best[i];
    assert.ok(Math.abs(Math.max(...own)-own[r.choice])<1e-10);
    assert.ok(Math.abs(own[r.choice]-Math.max(...own.filter((_,j)=>j!==r.choice))-r.margin)<1e-10);
  }
});
