'use strict';
const {test}=require('node:test');
const assert=require('node:assert/strict');
const {readFileSync}=require('node:fs');
const {parse}=require('../scripts/analyze.cjs');
const {analyze,compactReview}=require('../lib/manuscript');
const {layout,inspect}=require('../lib/abstract-scan');
const {paragraphView}=require('../lib/paragraph-scan');
const {createReport}=require('../lib/audit');
const ref=require('../lib/references/paragraphs.json');
const {adapters}=require('../lib/adapters');
const data=readFileSync('examples/paragraphs.md','utf8').replace(/\r\n/g,'\n');
const envelope=(plan,fn=()=>4.5)=>({engine:'desklib',schema:'paper-lens-scores/2',device:'cpu',precision:'fp32',
  revision:adapters.desklib.revision,rows:plan.texts.map((t,i)=>({raw:[fn(i)],margin:fn(i),clipped:false}))});
function fixture(source=data,result=analyze(source)){
  const opts={paragraphs:true,paragraphSources:result.paragraphSources,neighborhood:true};
  const plan=layout(result.blocks,true,opts.paragraphSources);
  return {opts,plan,result,extra:envelope(plan)};
}
test('shipped reference has the full ordered calibration and exactly the expected upper tails',()=>{
  assert.equal(ref.enabled,true);
  for(const {cuts,ordered} of Object.values(ref.readings)){
    assert.equal(ordered.length,345);
    assert.deepEqual(ordered,[...ordered].sort((a,b)=>a-b));
    for(const [key,rate] of [['p05',.05],['p01',.01]])assert.equal(cuts[key],ordered.at(-Math.floor(rate*(ordered.length+1))));
  }
  assert.deepEqual(ref.tests.p05.source.full,[3511,8875]);
  assert.deepEqual(ref.tests.p05.bothSplit.peak[0]-ref.tests.p05.bothSplit.full[0],31);
});
test('isolated boundaries deduplicate identical inputs and do not alter main scan windows or abstract contexts',()=>{
  const source='Abstract\n'+readFileSync('examples/abstract.txt','utf8').trim()+'\n\n'+data;
  const {opts,plan,result,extra}=fixture(source);
  const base=layout(result.blocks,true);
  assert.equal(base.groups.length,1);
  assert.deepEqual(plan.texts.slice(0,base.texts.length),base.texts);
  assert.deepEqual(plan.groups,base.groups);
  assert.equal(new Set(plan.texts).size,plan.texts.length);
  assert.equal(plan.paragraphs[0].whole,plan.paragraphs[0].parts[0]);
  assert.deepEqual(inspect(result.blocks,extra,opts),inspect(result.blocks,envelope(base),{neighborhood:true}));
  const x=paragraphView(plan,extra,opts);
  assert.deepEqual(x.rows.map(r=>r.words),[90,176,96,157,15]);
  assert.equal(x.evaluated,4);assert.equal(x.alerts,4);assert.equal(x.peakAlerts,0);
  assert.equal(x.skipped.length,1);assert.equal(x.rows[0].sameInput,true);
  assert.equal(x.words,519);assert.equal(x.marked,519);
  assert.equal(x.rows[1].pieces.length,2);
  assert.equal(paragraphView(plan,extra,{...opts,budget:'p01'}).alerts,0);
});
test('ties use strict exceedance, rank ignores ties and coordinates reach the strongest subwindow',()=>{
  const {opts,plan}=fixture(),a=plan.paragraphs[1];
  const extra=envelope(plan,i=>i===a.whole?ref.readings.full.cuts.p05:i===a.parts[1]?7:-1);
  const y=paragraphView(plan,extra,opts).rows[1];
  assert.equal(y.strongest,1);
  assert.equal(y.full.above,false);assert.equal(y.peak.above,true);
  assert.equal(y.full.below,ref.readings.full.ordered.filter(x=>x<y.full.raw).length);
  assert.ok(data.slice(y.pieces[1].start,y.pieces[1].end).includes('beam splitter'));
});
test('a shortened input withholds both readings while retaining the raw scores',()=>{
  const {opts,plan,extra}=fixture();
  extra.rows[plan.paragraphs[1].parts[1]].clipped=true;
  extra.rows[plan.paragraphs[3].whole].clipped=true;
  const x=paragraphView(plan,extra,opts);
  assert.equal(x.evaluated,2);assert.equal(x.skipped.clipped,2);
  for(const i of [1,3]){
    const r=x.rows[i];assert.equal(r.full.above,null);assert.equal(r.peak.percentile,null);
    assert.equal(r.peak.raw,4.5);assert.equal(r.skip,'clipped');
  }
});
test('proof protection survives an empty parent heading. Raw scores, captions and abstracts never enter',()=>{
  const s=data.split('\n\n')[1];
  assert.deepEqual(analyze(s,'plain',{profile:'abstract'}).paragraphSources,[]);
  assert.deepEqual(analyze(s,'plain',{profile:'caption'}).paragraphSources,[]);
  assert.deepEqual(analyze(s,'plain',{rawOnly:true}).paragraphSources,[]);
  const doc=analyze('\\section{Proofs}\n\\subsection{Derivative}\n'+s+'\n\n\\section{Methods}\n'+s,'latex');
  assert.equal(doc.paragraphSources[0].skip,'proof');
  assert.ok(doc.paragraphSources[1].parts);
  assert.equal(doc.blocks[0].check,null);
  assert.equal(doc.blocks[0].unmatched,'proof');
  assert.equal(doc.blocks[1].unmatched,undefined);
  assert.ok(doc.blocks[1].check);assert.equal(doc.legacy.withheld,'proof');
  const md=analyze('# Proofs\n## Details\n'+s+'\n\n# Proof-of-concept measurement\n'+s);
  assert.deepEqual(md.blocks.map(b=>b.unmatched),['proof',undefined]);
  const tex=analyze('\\begin{proof}\n'+s+'\n\\end{proof}','latex');
  assert.equal(tex.paragraphSources[0].skip,'proof');
});
test('empty Introduction heading transfers scope to the subsection without introducing duplicate words',()=>{
  const s=data.split('\n\n')[1];
  const doc=analyze('\\section{Introduction}\n\\subsection{Prior studies}\n'+s,'latex');
  assert.equal(doc.doc.sections[0].kind,'introduction');
  assert.equal(doc.doc.sections[0].parentHeading.start,0);
  assert.equal(doc.doc.tokens.length,90);
  assert.equal(doc.paragraphSources[0].kind,'introduction');
  assert.equal(doc.blocks[0].role,'introduction120');
});
test('compact reports carry section and source positions without placing the paragraph text in the extra channel',()=>{
  const r=compactReview(analyze(data)),{opts,extra}=fixture(data,r);
  const report=createReport({source:data,result:r,blocks:inspect(r.blocks,extra,opts),options:opts,extra});
  const review=report.research.paragraphs;
  assert.ok(report.settings.paragraphs);
  assert.equal(review.rows[0].line,3);
  assert.equal(review.rows[0].pieces[0].line,3);
  assert.ok(!JSON.stringify(review).includes('A dark count'));
  assert.equal(createReport({source:data,result:r,blocks:r.blocks}).research.paragraphs,null);
});
test('unmatched settings fail before scoring and imported classifiers cannot request the feature',()=>{
  assert.throws(()=>parse(['a','--paragraphs']),/desklib/);
  assert.throws(()=>parse(['a','--engine','desklib','--paragraphs','--raw-only']),/desklib/);
  assert.equal(parse(['a','--engine','desklib','--paragraphs']).paragraphs,true);
  const {opts,result,extra}=fixture();
  assert.throws(()=>inspect(result.blocks,extra,{paragraphs:true}),/Missing/);
  assert.throws(()=>inspect(result.blocks,extra,{...opts,rawOnly:true}),/Desklib/);
  assert.throws(()=>inspect(result.blocks,{...extra,engine:'luca'},opts),/Desklib/);
  assert.throws(()=>inspect(result.blocks,extra),/match/);
});
