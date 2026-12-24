'use strict';
// Numeric fixtures test the adapter, not classification performance.
const test=require('node:test');
const assert=require('node:assert/strict');
const {readFileSync}=require('node:fs');
const {resolve}=require('node:path');
const {createHash}=require('node:crypto');
const {analyze,compactReview}=require('../lib/manuscript');
const {adapters}=require('../lib/adapters');
const {inspect,layout}=require('../lib/abstract-scan');
const {prepareLocal,localPayload,readLocal,measured}=require('../lib/local-sentences');
const {createReport}=require('../lib/audit');
const {LocalProcess,validateReply}=require('../lib/deep');
const read=name=>readFileSync(resolve(__dirname,'../examples',name),'utf8').replace(/\r\n/g,'\n');
const sample=read('manuscript.md');
const opts={sentenceEffects:true,neighborhood:true};
function fixture(plan,engine='desklib'){
  const {texts,primary}=plan;
  const digest=createHash('sha256').update(JSON.stringify(texts)).digest('hex');
  const rows=texts.map((t,i)=>({raw:adapters[engine].offsets.map(x=>x+i/64),margin:i/64,clipped:false}));
  return {schema:'paper-lens-scores/2',engine,revision:adapters[engine].revision,fingerprint:digest,
    precision:'fp32',device:'cpu',primary,rows};
}
test('a normalized request preserves all primary inputs including contexts, annotations never reach the detector',()=>{
  const result=analyze(sample);
  const b=prepareLocal(result,sample,opts);
  const c=prepareLocal(compactReview(result),sample,opts);
  assert.deepEqual(c,b);
  assert.deepEqual(prepareLocal(result,sample,{neighborhood:true}).texts,b.texts.slice(0,6));
  assert.deepEqual(layout(result.blocks,true).texts,b.texts.slice(0,b.primary));
  assert.equal(b.primary,6);
  assert.equal(b.texts.length,23);
  assert.match(b.texts[0],/^Can alternating/);
  assert.ok(!b.texts[b.primary].includes('Can alternating'));
  assert.deepEqual(Object.keys(localPayload(b)).sort(),['primary','schema','texts']);
  assert.equal(localPayload(b).schema,'paper-lens-input/2-omissions');
  assert.equal(localPayload(prepareLocal(result,sample)).schema,'paper-lens-input/2');
});
test('readLocal accepts only the selected component, separates channels and rejects missing or stale suffix data',()=>{
  const result=analyze(sample);
  const plan=prepareLocal(result,sample,opts);
  const v=fixture(plan,'luca');
  validateReply(v,plan.texts,'luca',plan.primary);
  assert.throws(()=>validateReply(v,plan.texts,'luca'),/stale/);
  assert.throws(()=>validateReply(v,[...plan.texts].reverse(),'luca',plan.primary),/stale/);
  for(const x of [{...v,primary:5},{...v,rows:v.rows.slice(1)},fixture(plan),{...v,revision:'early'}])
    assert.throws(()=>readLocal(plan,x,'luca'),/match/);
  const forged=structuredClone(v);
  forged.rows.at(-1).margin+=.1;
  assert.throws(()=>readLocal(plan,forged,'luca'),/match/);
  const injected='untrusted field';
  v.comparisons={0:injected};
  v.rows[6].description=injected;
  const e=readLocal(plan,v,'luca');
  assert.equal(JSON.stringify(e).includes(injected),false);
  const [b]=inspect(result.blocks,e,opts);
  const item=measured(e,b).rows[0];
  assert.equal(item.after,v.rows[6].margin);
  assert.deepEqual(item.rawChannels,v.rows[6].raw);
  assert.equal(item.change,item.after-b.raw);
  assert.equal(measured(e,{...b,raw:1234}),undefined);
  assert.equal(measured(e,{...b,engine:'rank'}),undefined);
});
test('the sentences do not create threshold decisions or change paragraph results and summaries',()=>{
  const source=read('paragraphs.md');
  const r=analyze(source);
  const base={paragraphs:true,paragraphSources:r.paragraphSources};
  const review=sentenceEffects=>{
    const options={...base,sentenceEffects};
    const plan=prepareLocal(r,source,options);
    const extra=readLocal(plan,fixture(plan),'desklib');
    const blocks=inspect(r.blocks,extra,options);
    return createReport({source,result:r,blocks,options,extra,imported:true});
  };
  const a=review(false),b=review(true);
  assert.deepEqual(a.research.summary,b.research.summary);
  assert.deepEqual(a.research.paragraphs,b.research.paragraphs);
  assert.deepEqual(a.science,b.science);
  assert.equal(b.settings.detector.source,'imported-unverified');
  assert.deepEqual(b.settings.detector.comparedInputs,{primary:12,additional:32});
  for(const [i,w] of b.research.windows.entries()){
    assert.equal(w.raw,a.research.windows[i].raw);
    assert.equal(a.research.windows[i].sentenceEffects,undefined);
    for(const r of w.sentenceEffects.rows){
      assert.ok(r.start<w.end&&r.end>w.start&&r.line>0&&r.column>0);
      assert.equal(r.above,undefined);
      assert.equal(r.threshold,undefined);
      if(!r.reason)assert.equal(r.remaining+r.words,w.words);
    }
  }
});
test('clipped inputs, clipped remainders, window boundaries and short sentences are explicitly skipped',()=>{
  const r=analyze(sample),plan=prepareLocal(r,sample,opts);
  const v=fixture(plan);
  v.rows[0].clipped=true;
  v.rows[plan.tables[1].rows[0].slot].clipped=true;
  const extra=readLocal(plan,v,'desklib');
  const blocks=inspect(r.blocks,extra,opts);
  assert.equal(measured(extra,blocks[0]).evaluated,0);
  assert.ok(measured(extra,blocks[0]).rows.every(x=>x.reason==='base-clipped'&&x.change==null));
  assert.equal(measured(extra,blocks[1]).rows[0].reason,'clipped');
  assert.equal(measured(extra,blocks[1]).evaluated,5);
  const long=read('long-form.md');
  const p=prepareLocal(analyze(long),long,opts);
  assert.ok(p.tables.some(t=>t.rows.some(r=>r.reason==='part')));
  const short='We wait. '+Array(33).fill('light').join(' ')+'.';
  const q=prepareLocal(analyze(short),short,opts);
  assert.deepEqual(q.tables[0].rows.map(x=>x.reason),['short','remaining']);
  assert.equal(q.primary,undefined);
  assert.equal(readLocal(q,fixture(q),'desklib').comparisons[0].evaluated,0);
});
test('TeX input never reintroduces masked comments or link addresses, and keeps original source positions',()=>{
  const src=read('spacing.tex').replace('% Fictional','% 🌗 PRIVATE-TEST Fictional');
  const plan=prepareLocal(analyze(src),src,opts);
  assert.equal(plan.primary,1);
  assert.equal(plan.texts.length,6);
  assert.ok(plan.texts.every(t=>!/PRIVATE-TEST|example\.invalid|bibliography|\\emph|\\cite|textcolor|blue/.test(t)));
  const q=src.replace('non-\\emph{linear}','non-linear');
  assert.deepEqual(plan.texts,prepareLocal(analyze(q),q,opts).texts);
  assert.match(src.slice(plan.tables[0].rows[0].start),/^A detector/);
  assert.ok(plan.tables[0].rows.some(x=>x.reason==='short'));
  const mismatch=prepareLocal(analyze(src),'',opts);
  assert.ok(mismatch.tables[0].rows.every(x=>x.reason));
});
test('the size and split checks run before starting any classifier',async()=>{
  assert.throws(()=>localPayload({texts:[]}),/eligible/);
  assert.throws(()=>localPayload({texts:Array(1201).fill('short')}),/Too many/);
  assert.throws(()=>localPayload({texts:Array(400).fill('🔭'.repeat(3000))}),/Too many/);
  const p=new LocalProcess({python:'invalid'});
  for(const bad of [true,0,1.2,2,3])await assert.rejects(p.score(['a','b'],bad),/boundary/);
  assert.equal(p.child,undefined);
});
