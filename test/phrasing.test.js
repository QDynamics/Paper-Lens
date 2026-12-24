'use strict';
const {test}=require('node:test');
const assert=require('node:assert/strict');
const {readFileSync}=require('node:fs');
const {analyze}=require('../lib/manuscript');
const {inspect}=require('../lib/abstract-scan');
const {without}=require('../lib/context');
const {reference}=require('../lib/signals');
const {vocabulary,shift,combined}=require('../lib/phrasing');
const model=require('../lib/abstract-language.json');
const text=readFileSync('examples/manuscript.md','utf8');
const analysis=analyze(text);
const summary=require('../research/v2/results/editing-summary.json');
test('the deployment pack agrees with both preregistered gates and contains no evaluation thresholds',()=>{
  const counts=require('../research/v2/results/phrase-counts.json');
  assert.equal(Object.keys(model.weights).length,1414);
  assert.deepEqual(counts.weights,model.weights);
  const settings=require('../research/v2/results/phrase-settings.json');
  for(const name of ['shift','combined']){
    assert.equal(summary.decision[name].passGate,true);
    for(const base of ['physics','base'])assert.deepEqual(model[base][name],settings[base][name]);
    for(const budget of ['p01','p05']){
      const threshold=Math.max(model.base[name][budget],model.physics[name][budget]);
      assert.equal(reference(threshold,'abstract',name,budget,'abstract0').above,false);
      assert.equal(reference(threshold+1e-8,'abstract',name,budget,'abstract0').above,true);
      assert.equal(reference(threshold,'body',name,budget,null),null);
    }
  }
  for(const [k,v] of Object.entries(model.weights)){
    const weights=counts.details[k].map(([a,d])=>Math.log((a+6)/(d+6)));
    assert.ok(weights[0]*weights[1]>0);
    assert.ok(Math.abs(v-Math.min(1.8,Math.max(-1.8,(weights[0]+weights[1])/2)))<1e-12);
  }
});
test('a match counts once, short words participate only in pairs and punctuation stops pairs',()=>{
  const src='  A wave  and\n   a wave, test ATP HxY 123 end';
  const {keep,n}=vocabulary(src);
  assert.equal(n,10);
  assert.equal(keep.get('wave').start,4);
  for(const s of ['ATP','atp','hxy','a','wave test','test atp','test end','123'])assert.ok(!keep.has(s));
  const x=shift(src,{'wave':1,'a wave':2,'end':-1},true);
  assert.equal(x.matches.length,3);
  assert.ok(Math.abs(x.value-1/Math.sqrt(n))<1e-12);
  assert.equal(shift('',{}),null);
  assert.equal(combined(null,1,model.normal),null);
});
test('optional mode changes only eligible abstracts and never changes local contexts',()=>{
  const base=inspect(analysis.blocks,null,{neighborhood:true});
  for(const engine of ['shift','combined']){
    const out=inspect(analysis.blocks,null,{abstractMetric:engine,neighborhood:true});
    for(const [i,b] of out.entries()){
      if(b.ref!=='abstract'){assert.deepEqual(b,base[i]);continue;}
      assert.equal(b.engine,engine);
      assert.equal(b.validation.alerts,summary.other.strict[engine]['physics-p05'].rate[0]);
      assert.equal(b.check.role,'abstract0');
      assert.ok(b.phrasing.items.length>0);
      assert.deepEqual(b.neighborhood,base[i].neighborhood);
      assert.equal(b.neighborhood.method,'rank');
      const total=b.phrasing.items.reduce((s,x)=>s+x.contribution,b.phrasing.rankPart+b.phrasing.intercept);
      assert.ok(Math.abs(total-b.raw)<1e-10);
      for(const part of b.phrasing.items){
        assert.ok(b.start<=part.start&&part.end<=b.end);
        assert.equal(b.view.slice(part.start-b.start,part.end-b.start).toLowerCase().replace(/\s+/g,' '),part.term);
        const delta=without(b,part);
        assert.ok(delta&&Number.isFinite(delta.raw)&&delta.words<b.n);
      }
    }
  }
  assert.throws(()=>inspect(analysis.blocks,null,{abstractMetric:'typo'}));
  assert.deepEqual(base,inspect(analysis.blocks,null,{neighborhood:true}));
});
test('word links use the raw UTF-16 span across newlines, math and prior astral symbols',()=>{
  const src='Abstract\r\n🧪  A detailed   study of $t_0$ and of all physical limitations. '+'A comprehensive analysis of such an experiment is given here. '.repeat(11);
  const [b]=inspect(analyze(src).blocks,null,{abstractMetric:'combined'});
  const part=b.phrasing.items.find(x=>x.term==='a comprehensive');
  assert.equal(src.slice(part.start,part.end),'A comprehensive');
  assert.equal(src.indexOf('A comprehensive'),part.start);
  assert.equal(b.phrasing.items.some(x=>x.term.includes('t_0')),false);
  assert.equal(b.phrasing.items.filter(x=>x.term==='a comprehensive').length,1);
});
