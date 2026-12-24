'use strict';
const {test}=require('node:test');
const assert=require('node:assert/strict');
const {structure}=require('../lib/structure');
const {analyze,createCache,compactReview}=require('../lib/manuscript');
const {windowSizes,selected,summarize,reference}=require('../lib/signals');
const {compareDrafts}=require('../lib/revision');
const {validateReply,LocalProcess}=require('../lib/deep');
const {parseData}=require('../lib/datasets');
const {readFileSync:read}=require('node:fs');
const {join}=require('node:path');
const load=file=>read(join(__dirname,'../examples',file),'utf8');
const article=load('manuscript.md');
const fixture=load('figure.csv');

test('every window size from 1 to 5000 reconciles with the eligible prose',()=>{
  for(const kind of ['abstract','body','caption'])for(let n=1;n<=5000;n++){
    const sizes=windowSizes(n,kind);
    assert.equal(sizes.reduce((s,k)=>s+k,0),n<30?0:n);
    assert.ok(sizes.every(k=>k>=30&&k<=360));
  }
});
test('summary separates skipped prose and raw values from reference coverage',()=>{
  const src='# Introduction\n'+'signal '.repeat(120)+'\n# Results\nThe chip response is unresolved.';
  const r=analyze(src);
  assert.equal(r.summary.checked,120);assert.equal(r.summary.skipped,5);
  assert.ok(r.summary.share<100&&r.summary.share>90);
  assert.equal(r.blocks[0].ref,'body');
  const under=analyze('frequency '.repeat(25));
  assert.equal(under.summary.meanRank,null);assert.equal(under.summary.share,0);
  const arms=analyze('frequency '.repeat(61),'auto',{profile:'caption'});
  assert.equal(arms.blocks[0].check,null);
  assert.equal(arms.summary.checked,0);
  const raw=analyze('frequency '.repeat(61));
  assert.ok(raw.blocks[0].transferred);
  assert.equal(raw.summary.transferred,61);
  assert.equal(reference(100,'body','coverage').above,false);
  assert.equal(reference(0,'caption','rank'),null);
});
test('each role is isolated, all sentence offsets correct, no duplicated token padding',()=>{
  const r=analyze(article);
  const seen=new Set();
  for(const b of r.blocks){
    for(let i=b.first;i<b.first+b.n;i++){
      assert.ok(!seen.has(i));seen.add(i);
      const s=r.doc.sentences[r.doc.tokens[i].sentence];
      assert.equal(s.kind,b.kind);assert.equal(s.section,b.section);
    }
  }
  assert.equal(seen.size,r.summary.assessed);
  assert.equal(seen.size+r.summary.skipped,r.doc.tokens.length);
  assert.ok(r.checks.findings.some(x=>x.rule==='figure-comparison'&&x.status==='conflict'));
  assert.equal(compactReview(r).doc.words,r.summary.total);
});
test('cached and clean scans agree after changed claims and data only edits',()=>{
  const cache=createCache();
  const a=analyze(article,'auto',{},cache);
  const update=article.replace('visibility rises','visibility falls');
  const b=analyze(update,'auto',{},cache);
  const c=analyze(update);
  assert.deepEqual(b.blocks,c.blocks);
  assert.deepEqual(b.checks,c.checks);
  assert.ok(b.checks.findings.find(x=>x.rule==='figure-comparison').status==='supported');
  const data=parseData(fixture);
  const d=analyze(article,'auto',{data},cache);
  assert.deepEqual(a.blocks,d.blocks);
  assert.equal(d.checks.findings.find(x=>x.rule==='figure-comparison').scope,'Imported data');
  const other=analyze(article,'auto',{data:parseData(fixture.replace('0.81','0.21').replace('0.62','0.34'))},cache);
  assert.deepEqual(d.blocks,other.blocks);
  assert.equal(other.checks.findings.find(x=>x.rule==='figure-comparison').status,'supported');
  assert.ok(other.checks.findings.find(x=>x.rule==='caption-data').status==='conflict');
  assert.ok(cache.units.size<d.blocks.length*3);
});
test('non-Latin draft is outside the English research scan',()=>{
  const m=analyze('我们 比较 不同 的 传感器 实验 结果。'.repeat(12));
  assert.equal(m.summary.assessed,0);
  assert.equal(m.summary.checked,0);
});
test('ordered matched subsequences distinguish revision, insertion and moves',()=>{
  const first='We measured the phase shift for 50 ms.';
  const second='The control was kept at a fixed temperature.';
  const third='We calibrated the reference with three pulses.';
  const before=[first,second,third].join('\n\n');
  const after=[third,first.replace('50','80'),second,'A second device overheated.'].join(' ');
  const report=compareDrafts(before,after);
  assert.equal(report.counts.moved,2);
  assert.equal(report.counts.added,1);
  assert.equal(report.counts.revised,1);
  assert.ok(report.events[1].checks.includes('Quantity or unit'));
  const range=report.events[1].changes[0];
  assert.equal(after.slice(range.start,range.end),'80');
  assert.equal(compareDrafts(before,before).events.length,0);
  assert.equal(compareDrafts(before,first).counts.removed,2);
});
test('data labels, budgets, versions and evidence cannot change the underlying score',()=>{
  const a=analyze(article);
  const b=analyze(article,'auto',{data:parseData(fixture),prior:'A previous draft for comparison.',budget:'p01'});
  assert.deepEqual(a.blocks.map(x=>x.raw),b.blocks.map(x=>x.raw));
  assert.equal(a.legacy.meanRank,b.legacy.meanRank);
  assert.equal(b.blocks.find(x=>x.check).check.budget,'p01');
});
test('clipped, stale, non-finite or incomplete neural results cannot become comparable scores',async()=>{
  const src=load('abstract.txt');
  const r=analyze(src,'auto',{profile:'abstract'});
  const blocks=r.blocks;
  const row={margin:1,raw:[.1,10.25,.3],clipped:true};
  const result={schema:'paper-lens-scores/2',engine:'luca',revision:require('../lib/adapters').adapters.luca.revision,rows:[row],device:'cpu',precision:'fp32'};
  const clipped=selected(blocks,result);
  assert.equal(summarize(clipped,r.doc.tokens.length).checked,0);
  assert.throws(()=>selected(blocks,{...result,rows:[]}));
  assert.throws(()=>selected(blocks,{...result,rows:[{...row,margin:Infinity}]}));
  assert.throws(()=>selected(blocks,{...result,revision:'obsolete'}));
  assert.throws(()=>selected(blocks,{...result,rows:[{...row,margin:1.4}]}));
  assert.throws(()=>validateReply(result,[src]));
  const runner=new LocalProcess({python:'relative/python'});
  await assert.rejects(runner.score([src]),/Install/);
  await assert.rejects(runner.score([]),/eligible/);
  runner.dispose();
});

test('physics cutoffs are role-specific, monotone and leave all raw signals untouched',()=>{
  const raw='signal response '.repeat(60);
  for(const [profile,role] of [['abstract','abstract0'],['introduction','introduction120'],['results',null],['figure','figure120'],['caption',null]]){
    const a=analyze(raw,'auto',{profile}),b=analyze(raw,'auto',{profile,domain:'general'});
    assert.equal(a.blocks[0].role,role);
    assert.equal(a.blocks[0].raw,b.blocks[0].raw);
    if(profile==='caption')continue;
    assert.equal(a.blocks[0].check.role,role);
    assert.equal(b.blocks[0].check.role,null);
    assert.ok(a.blocks[0].check.threshold>=b.blocks[0].check.threshold);
    for(const budget of ['p05','p01'])for(const engine of ['luca','desklib','rank']){
      const x=reference(0,a.blocks[0].ref,engine,budget,role);
      assert.ok(x.threshold>=x.base);
      assert.equal(reference(x.threshold,x.kind,engine,budget,role).above,false);
      assert.equal(reference(x.threshold+1e-6,x.kind,engine,budget,role).above,true);
    }
  }
  const d=analyze('# Results\nFigure 4 shows a '+raw);
  assert.equal(d.blocks[0].role,'figure120');
  assert.equal(d.summary.guarded,1);
  assert.equal(d.summary.compared,1);
});
test('previously masked ordinary comparisons retain exact words when compacted',()=>{
  const sentence='The temperature is < 35 mK at the surface and '+ 'signal '.repeat(34)+'\nthrough a channel where the local temperature is > 12 mK.';
  const a=analyze(sentence);
  const b=a.blocks[0];
  assert.equal(require('../lib/detect').local(b.text,'masked').total,b.n);
  assert.equal(b.n,53);
});
test('adapter revisions are fixed by the offline data manifest',()=>{
  for(const m of require('../scripts/classifiers.json')){
    const {adapters,validScore}=require('../lib/adapters');
    assert.equal(adapters[m.name].revision,m.sha);
    assert.ok(validScore({margin:0,raw:adapters[m.name].offsets,clipped:false},m.name));
  }
});

test('word, clause and sentence sensitivity uses source offsets and never changes evidence',()=>{
  const {context,without}=require('../lib/context');
  const src='# Introduction\n🧪 Although the value is $a_i$ in one basis, we measured the phase, while the control was off.\n'+
    'The spectrometer remained stable throughout the measurement. '.repeat(10);
  const r=analyze(src);
  const b=r.blocks[0];
  const lines=context(b,compactReview(r).doc);
  assert.equal(lines.flatMap(x=>x.words).length,b.n);
  const w=lines[0].words.find(x=>src.slice(x.start,x.end)==='basis');
  const v=without(b,w);
  assert.equal(v.words,b.n-1);
  assert.ok(Number.isFinite(v.delta));
  assert.ok(lines[0].clauses.length>1);
  assert.ok(without(b,lines[0]).words<v.words);
  assert.equal(without(b,{start:0,end:b.end}),null);
  assert.equal(without({...b,engine:'luca'},w),null);
  assert.deepEqual(r.blocks,analyze(src).blocks);
});

test('the dense and coarse contexts use overlap as context only and count all targets once',()=>{
  const {centers,contextSlices}=require('../lib/neighborhood');
  for(let n=80;n<=360;n++){
    const text='sensor '.repeat(n);
    const fine=contextSlices(text,11);
    assert.ok(fine.every(r=>r.text.split(' ').length===60));
    for(const step of [20,60]){
      const work=centers(n,step);
      assert.equal(work[0].lo,0);
      let end=0;
      for(const row of work){
        assert.equal(row.lo,end);
        assert.ok(row.lo>=row.i&&row.hi<=row.i+60&&row.hi>row.lo);
        end=row.hi;
      }
      assert.equal(end,n);
    }
    assert.deepEqual(fine.filter(x=>x.coarse).map(x=>x.coarse),centers(n,60).map(x=>[x.lo,x.hi]));
    assert.equal(fine[0].start,11);
    assert.equal(fine.at(-1).end,10+text.length);
  }
  assert.equal(contextSlices('value '.repeat(79)).length,0);
  assert.equal(contextSlices('value '.repeat(361)).length,0);
});
