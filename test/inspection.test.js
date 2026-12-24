'use strict';
const {test}=require('node:test');
const assert=require('node:assert/strict');
const {readFileSync}=require('node:fs');
const {analyze}=require('../lib/manuscript');
const {centers,contextSlices}=require('../lib/neighborhood');
const {layout,inspect,empirical}=require('../lib/abstract-scan');
const {adapters}=require('../lib/adapters');
const {summarize}=require('../lib/signals');
const {scales,envelope,closest}=require('../ui/plot');
const {parseData}=require('../lib/datasets');
const example=readFileSync('examples/manuscript.md','utf8');
const result=analyze(example);
const one=result.blocks.find(r=>r.ref==='abstract');
const indices=n=>Array.from({length:n},(_,i)=>'t'+i).join(' ');

test('60-word contexts partition each abstract at each legal length, ties to the left',()=>{
  for(let n=80;n<=360;n++){
    const view=indices(n),spans=contextSlices(view);
    assert.ok(spans.length>=2&&spans.length<=16);
    for(const step of [20,60]){
      const slices=centers(n,step);
      assert.equal(slices[0].lo,0);
      assert.equal(slices.at(-1).hi,n);
      for(const [i,s] of slices.entries()){
        if(i)assert.equal(s.lo,slices[i-1].hi);
        assert.ok(s.lo>=s.i&&s.hi<=s.i+60&&s.lo<s.hi);
        const seg=spans.find(x=>x.i===s.i);
        if(step===60)assert.deepEqual(seg.coarse,[s.lo,s.hi]);
        else assert.equal(view.slice(seg.start,seg.end),indices(n).split(' ').slice(s.lo,s.hi).join(' '));
        assert.equal(seg.text.split(' ').length,60);
        for(const k of [s.lo,s.hi-1]){
          const dist=t=>Math.abs(k+0.5-(t.i+30));
          const other=slices.reduce((a,b)=>dist(b)<dist(a)?b:a);
          assert.equal(other.i,s.i);
        }
      }
    }
  }
  for(const n of [0,60,79,361,500])assert.deepEqual(contextSlices(indices(n)),[]);
});

test('enabling context leaves the main scan unchanged and does not count any word twice',()=>{
  const a=inspect(result.blocks),b=inspect(result.blocks,null,{neighborhood:true});
  assert.equal(layout(result.blocks,false).texts.length,result.blocks.filter(b=>b.eligible).length);
  assert.deepEqual(summarize(a,result.doc.tokens.length),summarize(b,result.doc.tokens.length));
  const panel=b[one.id].neighborhood;
  assert.ok(panel.complete);
  assert.equal(panel.rows.reduce((s,x)=>s+x.hi-x.lo,0),one.n);
  assert.ok(panel.cutoff>=panel.general);
  assert.equal(panel.validation.n,962);
  assert.ok(b.filter(x=>x.neighborhood).every(x=>x.kind==='abstract'));
  assert.ok(!result.blocks.some(x=>x.neighborhood));
  assert.equal(empirical('caption','desklib','p05','physics'),null);
});

test('a clipped context suspends maxima for the entire abstract only, with exact request shape',()=>{
  const opt={neighborhood:true,budget:'p05',domain:'physics'};
  const plan=layout(result.blocks,true);
  const payload={schema:'paper-lens-scores/2',engine:'desklib',revision:adapters.desklib.revision,
    device:'cpu',precision:'fp32',rows:plan.texts.map(()=>({margin:22,raw:[22],clipped:false}))};
  const ok=inspect(result.blocks,payload,opt)[one.id];
  assert.ok(ok.check&&ok.neighborhood.complete);
  assert.equal(ok.neighborhood.words,one.n);
  payload.rows.at(-1).clipped=true;
  const part=inspect(result.blocks,payload,opt)[one.id];
  assert.ok(part.check&&!part.neighborhood.complete);
  assert.equal(part.neighborhood.words,null);
  assert.equal(part.neighborhood.max,null);
  assert.equal(part.neighborhood.rows.filter(r=>r.above).length,0);
  assert.throws(()=>inspect(result.blocks,payload,{}));
  assert.throws(()=>inspect(result.blocks,null,{domain:'physics1'}));
});

test('log axis placement and error limits leave evidence untouched',()=>{
  const [r]=parseData(JSON.stringify({figure:'f',xScale:'log10',yScale:'ln',points:[[10,10,2],[1,1,1.1],[100,100]]}));
  const prior=JSON.stringify(r),plot=scales(r);
  assert.equal(plot.invalid,1);
  assert.equal(plot.xy[1].x,302);
  assert.equal(closest(plot.xy,316),1);
  assert.equal(closest(plot.xy,-100),0);
  assert.equal(closest(plot.xy,999),2);
  assert.ok(Math.abs(plot.xy[1].y-115.5)<.01);
  assert.ok(plot.xy[1].a>plot.xy[1].y&&plot.xy[1].b<plot.xy[1].y);
  assert.equal(JSON.stringify(r),prior);
});
test('display thinning retains first, last and both extremes in dense curves',()=>{
  const items=Array.from({length:50000},(_,i)=>({x:i/110,y:i===18?123:i===19?-234:21}));
  const view=envelope(items);
  for(const n of [0,18,19,49999])assert.ok(view.includes(items[n]));
  assert.ok(view.length<=2000);
});

test('association, a hypothetical cause and an asserted cause remain distinct in the reading map',()=>{
  const result=analyze('Fig. 3 shows velocity versus time. The offset depends on position. An unbalanced pump may cause the shift. The line is broadened by collisions.','plain',{profile:'figure'});
  const lookup=q=>result.checks.map[0].questions.find(r=>r.role===q);
  assert.deepEqual(lookup('Causal claim').ids,[3]);
  assert.ok(!lookup('Comparison').ids.includes(0));
  assert.ok(lookup('Interpretation').ids.includes(1));
  assert.ok(lookup('Causal claim').basis.length===1);
});
