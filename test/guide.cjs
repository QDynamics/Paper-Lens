'use strict';
// Exercise the same parser and review export as the documented console commands.
// The optional flag requires the two pinned local components already installed.
const assert=require('node:assert/strict');
const {createHash}=require('node:crypto');
const fs=require('node:fs');
const path=require('node:path');
const {parse,run}=require('../scripts/analyze.cjs');
const {version}=require('../package.json');
const local=process.argv.includes('--local');
const summaries=[];
async function example(name,...args){
  const file=path.resolve(__dirname,'..','examples',name);
  const source=fs.readFileSync(file,'utf8').replace(/\r\n?/g,'\n');
  const r=JSON.parse(JSON.stringify(await run(parse([file,...args]))));
  assert.equal(r.schema,'paper-lens-review/2');
  assert.equal(r.version,version);
  assert.equal(r.inputs.characters,source.length);
  assert.equal(r.inputs.sha256.draft,createHash('sha256').update(source).digest('hex'));
  const slice=({start,end,line,column})=>{
    assert.ok(start>=0&&end<=source.length&&start<end);
    const rows=source.slice(0,start).split('\n');
    assert.equal(rows.length,line);
    assert.equal(rows.at(-1).length+1,column);
    return source.slice(start,end);
  };
  const {engine,revision,device}=r.settings.detector;
  if(engine!=='quick'){
    assert.equal(r.settings.detector.source,'local');
    assert.match(revision,/^[0-9a-f]{40}$/);
    assert.match(r.settings.detector.fingerprint,/^[0-9a-f]{64}$/);
    assert.ok(r.research.windows.length>0);
  }
  summaries.push({name,engine,device,windows:r.research.windows.length,findings:r.science.findings.length});
  return {r,slice};
}
async function check(){
  {
    const {r,slice}=await example('long-form.md','--three','2');
    assert.equal(r.research.three.available,true);
    assert.deepEqual(r.research.three.rows.map(x=>x.number),[2,3,4]);
    for(const row of r.research.three.rows){
      const passage=slice(row.location);
      assert.ok(row.terms.length>0&&Number.isFinite(row.score));
      for(const term of row.terms){
        assert.equal(term.pieces.map(slice).join(' ').toLowerCase(),term.key);
        assert.ok(term.pieces.every(p=>p.start>=row.location.start&&p.end<=row.location.end));
        assert.ok(passage.length>0);
      }
    }
  }
  {
    const {r,slice}=await example('note-drafts.md','--note-drafts');
    assert.deepEqual(r.research.noteComparison.items.map(i=>i.role),['abstract','introduction']);
    for(const item of r.research.noteComparison.items)assert.ok(slice(item)&&Number.isFinite(item.raw));
  }
  {
    const {r,slice}=await example('observation.md','--raw-only');
    assert.ok(r.settings.rawOnly);
    const item=r.science.findings.find(f=>f.rule==='abstract-value');
    assert.equal(item.status,'insufficient');
    assert.equal(slice(item.anchor),'14 percent');
    const links=new Map(item.evidence.map(e=>[e.label,slice(e)]));
    assert.equal(links.get('Body quantity'),'23 percent');
    assert.equal(links.get('Compare context · variant'),'modified');
  }
  {
    const csv=path.resolve(__dirname,'..','examples','figure.csv');
    const {r,slice}=await example('manuscript.md','--subject','quantum','--data',csv);
    assert.ok(r.inputs.sha256.evidence);
    assert.equal(r.research.subjectComparison.subject,'quantum');
    assert.ok(slice(r.research.subjectComparison.anchor));
    assert.ok(r.science.findings.some(f=>f.rule==='figure-comparison'&&f.status==='conflict'));
  }
  {
    const earlier=path.resolve(__dirname,'..','examples','physics-initial.md');
    const {r,slice}=await example('physics-revised.md','--prior',earlier,'--version-check');
    const pair=r.research.versions;
    assert.equal(pair.available,true);
    assert.equal(pair.current.words,98);
    assert.equal(pair.prior.words,97);
    assert.equal(pair.terms[0].term,slice(pair.terms[0].current[0]).toLowerCase());
    assert.ok(Math.abs(pair.paired.raw-pair.terms.reduce((n,x)=>n+x.effect,0))<1e-10);
  }
  {
    const {r,slice}=await example('panels.md');
    const hits=r.science.panelMentions.entries;
    assert.equal(hits.length,7);
    const linked=hits.find(v=>v.origin==='named');
    assert.equal(slice(linked.reference),'Panel B');
    assert.equal(slice(linked.numberSource),'Fig. 2(a)');
    assert.match(slice(linked.after),/^With no drive/);
    assert.equal(slice(hits.find(v=>v.origin==='range').reference),'Fig. 3(a–c)');
    assert.match(slice(hits.find(v=>v.panel==='b'&&v.origin==='listed').caption),/^Background counts/);
    assert.ok(r.science.findings.every(f=>f.status==='insufficient'));
  }
  {
    const file=path.resolve(__dirname,'..','examples','coincidence-before.md');
    const {r,slice}=await example('coincidence.md','--prior',file,'--domain','general');
    const v=r.revisions.sameText;
    assert.deepEqual([v.compared,v.entered,v.left],[243,56,0]);
    const earlier=fs.readFileSync(file,'utf8').replace(/\r\n?/g,'\n');
    for(const x of v.items){
      assert.equal(slice(x.current),earlier.slice(x.earlier.start,x.earlier.end));
      assert.ok(slice(x.current).startsWith(slice(x.changes[0].at)));
    }
  }
  {
    const {r,slice}=await example('spacing.tex');
    assert.equal(r.inputs.typesetting.decorations,3);
    assert.equal(r.research.windows.length,1);
    assert.equal(r.research.windows[0].typesetting.punctuation,3);
    assert.match(slice(r.research.windows[0]),/\\textcolor\{blue\}/);
  }
  if(local){
    const {r}=await example('paragraphs.md','--engine','desklib','--paragraphs','--sentence-effects');
    assert.equal(r.settings.detector.engine,'desklib');
    const p=r.research.paragraphs;
    assert.ok(p.evaluated>0&&p.rows.some(row=>Number.isFinite(row.full?.raw)&&Number.isFinite(row.peak?.raw)));
    const {r:other}=await example('manuscript.md','--engine','luca','--sentence-effects');
    assert.equal(other.settings.detector.engine,'luca');
    for(const [doc,expected,width] of [[r,32,1],[other,17,3]]){
      const effects=doc.research.windows.map(w=>w.sentenceEffects);
      assert.equal(effects.reduce((n,e)=>n+e.evaluated,0),expected);
      assert.equal(doc.settings.detector.comparedInputs.additional,expected);
      for(const w of doc.research.windows)for(const e of w.sentenceEffects.rows){
        if(e.reason)continue;
        assert.equal(e.rawChannels.length,width);
        assert.equal(e.change,e.after-w.raw);
        assert.equal(e.words+e.remaining,w.words);
        assert.ok(e.line>=1&&e.column>=1);
      }
    }
  }
  console.log(JSON.stringify(summaries));
}
check().catch(e=>{console.error(e);process.exitCode=1;});
