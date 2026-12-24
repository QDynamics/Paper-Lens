'use strict';
const test=require('node:test');
const assert=require('node:assert/strict');
const {readFileSync}=require('node:fs');
const {units}=require('../research/v2/paragraph-units.cjs');
const {evaluate}=require('../research/v2/paragraph-stat.cjs');
const {analyze}=require('../lib/manuscript');
const {inspect}=require('../lib/abstract-scan');
const sample=n=>'We collected data from the two sensors and compared their estimated noise levels at equal separation '.repeat(26).trim().split(' ').slice(0,n).join(' ')+'.';
test('a scientific paragraph and its segmented input are aligned to application windows',()=>{
  for(const n of [90,120,149,150,171,180,181,239,300,360]){
    const text=sample(n);
    const u=units(text);const r=analyze(text);
    assert.equal(u.n,n);
    assert.equal(u.inputs[0].text,text);
    assert.deepEqual(u.inputs.slice(1).map(x=>x.text),r.blocks.map(b=>b.text));
    assert.equal(u.inputs.slice(1).reduce((a,b)=>a+b.n,0),n);
    for(const [i,x] of u.inputs.slice(1).entries()){
      const value=evaluate(x.text);
      assert.equal(value.n,x.n);
      assert.equal(value.contrast,r.blocks[i].raw);
      if(x.n===120)assert.equal(value.cross,inspect(r.blocks,null,{bodyMetric:'cross'})[i].raw);
    }
  }
});
test('ineligible paragraphs cannot silently become short-window controls',()=>{
  assert.equal(units(sample(89)).skip,'length');
  assert.equal(units(sample(361)).skip,'length');
  assert.equal(units(sample(90)+'\n\n'+sample(100)).skip,'paragraphs');
  assert.equal(units('# Results\n'+sample(110)).skip,'section');
  assert.equal(units('Figure 5. '+sample(105)).skip,'role');
  assert.equal(units('\\begin{proof} '+sample(98)+' \\end{proof}').skip,'scope');
});
test('a numbered figure reference is distinct from an interpretation in that sentence',()=>{
  const mention=units('The apparatus is shown in Fig. 4. '+sample(111));
  assert.equal(mention.figure,true);
  assert.equal(mention.cue,false);
  assert.equal(units('The loss is lower in Fig. 4. '+sample(111)).cue,true);
  assert.equal(units('The upper panel shows a lower loss. '+sample(111)).figure,false);
  const reference=readFileSync(require.resolve('../research/v2/figure-extract.cjs'),'utf8');
  const current=readFileSync(require.resolve('../research/v2/paragraph-units.cjs'),'utf8');
  const term=t=>t.match(/^const cue=.*$/m)[0];
  assert.equal(term(current),term(reference));
});
test('a TeX comment cannot be sent through either experimental path',()=>{
  const u=units('\\emph{We} % SECRET\n'+sample(205));
  assert.ok(u.latex);
  assert.equal(u.inputs.length,3);
  for(const x of u.inputs)assert.doesNotMatch(x.text,/SECRET/);
});
