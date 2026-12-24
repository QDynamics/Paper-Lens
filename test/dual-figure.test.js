'use strict';
const test=require('node:test');
const assert=require('node:assert/strict');
const {createHash}=require('node:crypto');
const {wordPattern,structure}=require('../lib/structure');
const {windows}=require('../lib/signals');
const {checkText,selectArticle,same}=require('../research/v2/dual-figure.cjs');
const tokens=s=>[...s.matchAll(wordPattern)];
const fill=(s,n=120)=>s+' '+'spin '.repeat(n-tokens(s).length).trim()+'.';
const stamp=t=>createHash('sha256').update(t).digest('hex');
function paper(text,labels){
  const locations=tokens(text).map(m=>[m.index,m.index+m[0].length]);
  return {paper:11472,part:'test',text,locations,digest:stamp(text),labels};
}
test('numbered figure screen agrees with the app and requires a clue in the same visible sentence',()=>{
  const s=fill('Figure 12 shows a lower background after cooling.');
  assert.equal(checkText(s).eligible,true);
  assert.equal(windows(structure(s))[0].numberedFigure,true);
  assert.equal(checkText(s).cue,true);
  assert.equal(checkText(fill('The residual is lower. Figure 4 contains the trace.')).cue,false);
  for(const item of [fill('The figure shows lower counts.'),fill('Figure 2. Response.'),fill('See Figure 2.',119),fill('Table 3 shows a change.')])
    assert.equal(checkText(item).eligible,false);
});
test('the dual comparison retains labels 1 and 3. Sliding across unknown words cannot make a pure rewrite',()=>{
  const text=fill('Figure 7 compares the population after each pulse.');
  for(const tag of [0,1,2,3]){
    const rec=paper(text,Array(120).fill(tag));
    const [x]=selectArticle(rec).selected;
    assert.equal(x.mix[tag],120);
    assert.equal(x.origin,tag===0?'original':tag===2?'paraphrase':'mixed');
  }
  const z=paper(text,[1,...Array(119).fill(2)]);
  assert.equal(selectArticle(z).selected[0].origin,'mixed');
  z.digest='bad';assert.throws(()=>selectArticle(z));
});
test('numbered window selection has stable ordering and UTF-16 coordinates across a boundary',()=>{
  const text=fill('🔬 In Figure 5, the two traces overlap.')+' '+fill('In Figure 6 the counts increase.');
  const z=paper(text,[...Array(120).fill(0),...Array(120).fill(2)]);
  const picked=selectArticle(z).selected;
  assert.deepEqual(picked.map(x=>x.origin),['original','paraphrase']);
  assert.deepEqual(picked.map(x=>x.order),[0,1].map(i=>stamp('evidence:11472-'+i)));
  z.locations[120]=[0,1];assert.throws(()=>selectArticle(z));
});
test('spacing sensitivity retains the 120-token sequence',()=>{
  const t=fill('The response ( see Fig . 2 ) falls by 2 % .');
  const fixed=same(t);
  assert.ok(fixed.includes('(see Fig. 2) falls by 2%.'));
  assert.deepEqual(tokens(fixed).map(m=>m[0]),tokens(t).map(m=>m[0]));
  assert.equal(same(fill('Figure 2 shows two curves.',121)),null);
});
