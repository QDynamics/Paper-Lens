'use strict';
const {test}=require('node:test');
const assert=require('node:assert/strict');
const {scan,csv}=require('../ui/draft-changes');
const {readText}=require('../ui/overlap-core');
const {cautions}=require('../ui/ambiguity');
const [old,now]=["With the shutter closed we measured the stray photon count for each detector with a sub-milliwatt incident beam.\n\nAt the higher bias we measured the stray photon count for each detector over ten cycles.","With the shutter closed we measured the stray photon count for each detector with a sub-microwatt incident beam.\n\nAt the higher bias we measured the stray photon count for each detector over ten cycles."];
const view=async(a,c,k=10)=>await scan({texts:[a,'',c],length:k,format:'plain'});
const phrase='the emitted light crosses the interferometer twice';
test('unit change, repeated short phrase, unchanged scores and identical CSV',async()=>{
  const s=await view(old,now),orig=structuredClone(s.view),before=csv(s.view);
  const x=cautions(s);
  assert.deepEqual(x.counts,[1,18,19]);
  assert.equal(x.codes[15],1);
  assert.equal(x.codes[16],0);
  assert.equal(x.detail(16),null);
  const pieces=x.detail(15).surface.map(({start,end},i)=>[old,now][i].slice(start,end));
  assert.deepEqual(pieces,['sub-milliwatt','sub-microwatt']);
  const y=x.detail(4);
  assert.equal(y.surface,null);
  for(const side of y.other){
    assert.equal(side.target.line,3);assert.equal(side.span.after-side.span.first,6);
    assert.equal(now.slice(side.target.start,side.target.end),'we');
  }
  assert.deepEqual(s.view,orig);assert.equal(csv(s.view),before);
});
test('a nearer repeated phrase has alternatives in the old version only',async()=>{
  const base='At the shortest wavelength '+phrase+' with weak damping.';
  const other='For high power '+phrase+' before amplification.';
  const r=await view(base+'\n\n'+other,base);
  const ix=r.c.tokens.findIndex(t=>t.word==='emitted');
  const d=cautions(r).detail(ix);
  assert.ok(d.other[0]&&!d.other[1]);
  const s=await view(base,other+'\n\n'+base);
  const j=s.c.tokens.findLastIndex(t=>t.word==='emitted');
  const q=cautions(s).detail(j);
  assert.ok(!q.other[0]&&q.other[1]);
});
test('do not silently treat intervening signs, case changes or adjacent paragraphs as identical',async()=>{
  const core='we read the first five modes';
  const sentence='In the closed loop '+core+' during calibration.';
  for(const other of ['we read THE first five modes','we read < the first five modes','we read the\n\nfirst five modes']){
    const r=await view(sentence+'\n\n'+other,sentence);
    assert.deepEqual(cautions(r).counts,[0,0,0]);
  }
});
test('punctuation at an edge can differ even when the token matches',async()=>{
  const x='The position reference was adjusted with a calibrated power meter';
  const r=await view(x+'.',x+'!');
  const notes=cautions(r);
  assert.deepEqual(notes.counts,[1,0,1]);
  const last=notes.detail(r.c.tokens.length-1);
  assert.ok(last.surface);assert.ok(!last.other.some(Boolean));
});
test('no advisory for identical ordinary spans or an entirely unresolved duplicate',async()=>{
  const x='Our calibration uses isolated reference pulses injected after the second attenuator.';
  assert.deepEqual(cautions(await view(x,x)).counts,[0,0,0]);
  assert.deepEqual(cautions(await view(x+'\n\n'+x,x)).counts,[0,0,0]);
});
test('a repeated sequence and a different complete form count only once per location',()=>{
  const a=readText('These pairs travel through the second channel. Then other pairs travel through the second channel.');
  const c=readText('These pairs travel through the second channel!');
  const v={a,c,view:{old:Int32Array.from(c.tokens,(_,i)=>i)}};
  const q=cautions(v);
  assert.equal(q.codes.at(-1),3);
  assert.deepEqual(q.counts,[1,6,6]);
});
test('positions are UTF-16 offsets, including astral symbols and repeated adjacent whitespace',async()=>{
  const x='🔬 The signal is divided between the two independent detectors with delay';
  const q=await view(x+'—limited readout.',x+'—controlled readout.');
  const note=cautions(q).detail(q.c.tokens.findIndex(t=>t.word==='delay'));
  const s=note.surface[1];
  assert.equal(q.c.source.slice(s.start,s.end),'delay—controlled');
});
