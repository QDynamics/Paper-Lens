'use strict';
const test=require('node:test');
const assert=require('node:assert/strict');
const {readFileSync}=require('node:fs');
const {analyze,compactReview}=require('../lib/manuscript');
const {lexical,makeIndex,retrieve,distinct}=require('../lib/trace');
const {questions}=require('../ui/reader');
const sample=readFileSync(require('node:path').join(__dirname,'..','examples','manuscript.md'),'utf8');

test('a distinct figure match needs two adjacent pairs and competing captions',()=>{
  const index=makeIndex(['Charge trapping changes the optical resonance frequency.','A spin-filtered voltage scan and dark frames.','Microwave sources and an external current supply.']);
  const query=lexical('Figure 9. The optical resonance frequency follows the charge trapping rate.');
  const rows=retrieve(index,query);
  assert.equal(rows[0].id,0);
  assert.ok(distinct(rows,3));
  assert.equal(distinct(rows,1),false);
  assert.equal(distinct([rows[0],{...rows[0],score:rows[0].score*.34}],3),false);
  assert.equal(distinct([rows[0],{...rows[0],score:rows[0].score*.32}],3),true);
  assert.equal(distinct([{...rows[0],phrases:['one']}],3),false);
  assert.equal(distinct([],3),false);
});
test('an abstract paragraph connects to a result and an introduction with inspectable terms',()=>{
  const r=compactReview(analyze(sample));
  const {routes}=r.checks.trace;
  const first=routes.find(x=>x.source===0);
  const result=first.matches.find(x=>r.doc.paragraphs[x.target].kind==='results');
  assert.ok(result.words.includes('errors'));
  assert.ok(first.matches.some(x=>r.doc.paragraphs[x.target].kind==='introduction'));
  const figure=routes.flatMap(r=>r.matches).find(x=>x.how==='reference');
  assert.equal(figure.key,'figure:2');
  assert.equal(figure.panel,'a');
  assert.equal(r.doc.paragraphs[figure.target].kind,'caption');
  assert.deepEqual(r.checks.trace,analyze(sample,'auto',{budget:'p01',domain:'general'}).checks.trace);
});
test('unrelated cross-references, competing explanations and missing figures stay separate',()=>{
  const p='The membrane resonator amplitude decreases with the input pump power.';
  const captions='\n\nFigure 4: The membrane resonator amplitude decreases with the input pump power.\n\nFigure 5: Temperature calibration by independent thermistors at the cryostat base plate.';
  const run=s=>analyze('# Results\n\n'+s+captions);
  const candidate=run(p);
  const first=d=>d.checks.trace.routes[0];
  assert.equal(first(candidate).matches[0].how,'caption candidate');
  assert.equal(candidate.checks.findings.filter(x=>x.rule==='figure-comparison').length,0);
  const unrelated=run('See Fig. 5. '+p);
  assert.equal(first(unrelated).matches[0].how,'reference');
  assert.equal(first(unrelated).matches[0].key,'figure:5');
  assert.equal(first(unrelated).matches.length,1);
  const missing=run('See Fig. 3. '+p);
  assert.deepEqual(first(missing).unresolved,['figure:3']);
  assert.equal(first(missing).matches.length,0);
});
test('routes survive reordered chapters and suppress accidental single-term matches',()=>{
  const result='## Results\nThe charge noise in our membrane resonator reached a minimum.';
  const intro='## Introduction\nHow can we suppress charge noise in a membrane resonator?';
  const falseFriend='## Discussion\nThe noise spectrum of the amplifier was measured independently.';
  for(const parts of [[intro,result,falseFriend],[result,falseFriend,intro]]){
    const d=analyze(parts.join('\n\n'));
    const from=d.checks.trace.routes.find(x=>d.doc.paragraphs[x.source].kind==='introduction');
    assert.equal(from.matches.length,1);
    assert.equal(d.doc.paragraphs[from.matches[0].target].kind,'results');
  }
});
test('reader prompts match the requested background or section',()=>{
  assert.notDeepEqual(questions('field','abstract'),questions('learner','abstract'));
  for(const name of ['figure','introduction','abstract','results'])assert.equal(questions('field',name).length,5);
  assert.match(questions('neighbor','figure')[2],/uncertainty/);
  assert.match(questions('neighbor','introduction')[1],/ambiguity/);
});
