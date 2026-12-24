'use strict';
const {test}=require('node:test');
const assert=require('node:assert/strict');
const {compareDrafts}=require('../lib/revision');
const {analyze}=require('../lib/manuscript');
const {createReport}=require('../lib/audit');
const single='We measured the longitudinal decay of the electron spin in a weak field and calibrated the microwave drive with a separate optical reference.';
const separated='We measured the longitudinal decay of the electron spin in a weak field. We calibrated the microwave drive with a separate optical reference.';
for(const [type,before,now] of [['split',single,separated],['merge',separated,single]]){
  test(type+' is suggested alongside primary events and report omits earlier text',()=>{
    const result=analyze(now,'plain',{prior:before});
    const rev=result.revisions;
    assert.equal(rev.suggestions.length,1);
    assert.equal(rev.suggestions[0].type,type);
    assert.equal(rev.counts[type==='split'?'added':'removed'],1);
    const r=createReport({source:now,result,blocks:result.blocks});
    assert.ok(!JSON.stringify(r).includes('longitudinal decay of the electron'));
    assert.ok(r.revisions.suggestions[0].anchor.line>0);
    assert.equal(Boolean(r.revisions.suggestions[0].related),type==='split');
  });
}
test('A drift between independent paragraphs does not count as a sentence split',()=>{
  const lines=separated.replace('. We calibrated','.\n\nWe calibrated');
  assert.equal(compareDrafts(single,lines).suggestions.length,0);
});
test('Content overlap between aligned neighbours can identify extensive reordering',()=>{
  const flank='The pulse traverses the cell twice.';
  const end='We turn to the temperature measurements.';
  const before=flank+' Strong absorption obscures the narrow transverse resonance inside the cavity. '+end;
  const after=flank+' Inside our cavity, the resonance becomes completely obscured by transverse absorption. '+end;
  const r=compareDrafts(before,after);
  assert.equal(r.counts.revised,1);
  assert.match(r.events[0].method,/neighbours/);
});

const {revisionScope}=require('../lib/revision-scope');
const {compactReview}=require('../lib/manuscript');
const {structure}=require('../lib/structure');
test('A deletion-only revision keeps sentence context. The removed text stays private.',()=>{
  const before='We recover the confidential signal throughout the weak drive limit.';
  const now=before.replace('confidential ','');
  const current=analyze(now,'plain',{prior:before});
  const {affected}=current;
  assert.equal(affected.items.length,1);
  assert.equal(affected.changed,0);
  assert.equal(affected.review,current.doc.tokens.length);
  assert.equal(affected.unaligned,0);
  const result=compactReview(current);
  const obj=createReport({source:now,result,blocks:result.blocks});
  assert.equal(obj.revisions.affected.sentences[0].anchor.end,now.length);
  assert.ok(!JSON.stringify(obj.revisions).includes('confidential'));
  assert.equal(obj.revisions.affected.reviewWords,affected.review);
  assert.equal(obj.revisions.affected.markedWords,0);
  assert.equal(obj.revisions.affected.totalWords,current.doc.tokens.length);
  assert.ok(!JSON.stringify(obj.revisions).includes('weak drive'));
});
test('A moved sentence is excluded. Unknown alignment remains identifiable.',()=>{
  const a='We measure two transitions under a weak bias field.';
  const b='The response has a sharp peak at resonance.';
  const c='Line broadening follows the inverse pulse duration.';
  const now=[b,a,c].join(' ');
  const result=analyze(now,'plain',{prior:a+' '+b});
  assert.ok(result.revisions.counts.moved);
  assert.equal(result.affected.items.length,1);
  assert.equal(result.affected.items[0].paired,false);
  assert.equal(result.affected.unaligned,result.affected.review);
  assert.equal(now.slice(result.affected.items[0].start),c);
  assert.equal(analyze(now,'plain').affected,null);
  assert.deepEqual(analyze(now,'plain').summary,result.summary);
});
test('Area offsets are for the actual draft, including UTF-16 and mixed line breaks',()=>{
  const head='A magnetic probe 🧲 records the signal.\r\n\r\n';
  const tail='The reflected signal grows when the applied field increases.';
  const source=head+tail;
  const prior=source.replace('grows','decreases');
  const result=analyze(source,'plain',{prior});
  const obj=createReport({source,result,blocks:result.blocks});
  const s=obj.revisions.affected.sentences[0];
  assert.equal(s.paired,true);
  assert.equal(s.markedWords,1);
  assert.equal(s.anchor.line,3);
  assert.equal(source.slice(s.anchor.start,s.anchor.end),tail);
  assert.throws(()=>revisionScope(structure('Something else.','plain'),result.revisions),/Stale/);
});
test('Check changes outside TeX comments. Retained technical words do not acquire an AI label.',()=>{
  const prior=String.raw`\section{Results}
We observe a narrow peak in the response. % private line
The fitted peak becomes narrower under cooling.`;
  const after=prior.replace('narrow peak','single peak').replace('private line','an unrelated secret');
  const result=analyze(after,'latex',{prior});
  assert.equal(result.affected.items.length,1);
  const one=result.affected.items[0];
  assert.equal(after.slice(one.start,one.end),'We observe a single peak in the response.');
  assert.ok(one.marked<one.words);
  assert.equal(one.raw,undefined);
  assert.equal(one.above,undefined);
  assert.deepEqual(result.blocks,analyze(after,'latex').blocks);
});
