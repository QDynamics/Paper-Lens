'use strict';
// Run the primary application and check the read-only display independently.
const {test}=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs'),path=require('node:path');
const {lengthGuide,pairNumbers}=require('../ui/length-guide');
const {analyze}=require('../lib/manuscript');
const {inspect}=require('../lib/abstract-scan');
const {reference,summarize}=require('../lib/signals');
const {adapters}=require('../lib/adapters');
const {scan}=require('../ui/draft-changes');
const words=n=>Array.from({length:n},(_,i)=>'light field with control noise'.split(' ')[i%5]).join(' ')+'.';
const example=name=>fs.readFileSync(path.join(__dirname,'../examples/selection-'+name+'.md'),'utf8');
const [a,c]=['a','c'].map(example);
const view=(t,options={},data=null)=>inspect(analyze(t,'auto',options).blocks,data,options);
const reading=(n,profile='introduction')=>lengthGuide(view(words(n),{profile}));
function fake(engine,x,clipped=false){
  const {revision,offsets}=adapters[engine];
  return {schema:'paper-lens-scores/2',engine,revision,device:'cpu',precision:'fp32',
    rows:[{margin:x,raw:offsets.map(z=>z+x),clipped}]};
}
test('same-text readout agrees exactly with both saved-input trials, without changing primary results',async()=>{
  const pair=(await scan({texts:[a,'',c]})).view;
  for(const [i,t] of [a,c].entries()){
    const blocks=view(t),original=structuredClone(blocks);
    const v=lengthGuide(blocks);
    assert.equal(v.type,'reference');assert.equal(v.changed,true);
    assert.equal(v.n,89+i);assert.equal(v.tail,89+i);
    assert.deepEqual(v.rows.map(({raw,cutoff,above})=>({raw,cutoff,above})),pair.grid[i]);
    assert.deepEqual(v.rows.map(r=>r.active),[!i,!!i]);
    assert.deepEqual(v.rows.map(r=>r.role),['introduction60','introduction120']);
    assert.deepEqual(blocks,original);
    assert.equal(summarize(blocks,v.n).alertWords,i?90:0);
  }
});
test('both target budgets and domains use their selected reference for introductions, figures and ordinary prose',()=>{
  for(const domain of ['general','physics'])for(const budget of ['p05','p01']){
    for(const profile of ['introduction','figure','auto'])for(const n of [89,90]){
      const settings={profile,budget,domain};
      const blocks=view(words(n),settings);
      const v=lengthGuide(blocks,settings);
      for(const r of v.rows){
        const role=domain==='general'||profile==='auto'?null:profile+r.length;
        const selected=reference(r.raw,r.length===60?'short':'body','contrast',budget,role);
        assert.equal(r.cutoff,selected.threshold);assert.equal(r.role,role);
        if(r.active)assert.equal(r.raw,blocks[0].raw);
      }
    }
  }
});
test('simulated local component envelopes retain their raw margin at both cutoffs and use strict comparisons',()=>{
  for(const engine of ['luca','desklib'])for(const t of [a,c]){
    const start=view(t,{},fake(engine,0))[0];
    const x=start.check.threshold;
    const v=lengthGuide(view(t,{},fake(engine,x)));
    assert.ok(v.rows.every(r=>r.raw===x));
    assert.equal(v.rows.find(r=>r.active).above,false);
    assert.equal(v.changed,v.rows.some(r=>r.above));
    assert.equal(lengthGuide(view(t,{},fake(engine,x,true))),null);
  }
});
test('no score reinterpretation for an experimental metric or mismatched active reading',()=>{
  for(const t of [a,c]){
    const o={bodyMetric:'edits'};
    assert.equal(lengthGuide(view(t,o),o).rows,null);
    const b=view(t);
    assert.equal(lengthGuide(b,{budget:'p01'}).rows,null);
    b[0].check.threshold+=0.01;
    assert.equal(lengthGuide(b).rows,null);
    assert.equal(lengthGuide(view(t,{bodyMetric:'cross'}),{bodyMetric:'cross'}).type,'reference');
  }
});
test('unmatched passages, unassessed prose, captions and excluded regions have no auxiliary comparison',()=>{
  assert.equal(lengthGuide(view(c,{rawOnly:true})),null);
  assert.equal(lengthGuide(view(c),{rawOnly:true}),null);
  assert.equal(lengthGuide(view(words(89),{profile:'figure-summary'})),null);
  assert.equal(lengthGuide(view('# Proof\n\n'+words(89))),null);
  assert.equal(lengthGuide(view('\\begin{figure}\n\\caption{'+words(89)+'}\n\\end{figure}')),null);
  assert.equal(lengthGuide(view(Array(89).fill('讨论').join(' '))),null);
  assert.equal(lengthGuide([]),null);
});
test('abstract and body eligibility are distinct and give no fabricated alternative',()=>{
  for(const n of [79,80,360,361]){
    const v=reading(n,'abstract');assert.equal(v.type,n===79||n===80?'abstract-start':'abstract-end');
    assert.equal(v.n,n);assert.ok(!v.rows);
    assert.equal(reading(n),null);
  }
  for(const n of [44,45]){
    assert.equal(reading(n).type,'body-start');assert.equal(reading(n,'abstract'),null);
  }
  for(const n of [30,60,89,90,120,149,150,178,179,180,359])assert.equal(reading(n,'abstract'),null);
});
test('only the last one or two windows change after stable leading 120-word blocks',()=>{
  for(const prefix of [0,1,3])for(const [tail,type] of [
    [89,'reference'],[90,'reference'],[149,'split'],[150,'split'],[178,'rebalance'],[179,'rebalance'],[180,'rebalance']]){
    const n=tail+120*prefix,b=view(words(n));
    const v=lengthGuide(b,{},b.length-1);
    assert.deepEqual([v.first,v.last,v.type,v.n,v.tail,v.prefix],[prefix,b.length-1,type,n,tail,prefix]);
    if(prefix)assert.equal(lengthGuide(b).first,prefix);
    assert.equal(!!v.rows,type==='reference');
  }
  for(const n of [60,81,88,91,120,148,151,177,181,208,211,268,271,301])assert.equal(reading(n),null);
});
test('section, heading, prose role, short omitted groups and token gaps are respected',()=>{
  const blocks=view('# Introduction\n\n'+words(89)+'\n\n# Data\n\n'+words(90));
  assert.equal(lengthGuide(blocks).n,89);
  assert.equal(lengthGuide(blocks,{},1).n,90);
  const trailing={...blocks[1],section:blocks[0].section,kind:blocks[0].kind,first:99};
  assert.equal(lengthGuide([blocks[0],trailing]).n,89);
  const wrong={...trailing,first:89};
  assert.equal(lengthGuide([blocks[0],wrong]),null);
  assert.equal(lengthGuide([blocks[0],{...wrong,kind:'body'}]).n,89);
  assert.equal(lengthGuide(blocks,{},-1),null);
});
test('near-equal raw values and cutoffs do not look identical after display rounding',()=>{
  for(const [x,y] of [[1.234567,1.234566],[2+Number.EPSILON*2,2],[-2,-2.00000001],[3,3]]){
    const [a,b]=pairNumbers(x,y).map(Number);assert.equal(Math.sign(a-b),Math.sign(x-y));
  }
});
