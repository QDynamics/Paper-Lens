'use strict';
const {test}=require('node:test');
const assert=require('node:assert/strict');
const {pairChanges,focusRevisions,terms}=require('../lib/revision-focus');
const {analyze,compactReview}=require('../lib/manuscript');
const {createReport}=require('../lib/audit');
const {structure}=require('../lib/structure');
const {compareDrafts}=require('../lib/revision');
const selection=(s,r)=>r?s.slice(r.start,r.end):null;
const delta=(a,b)=>pairChanges(a,b).edits.map(e=>[e.type,selection(a,e.prior),selection(b,e.now)]);
test('Literal edits preserve deletions, punctuation, case and repeated substrings',()=>{
  assert.deepEqual(delta('only for Li','for Li'),[['removed','only',null]]);
  assert.deepEqual(delta('for Li','only for Li'),[['added',null,'only']]);
  assert.deepEqual(delta('under 1 mK','under 1 MK'),[['replaced','mK','MK']]);
  assert.deepEqual(delta('A, B','A B'),[['removed',',',null]]);
  assert.deepEqual(delta('for the the state','for the state'),[['removed','the',null]]);
  assert.equal(pairChanges('for the the state','for the state').ambiguous,true);
  assert.deepEqual(delta('x   glows.','x\nglows.'),[]);
  assert.deepEqual(delta('',''),[]);
});
test('Units, symbols, superscripts, and Unicode are literal, not normalized',()=>{
  const old='🌕 At 200 nm the value $R_A+R_B$ was measured only above 0.9.';
  const now='🌕 At 220 nm the value $R_A−R_B$ was measured above 0.9.';
  assert.deepEqual(delta(old,now),[['replaced','200','220'],['replaced','+','−'],['removed','only',null]]);
  const x=pairChanges(old,now,7,6);
  assert.equal(x.edits[0].prior.start,old.indexOf('200')+7);
  assert.equal(x.edits[0].now.start,now.indexOf('220')+6);
  assert.deepEqual(x.edits.map(e=>e.checks),[['Value or scale'],['Notation'],['Scope or qualification']]);
  assert.deepEqual(terms('𝑇 ≤ 1.2e−5').map(x=>x.key),['𝑇','≤','1.2e−5']);
  assert.throws(()=>pairChanges('','',-1),/Invalid/);
});
test('Changed values and deleted qualifications survive the worker and text-free export',()=>{
  const prior='📌 Run 1.\r\nOnly the driven qubit above 0.2 mK has a confidential narrow response in this device.';
  const source=prior.replace('0.2','0.3').replace('confidential ','');
  const result=analyze(source,'plain',{prior});
  assert.equal(result.revisionFocus.items.length,1);
  const worker=compactReview(result);
  assert.deepEqual(worker.revisionFocus,result.revisionFocus);
  for(const v of [result,worker]){
    const r=createReport({source,result:v,blocks:v.blocks}).revisions;
    const z=r.literal.items[0];
    assert.equal(r.events[z.event].type,'revised');
    assert.equal(z.current.line,2);
    assert.equal(selection(prior,z.edits[0].earlier),'0.2');
    assert.equal(selection(source,z.edits[0].current),'0.3');
    assert.equal(selection(prior,z.edits[1].earlier),'confidential');
    assert.equal(z.edits[1].current,null);
    assert.ok(!JSON.stringify(r).includes('confidential'));
    assert.ok(!JSON.stringify(r).includes('driven qubit'));
  }
  assert.deepEqual(result.summary,analyze(source,'plain').summary);
  assert.equal(analyze(source,'plain').revisionFocus,null);
});
test('Unpaired sentences, invisible comments and bounded alignments never invent hunk offsets',()=>{
  const prior='We measured % old-secret\n the relaxation time at a drive of 40 Hz.';
  const now=prior.replace('old-secret','some new note').replace('40','45');
  const a=structure(prior,'latex'),b=structure(now,'latex');
  const align=compareDrafts(a,b);
  const x=focusRevisions(a,b,align).items[0];
  assert.equal(x.edits.length,1);
  assert.equal(selection(prior,x.edits[0].prior),'40');
  assert.equal(selection(now,x.edits[0].now),'45');
  assert.throws(()=>focusRevisions(b,a,align),/do not match/);
  assert.deepEqual(focusRevisions(a,b,{events:[{type:'removed'},{type:'added'}]}),{items:[]});
  assert.deepEqual(pairChanges('before '.repeat(450),'after '.repeat(401)),{skip:'length',edits:[]});
  assert.deepEqual(pairChanges('','a '.repeat(1601)),{skip:'length',edits:[]});
});
test('The two sets of gaps leave exactly the same tokens in both versions',()=>{
  let seed=203;
  const sample=()=>{seed=(seed*1664525+1013904223)>>>0;return seed;};
  const options=['p','x','𝑇','[MATH]','3','k','X',',','+','-','3.5','Δ','only','\\eqref','—'];
  const gen=()=>Array.from({length:sample()%60},()=>options[sample()%options.length]).join(' ');
  for(let t=0;t<250;t++){
    const a=gen(),b=gen(),c=pairChanges(a,b);
    function retained(s,key){
      const marks=c.edits.map(v=>v[key]).filter(Boolean);
      let z=0;
      for(const m of marks){
        assert.ok(m.start>=z&&m.end>m.start&&m.end<=s.length);
        assert.equal(terms(selection(s,m)).length,m.count);
        z=m.end;
      }
      return terms(s).filter(x=>!marks.some(m=>m.start<=x.start&&m.end>=x.end)).map(v=>v.key);
    }
    assert.deepEqual(retained(a,'prior'),retained(b,'now'));
  }
});
