'use strict';
const fs=require('node:fs');
const path=require('node:path');
const {test}=require('node:test');
const assert=require('node:assert/strict');
const {analyze,compactReview}=require('../lib/manuscript');
const {versionView}=require('../lib/version-comparison');
const {createReport}=require('../lib/audit');
const {run,parse}=require('../scripts/analyze.cjs');
const file=name=>path.resolve(__dirname,'../examples/physics-'+name+'.md');
const read=name=>fs.readFileSync(file(name),'utf8').replace(/\r\n/g,'\n');
const prior=read('initial'),source=read('revised');
const opts={prior,domain:'physics',budget:'p05',versionCheck:true};
const raw=(s=source,v=opts)=>analyze(s,'auto',v);
const report=(s=source,v=opts)=>{
  const r=compactReview(raw(s,v));
  return createReport({source:s,result:r,blocks:r.blocks,options:v,fingerprints:{}});
};
test('Revision score is separate from the primary scan and stays off by default',()=>{
  const base=report(source,{prior}),both=report();
  assert.equal(base.research.versions,null);
  assert.equal(both.settings.versionCheck,true);
  for(const key of ['summary','windows','groups','adjacent'])
    assert.deepEqual(both.research[key],base.research[key]);
  for(const key of ['document','science','revisions','archive'])
    assert.deepEqual(both[key],base[key]);
  const x=both.research.versions;
  assert.equal(x.available,true);
  assert.equal(x.current.words,98);
  assert.equal(x.prior.words,97);
  assert.equal(x.paired.raw,x.final.raw-.5*x.prior.raw);
  assert.equal(x.paired.referenceCount,476);
  assert.equal(x.history.half.human[0],36);
  assert.equal(x.history.half.polish[0],584);
  assert.equal(x.transfer.historicalOnly,true);
  assert.deepEqual(x.transfer.results.half.control.slice(0,2),[8,58]);
  assert.deepEqual(x.transfer.results.half.rewrite.slice(0,2),[3,58]);
  assert.deepEqual(x.transfer.results.half.light.slice(0,2),[3,58]);
  assert.deepEqual(x.transfer.results.humanEdited,[137,328]);
  assert.equal(x.terms.length,new Set(x.terms.map(t=>t.term)).size);
  const strict=versionView(raw().versionPair,{...opts,budget:'p01'});
  assert.equal(strict.paired.raw,x.paired.raw);
  assert.ok(strict.paired.cutoff>x.paired.cutoff);
  assert.equal(strict.history.half.human[0],3);
  assert.equal(strict.history.half.polish[0],544);
  assert.ok(!JSON.stringify(x).includes('a reference pulse to measure'));
});
test('Use two complete English abstracts or explain what was skipped',()=>{
  assert.equal(raw(source,{...opts,rawOnly:true}).versionPair,null);
  assert.equal(raw(source,{...opts,domain:'general'}).versionPair,null);
  assert.equal(raw(source,{versionCheck:true}).versionPair.skip,'prior');
  assert.equal(raw(source,{...opts,prior:source}).versionPair.skip,'unchanged');
  assert.equal(raw('# Abstract\n\nShort version.').versionPair.skip,'length');
  assert.equal(raw(source,{...opts,prior:'# Results\n\nThe width changes.'}).versionPair.side,'prior');
  assert.equal(raw(source+'\n\n'+prior).versionPair.skip,'multiple');
  assert.equal(raw(source.replace('Abstract','Results')).versionPair.skip,'missing');
  assert.equal(raw('# Abstract\n\n'+('статья signal '.repeat(110))).versionPair.skip,'language');
  const v=report(source.slice(12),{...opts,prior:prior.slice(12),profile:'abstract'}).research.versions;
  assert.equal(v.available,true);
  assert.equal(v.paired.raw,report().research.versions.paired.raw);
});
test('Word pairs stay off LaTeX and link to UTF-16 offsets in their own inputs',()=>{
  const latex=t=>'\\begin{abstract}\n'+t.split('\n').slice(2).join(' ').trim().replaceAll('the ','the $\\omega$ ').replace('We ','🙂 We ')+'\n\\end{abstract}';
  const a=latex(prior),b=latex(source);
  const z=report(b,{...opts,prior:a}).research.versions;
  assert.ok(z.available);
  assert.ok(z.terms.some(w=>w.prior.length===2||w.current.length===2));
  assert.ok(Math.abs(z.terms.reduce((v,t)=>v+t.effect,0)-z.paired.raw)<1e-10);
  let separated=0;
  for(const t of z.terms)for(const [key,text] of [['prior',a],['current',b]]){
    const pieces=t[key];
    if(!pieces.length)continue;
    if(pieces.length===2&&text.slice(pieces[0].end,pieces[1].start).includes('$'))separated++;
    assert.equal(pieces.map(p=>{
      const prefix=text.slice(0,p.start).split('\n');
      assert.equal(p.line,prefix.length);assert.equal(p.column,prefix.at(-1).length+1);
      return text.slice(p.start,p.end).toLowerCase();
    }).join(' '),t.term);
  }
  assert.ok(separated>0);
});
test('Terminal requests require a prior, a Physics reference and an active budget',async()=>{
  const f=file('revised'),v=[f,'--prior',file('initial'),'--version-check'];
  assert.throws(()=>parse([f,'--version-check']),/prior/);
  assert.throws(()=>parse([...v,'--raw-only']),/version-check/);
  assert.throws(()=>parse([...v,'--domain','general']),/version-check/);
  const r=await run(parse(v));
  assert.equal(r.research.versions.paired.raw,report().research.versions.paired.raw);
  assert.equal(r.research.versions.prior.line,3);
  assert.match(r.inputs.sha256.previous,/^[0-9a-f]{64}$/);
});
