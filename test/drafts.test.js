'use strict';
const {test}=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs'),path=require('node:path');
const {readText,join,findPhrase,position,interval}=require('../ui/overlap-core');
const {scan,locate,csv,clean}=require('../ui/draft-review');
const {InputError}=require('../ui/pair-core');
const sample=require('../examples/compare-demo.json');
const drafts=['a','b','c'].map(k=>fs.readFileSync(path.join(__dirname,'../examples/draft-'+k+'.txt'),'utf8'));
const plain=s=>readText(s,'plain');
const line='Red blue green yellow black white';
const opts=(source=sample.source)=>({texts:[...drafts.slice(0,2),source]});

test('three versions preserve all four match categories and compare literal punctuation',async()=>{
  const r=await scan({texts:drafts}),v=r.view;
  assert.deepEqual(v.counts,[17,25,42,14]);
  assert.deepEqual(v.sizes,[93,99,98]);
  assert.deepEqual(v.ranges.map(h=>h.state),[1,2,3,0]);
  assert.deepEqual(v.marked,[0,0,0,0]);
  assert.equal(v.summary.total,98);assert.equal(v.summary.checked,98);
  const q=locate(r,v.labels.indexOf(2));
  assert.equal(q.sides[0],null);
  const {original,target,gaps}=q.sides[1];
  assert.equal(original.line,3);assert.equal(target.line,3);
  assert.equal(gaps.length,1);assert.equal(gaps[0].whitespace,false);
  assert.equal(drafts[1].slice(...gaps[0].original).trim(),'<');
  assert.equal(drafts[2].slice(...gaps[0].target).trim(),'>');
  assert.equal(drafts[2].slice(q.current.start,q.current.end),'The');
  assert.ok(locate(r,v.labels.indexOf(3)).sides.every(w=>w.count===1));
  assert.deepEqual(locate(r,v.labels.indexOf(0)).sides,[null,null]);
});

test('case and word boundaries remain exact',()=>{
  const d=plain(line),other=plain(line.toLowerCase());
  assert.deepEqual(join(d,other,d,6).counts,[0,6,0,0]);
  const q=plain(line.replace('black','blacker'));
  assert.deepEqual(join(d,other,q,6).counts,[6,0,0,0]);
  assert.throws(()=>join(d,d,d,0));
  assert.throws(()=>readText('a\0b'));
  assert.throws(()=>readText('a','xml'));
  assert.throws(()=>readText('🧪'.repeat(500001)));
});

test('two adjacent overlapping matches can place one word in both references',()=>{
  const a=plain('We use light to probe coherence'),b=plain('probe coherence in the reference arm');
  const c=plain('We use light to probe coherence in the reference arm');
  const r=join(a,b,c,6);
  assert.deepEqual([...r.labels],[1,1,1,1,3,3,2,2,2,2]);
  assert.equal(findPhrase(r,4,0).sourceWord,4);
  assert.equal(findPhrase(r,4,1).sourceWord,0);
});

test('a soft change of line stays within a paragraph, a blank line separates it',()=>{
  const a=plain(line),b=plain(line.replace('green ','green\n')),c=plain(line.replace('green ','green\n\n'));
  const r=join(a,b,c,6);
  assert.deepEqual(r.valid,[true,true,false]);
  assert.equal(r.isolated,6);
  assert.deepEqual(join(a,c,b,6).counts,[0,6,0,0]);
  assert.ok(findPhrase(join(a,c,b,6),3,0).gaps.every(d=>d.whitespace));
});

test('repeated passages are counted once per word and all occurrences can be located',()=>{
  const a=plain([line,line,line].join('\n\n')),b=plain(line);
  const r=join(a,a,b,6);
  assert.deepEqual(r.counts,[0,0,0,6]);
  for(let j=0;j<3;j++){
    const w=findPhrase(r,4,1,j);
    assert.equal(w.count,3);
    assert.equal(w.original.line,2*j+1);
    assert.equal(a.source.slice(w.original.start,w.original.end),line);
  }
  assert.throws(()=>findPhrase(r,4,1,3));
  assert.throws(()=>findPhrase(r,6,1));
  assert.throws(()=>findPhrase(r,0,2));
});

test('large repeated paragraphs do not create a cartesian product of positions',()=>{
  const d=plain(('pulse '.repeat(110)+'\n\n').repeat(55));
  const r=join(d,d,d);
  assert.equal(r.counts[3],d.tokens.length);
  assert.equal(findPhrase(r,400,0).count,(110-9)*55);
  assert.equal(new Set(r.lookup[0].values()).size,1);
});

test('formula and citation differences remain visible between the matched prose tokens',()=>{
  const a=readText('The device exhibits a dip when $r<1$ and approaches saturation above threshold.','latex');
  const b=readText('The device exhibits a dip when $r>1$ and approaches saturation above threshold.','latex');
  const m=join(a,a,b);
  const w=findPhrase(m,5,0);
  assert.ok(w.gaps.length);
  assert.match(a.source.slice(...w.gaps[0].original),/r<1/);
  assert.match(b.source.slice(...w.gaps[0].target),/r>1/);
  assert.ok(!b.tokens.some(v=>v.word==='1'));
});

test('source offsets preserve CRLF, supplementary characters and original line numbering',()=>{
  const a=plain('🧪 '+line+'\r\n\r\n🧪 '+line);
  assert.equal(interval(a,0,6).column,4);
  assert.deepEqual(position(a.lines,a.tokens[6].start),{line:3,column:4});
  assert.throws(()=>interval(a,-1,6));
  assert.throws(()=>interval(a,0,13));
  assert.equal(clean('\ufeffa\r\nb\rc'),'a\nb\nc');
});

test('only C contributes to quick measurements regardless of the matching drafts and length',async()=>{
  const a=await scan({texts:drafts});
  for(const n of [6,18]){
    const b=await scan({texts:[drafts[2],drafts[2],drafts[2]],length:n});
    assert.deepEqual(a.view.summary,b.view.summary);
    assert.deepEqual(a.view.readings.map(z=>z.raw),b.view.readings.map(z=>z.raw));
    assert.notDeepEqual(a.view.counts,b.view.counts);
  }
});

test('quick score and an independent report on the same text agree on source positions',async()=>{
  for(const [report,count] of [[sample.a,69],[sample.b,0]]){
    const r=await scan({...opts(),report});
    const base=await scan({...opts(),domain:report.settings.domain});
    assert.equal(r.view.summary.alertWords,count);
    assert.equal(r.view.marked.reduce((a,b)=>a+b),count);
    assert.deepEqual(base.view.readings,r.view.readings);
    assert.deepEqual(r.view.summary,base.view.summary);
  }
});

test('the same text with CRLF opens but stale and damaged reports are rejected',async()=>{
  const r=await scan({...opts(sample.source.replace(/\n/g,'\r\n')),report:sample.a});
  assert.equal(r.view.summary.alertWords,69);
  await assert.rejects(scan({...opts(sample.source.replace('Photon','Proton')),report:sample.a}),InputError);
  for(const change of [w=>w.end--,w=>w.firstParagraph++,w=>w.firstSentence++,w=>w.line++,w=>w.section++,
     w=>{w.raw+=0.0000001;w.reference.raw=w.raw;}]){
    const report=structuredClone(sample.a);
    change(report.research.windows[0]);
    await assert.rejects(scan({...opts(),report}),InputError);
  }
});

test('short references, invalid lengths and blank drafts fail closed',async()=>{
  await assert.rejects(scan({texts:['Short paper',drafts[1],drafts[2]]}),InputError);
  await assert.rejects(scan({texts:[drafts[0],' ',drafts[2]]}),InputError);
  await assert.rejects(scan({texts:drafts,length:11}),/Choose/);
  await assert.rejects(scan({texts:drafts,profile:'arbitrary'}),InputError);
  await assert.rejects(scan({texts:[drafts[0],drafts[1],'\ud800']}),InputError);
  await assert.rejects(scan({...opts(),domain:'invalid'}),InputError);
  await assert.rejects(scan({...opts(),budget:'p50'}),InputError);
});

test('no window leaves the score unassigned while the word overlap is inspectable',async()=>{
  const r=await scan({texts:[line,line,line],length:6});
  assert.equal(r.view.summary.coverage,null);
  assert.equal(r.view.summary.checked,0);
  assert.equal(r.view.windows[2],-1);
  assert.equal(r.view.counts[3],6);
  assert.match(csv(r.view),/no-window/);
});

test('three-draft CSV uses numeric offsets and safe categories and never includes prose',async()=>{
  const text='=HYPERLINK("forged") 🧪\n\n'+drafts[2];
  const r=await scan({texts:[drafts[0],drafts[1],text]});
  const table=csv(r.view);
  assert.doesNotMatch(table,/visibility|HYPERLINK|forged|microwave|🧪/);
  let next=0;
  for(const line of table.trim().split('\r\n').slice(1)){
    const fields=line.split(',');
    assert.equal(fields.length,14);
    const [start,end,first,after]=fields.map(Number);
    assert.equal(first,next);
    assert.equal(start,r.view.words[first][0]);
    assert.equal(end,r.view.words[after-1][1]);
    assert.ok(after>first);
    next=after;
  }
  assert.equal(next,r.view.words.length);
});

test('results are invariant under a reference swap except the two exclusive labels',async()=>{
  const a=await scan({texts:drafts}),b=await scan({texts:[drafts[1],drafts[0],drafts[2]]});
  assert.deepEqual([...a.view.labels].map(v=>[0,2,1,3][v]),[...b.view.labels]);
  assert.deepEqual(a.view.summary,b.view.summary);
});
