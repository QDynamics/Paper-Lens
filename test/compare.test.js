'use strict';
const test=require('node:test');
const assert=require('node:assert/strict');
const {readdirSync}=require('node:fs');
const path=require('node:path');
const {read,combine,matchSource,csv,InputError}=require('../ui/pair-core');
const {parse,run,readText}=require('../scripts/analyze.cjs');
const sample=require('../examples/compare-demo.json');
const examples=path.join(__dirname,'..','examples');
const analyze=(file,...args)=>run(parse([path.join(examples,file),...args]));

test('reference change can alter alerts with fixed source and identical raw scores',async()=>{
  const a=read(sample.a),b=read(sample.b);
  const x=combine(a,b);
  assert.equal(x.shared,256);
  assert.equal(x.windows,4);
  assert.deepEqual(x.counts.a,{windows:1,words:69});
  assert.deepEqual(x.counts.both,{windows:0,words:0});
  assert.deepEqual(combine(b,a).counts.b,x.counts.a);
  assert.deepEqual(combine(a,a).counts.both,x.counts.a);
  assert.ok(x.rows.every(r=>r.left.raw===r.right.raw));
  assert.ok(await matchSource(a,sample.source));
  await assert.rejects(matchSource(a,sample.source.replace('Photon','Proton')),InputError);
  await assert.rejects(matchSource(a,sample.source+' '),InputError);
});
test('only matching review scopes can be compared, including a file with no score',async()=>{
  const files=readdirSync(examples).filter(f=>/\.(md|tex|txt)$/.test(f));
  assert.ok(files.length>=20);
  for(const file of files){
    const text=await readText(path.join(examples,file));
    const a=read(await analyze(file));
    assert.ok(await matchSource(a,text));
    for(const args of [['--domain','general'],['--profile','figure-summary'],['--abstract','combined','--body','edits'],
                       ['--domain','general','--body','cross'],['--raw-only']]){
      const b=read(await analyze(file,...args));
      assert.ok(await matchSource(b,text));
      if(args.includes('--profile')){
        assert.throws(()=>combine(a,b),InputError);continue;
      }
      const paired=combine(a,b);
      assert.equal(paired.rows.length,a.rows.length);
      const common=paired.rows.filter(r=>r.left.ref&&r.right.ref).reduce((n,r)=>n+r.left.words,0);
      assert.equal(paired.shared,common);
      assert.ok(paired.shared<=a.checked&&paired.shared<=b.checked);
      assert.equal(Object.values(paired.counts).reduce((n,g)=>n+g.windows,0),a.rows.length);
      if(args.includes('--raw-only')){
        assert.equal(paired.shared,0);
        assert.equal(paired.counts.missing.windows,a.rows.length);
      }
    }
  }
  const x=read(await analyze('coincidence-before.md'));
  assert.throws(()=>combine(read(sample.a),x),/指纹/);
});
test('reject misplaced windows, false ranks, false counts and incorrect comparisons',async()=>{
  const bad=[d=>d.research.windows[1].start=0,d=>d.research.windows[0].words++,
    d=>d.research.windows[0].reference.above=false,d=>d.research.windows[0].reference.centile++,
    d=>d.research.windows[0].reference.threshold+=.1,d=>d.research.summary.checked++,
    d=>d.research.windows[0].role='__proto__',d=>d.research.windows[0].kind='=2+2',
    d=>d.settings.detector.engine='arbitrary',d=>d.settings.bodyMetric='constructor',
    d=>d.research.windows[0].raw=Infinity,d=>d.research.summary.coverage=0,
    d=>d.research.windows[0].section=-1,d=>d.inputs.sha256.draft='unknown',
    d=>d.settings.budget='custom',d=>d.settings.profile=null,d=>d.version='1.1.0'];
  for(const change of bad){
    const obj=structuredClone(sample.a);
    change(obj);assert.throws(()=>read(obj),InputError);
  }
  const changed=structuredClone(sample.a);
  changed.research.windows[0].line++;
  const d=read(changed);
  assert.throws(()=>combine(d,read(sample.a)),InputError);
  await assert.rejects(matchSource(d,sample.source),InputError);
});
test('discard notes and filenames, keep approved numeric and categorical CSV fields only',()=>{
  const t=structuredClone(sample.a);
  const marker='=DANGEROUS()';
  t.research.windows[0].sources=[{name:marker}];
  t.research.windows[0].phrase=marker;
  t.inputs.project={root:marker};
  t.science={claim:marker};
  const p=combine(read(t),read(sample.b));
  assert.ok(!JSON.stringify(p).includes(marker));
  const result=csv(p.rows).trimEnd();
  assert.equal(result.split('\r\n').length,5);
  assert.ok(result.split('\r\n').every(s=>s.split(',').length===23));
  assert.doesNotMatch(result,/Photon|coincidence|DANGEROUS|\.md|sha256|draft/);
  assert.match(result,/^0,5,1,53,574,0,introduction,69,a,contrast,above,/m);
});
