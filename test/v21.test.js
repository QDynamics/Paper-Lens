'use strict';
const test=require('node:test');
const assert=require('node:assert/strict');
const {analyze,compactReview}=require('../lib/manuscript');
const {compareSections}=require('../lib/section-review');
const {prepareLocal,readLocal,localPayload}=require('../lib/local-sentences');
const {inspect}=require('../lib/abstract-scan');
const {compare}=require('../scripts/compare-grammarly.cjs');
const {createReport,inputDigests}=require('../lib/audit');
const {adapters}=require('../lib/adapters');
const {reference}=require('../lib/signals');
const {textReview}=require('../lib/text-review');
test('a historical paired report stays readable but cannot be combined with a newer parser',()=>{
  const {read,combine}=require('../ui/pair-core');
  const a=require('../examples/compare-demo.json').a;
  assert.throws(()=>combine(read(a),read({...a,version:'2.1.0'})),/版本不同/);
});
const options={profile:'introduction',domain:'physics',budget:'p05'};
const line='An optical resonator tracks the slow drift of the field inside the evacuated chamber. ';
const part=line.repeat(6)+'We measure the splitting at $H_0$. The phase depends on the angle $\\theta$.';
const source=part+'\n\nHere we introduce a resonator control. '+line.repeat(10)+'The signal vanishes because the beams interfere.';
const fake=(p,k='luca')=>({engine:k,revision:adapters[k].revision,device:'cpu',precision:'fp32',
  schema:'paper-lens-scores/2',primary:p.primary,rows:p.texts.map((_,i)=>({clipped:false,margin:i,raw:adapters[k].offsets.map(z=>z+i)}))});
test('inline TeX math alone has equal auto, plain and TeX payloads, punctuation and UTF-16 highlights',()=>{
  for(const punctuation of ['.',',','?','!',':',';']){
    const input='🪐 '+line.repeat(5)+'Observe the line at $B_z$'+punctuation+' The final phase is $\\theta$.';
    const r=['auto','plain','latex'].map(f=>analyze(input,f,options));
    for(const x of r){
      const b=x.blocks[0];
      assert.equal(b.end,input.length);
      assert.equal(b.view.length,b.end-b.start);
      assert.ok(b.text.includes('line at'+punctuation));
      assert.ok(b.text.endsWith('phase is.'));
      assert.equal(b.raw,r[0].blocks[0].raw);
      assert.equal(b.text,r[0].blocks[0].text);
      assert.deepEqual(prepareLocal(x,input,{flow:true,sentenceEffects:true}).texts,
        prepareLocal(r[0],input,{flow:true,sentenceEffects:true}).texts);
    }
  }
});
test('no new TeX mode for amounts and percentages, no new plaintext in masked requests',()=>{
  const f=analyze(line.repeat(5)+'Costs were $12 and $14. Loss was 5% in June.','auto');
  assert.equal(f.doc.tex,false);
  assert.match(f.blocks[0].text,/12 and .*14\. Loss was 5% in June/);
  const s=source.replace('angle','angle % HIDDENCODE\n');
  const r=analyze(s,'latex',options);
  assert.doesNotMatch(JSON.stringify(localPayload(prepareLocal(r,s,{flow:true}))),/HIDDENCODE|theta|H_0/);
});
test('a real paragraph boundary gets one context link with exact sentence boundaries and anchors',()=>{
  const r=analyze(source,'auto',options);
  assert.equal(r.flow.links.length,1);
  const l=r.flow.links[0],bridge=r.flow.rows[l.row];
  assert.equal(bridge.start,r.doc.sentences[r.doc.paragraphs[0].sentences.at(-2)].start);
  assert.equal(bridge.end,r.doc.sentences[r.doc.paragraphs[1].sentences[1]].end);
  for(const {left,right} of l.shared)assert.equal(source.slice(left.start,left.end).toLowerCase(),source.slice(right.start,right.end).toLowerCase());
  assert.ok(l.shared.length);
  assert.ok(r.flow.paragraphs[1].cues.some(c=>c.label==='Contribution'));
  for(const p of r.flow.paragraphs)if(p.groups.length)
    assert.equal(p.groups.reduce((s,id)=>s+r.flow.rows[id].n,0),r.flow.rows[p.whole].n);
  const two=analyze('# Introduction\n'+part+'\n\n# Results\n'+part);
  assert.equal(two.flow.links.length,0);
});
test('selected profile is the only source of highlights, strict cutoffs and excluded windows stay excluded',()=>{
  const rows=[120,120,80].map((n,id)=>{
    const raw=id?0:2,ref=n===120?'body':'short',role='introduction'+(n===120?120:60);
    return {kind:'introduction',section:0,n,id,engine:'luca',ref,role,raw,check:reference(raw,ref,'luca','p05',role)};
  });
  const original=structuredClone(rows);
  const [x]=compareSections(rows,options);
  assert.deepEqual(rows,original);
  assert.deepEqual(x.changes,[1,2]);
  assert.equal(x.body,320);assert.equal(x.intro,120);
  assert.equal(x.mean.score,rows.reduce((t,b)=>t+b.n*b.check.centile,0)/320);
  assert.deepEqual(compareSections(rows,{domain:'general'}),[]);
  assert.deepEqual(compareSections(rows,{rawOnly:true}),[]);
  assert.equal(compareSections(rows.slice(0,1))[0].mean,undefined);
  rows[1].clipped=true;
  assert.equal(compareSections(rows)[0].mean,undefined);
  assert.equal(compareSections(rows)[0].skipped,1);
  rows[0].role='figure120';
  assert.equal(compareSections(rows)[0].words,80);
  const cut=rows[2].check.threshold;
  assert.equal(reference(cut,'short','luca','p05','introduction60').above,false);
});
test('a combined local request isolates primary scores and reports actual scores without repeating the draft',async()=>{
  const r=analyze(source,'auto',options);
  const p=prepareLocal(r,source,{flow:true,sentenceEffects:true});
  assert.deepEqual(p,prepareLocal(compactReview(r),source,{flow:true,sentenceEffects:true}));
  assert.deepEqual(p.texts.slice(0,p.primary),prepareLocal(r,source).texts);
  const e=fake(p);e.rows[p.flow.at(-1)].clipped=true;
  const extra=readLocal(p,e,'luca'),blocks=inspect(r.blocks,extra,options);
  const report=createReport({result:r,source,extra,blocks,options,fingerprints:await inputDigests(source,'',[])});
  assert.equal(report.version,'2.1.0');
  assert.equal(report.research.flow.rows.at(-1).local.raw,null);
  assert.equal(report.research.flow.rows.at(-1).local.clipped,true);
  assert.equal(report.settings.flowScores,true);
  assert.doesNotMatch(JSON.stringify(report.research.flow),/An optical resonator/);
  assert.match(textReview(report),/PARAGRAPHS AND TRANSITIONS/);
  const sidebar='Possible AI text detected 24%\nStrong\nWe measure the splitting at $H_0$. The phase depends on the angle';
  const pair=compare(source,report,sidebar);
  assert.equal(pair.grammarly.percent,24);assert.equal(pair.grammarly.anchors.length,1);
  assert.ok(pair.grammarly.anchors[0].windows.length);
  assert.doesNotMatch(JSON.stringify(pair),/splitting/);
  assert.throws(()=>compare(source+'!',report,sidebar),/fingerprint/);
  assert.throws(()=>compare(source,report,'Possible AI text detected 170%'));
  assert.throws(()=>readLocal(p,{...e,primary:p.primary+1},'luca'));
});
