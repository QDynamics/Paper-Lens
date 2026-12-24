'use strict';
const {test}=require('node:test');
const assert=require('node:assert/strict');
const {resolve}=require('node:path');
const {readFileSync}=require('node:fs');
const {structure}=require('../lib/structure');
const {science}=require('../lib/science');
const {analyze,makeRunner}=require('../lib/manuscript');
const {parse,run}=require('../scripts/analyze.cjs');
const {reviseObservations}=require('../lib/observation');
const definition=require('../lib/observation-policy');
const path=resolve(__dirname,'../examples/observation.md');
const text=readFileSync(path,'utf8').replace(/\r\n?/g,'\n');
const selected=c=>c.findings.find(f=>f.rule==='abstract-value');
test('review keeps original link, arithmetic and full explanation',()=>{
  const doc=structure(text);
  const base=science(doc),before=structuredClone(base);
  const next=reviseObservations(doc,base);
  assert.deepEqual(base,before);
  const a=selected(before),b=selected(next);
  assert.equal(a.status,'conflict');
  assert.equal(b.status,'insufficient');
  assert.equal(b.contextReview.before,a.status);
  assert.equal(b.contextReview.code,'variant');
  assert.equal(b.arithmetic,a.arithmetic);
  assert.deepEqual(b.evidence.slice(0,a.evidence.length),a.evidence);
  assert.deepEqual(b.anchor,a.anchor);
  assert.equal(b.contextReview.shared.length,3);
  const extra=b.evidence.at(-1);
  assert.equal(text.slice(extra.start,extra.end),'modified');
  assert.deepEqual(reviseObservations(doc,next),next);
  assert.deepEqual(analyze(text).checks,next);
  assert.deepEqual(next.trace,base.trace);
});
test('no promotion, no direct change to language classification',()=>{
  const same=text.replace('modified ','');
  const aligned=same.replace('23 percent','14 percent');
  for(const t of [text,same,aligned]){
    const doc=structure(t);
    const base=science(doc);
    const r=analyze(t);
    if(t!==text)assert.deepEqual(r.checks,base);
    assert.deepEqual(r.summary,analyze(t,'auto',{prior:'Unrelated version.'}).summary);
    assert.equal(r.inspection.length,1);
    assert.equal(r.inspection[0].finding,selected(r.checks).id);
  }
  const go=makeRunner();
  assert.equal(selected(go({text,id:0,options:{}}).result.checks).contextReview.code,'variant');
  assert.equal(selected(go({text:same,id:1,options:{}}).result.checks).status,'conflict');
  assert.equal(selected(go({text:aligned,id:2,options:{}}).result.checks).status,'supported');
});
test('CLI supplies exact locations, restrained outcomes and study limits',async()=>{
  const r=await run(parse([path,'--raw-only']));
  const f=selected(r.science);
  assert.deepEqual(r.science.observationStudy,definition);
  assert.equal(definition.confirmed,0);
  assert.equal(definition.recall,null);
  assert.deepEqual(definition.synthetic.after,[27,57]);
  assert.equal(f.status,'insufficient');
  assert.equal(f.requiresManualComparison,true);
  assert.equal(f.anchor.line,2);
  for(const x of f.contextReview.shared){
    assert.equal(x.abstract.line,2);
    assert.equal(x.body.line,5);
    assert.equal(text.slice(x.abstract.start,x.abstract.end),text.slice(x.body.start,x.body.end));
  }
});
