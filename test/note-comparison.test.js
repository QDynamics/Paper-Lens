'use strict';
const {test}=require('node:test');
const assert=require('node:assert/strict');
const {readFileSync}=require('node:fs');
const {gunzipSync}=require('node:zlib');
const {createHash}=require('node:crypto');
const {analyze,compactReview,createCache}=require('../lib/manuscript');
const {structure}=require('../lib/structure');
const {windows}=require('../lib/signals');
const {noteComparison,noteInputs}=require('../lib/note-comparison');
const {similarity}=require('../lib/note-pattern');
const {weights,profiles}=require('../lib/note-reference.json');
const {parse,run}=require('../scripts/analyze.cjs');
const {createReport}=require('../lib/audit');
const {inspect}=require('../lib/abstract-scan');
const opt={domain:'physics',noteComparison:true};
const sample=readFileSync(require.resolve('../examples/note-drafts.md'),'utf8').replace(/\r\n?/g,'\n');
const phrase=n=>'We measured the local displacement with a short probe pulse in the same sample. '.repeat(30).trim().split(/\s+/).slice(0,n).join(' ');
function view(s,role){
  const d=structure(s,'auto',role);
  return noteInputs(d,windows(d));
}
function audit(source,options={},cache){
  const result=compactReview(analyze(source,'auto',options,cache));
  return createReport({source,result,blocks:inspect(result.blocks,null,options),options});
}
test('the two opt-in comparisons have no effect on the primary history, coverage or scientific checks',()=>{
  const cache=createCache();
  const a=audit(sample,{},cache);
  const b=audit(sample,opt,cache);
  assert.equal(a.research.noteComparison,null);
  assert.equal(b.research.noteComparison.items.length,2);
  assert.deepEqual(b.research.noteComparison.items.map(x=>x.role),['abstract','introduction']);
  assert.deepEqual(Object.keys(profiles).sort(),['abstract','introduction']);
  for(const options of [{...opt,rawOnly:true},{...opt,domain:'general'}])assert.equal(audit(sample,options).research.noteComparison,null);
  for(const t of [a,b]){
    delete t.settings.noteComparison;
    delete t.research.noteComparison;
  }
  assert.deepEqual(a,b);
  assert.equal(noteComparison(view(sample,'auto')),null);
});
test('scope audit keeps the wider calibration, deployed lengths and simultaneous comparisons separate',()=>{
  for(const [budget,count] of [['p05',38],['p01',10]]){
    const result=audit(sample,{...opt,budget}).research.noteComparison;
    const [a,b]=result.items;
    assert.equal(a.n,872);
    assert.equal(a.lengthMatched.early[1],727);
    assert.equal(a.lengthMatched.later[1],372);
    assert.equal(a.lengthMatched.extra[1],1039);
    assert.equal(a.historical.controls[1],1235);
    assert.equal(b.lengthMatched,undefined);
    assert.deepEqual(result.jointControls.later.either.slice(0,2),[count,338]);
    assert.equal(result.jointControls.extra.both[1],867);
    assert.equal(result.transferPaperFirst['latex/polished'].originals,4241);
    assert.ok(result.transferPaperFirst['latex/polished'].auc[0]<.52);
    assert.equal(noteComparison(view(phrase(152),'abstract'),{...opt,budget}).jointControls,undefined);
    const skipped=view('# Abstract\n'+phrase(98)+'\n\n# Introduction\n'+phrase(151),'auto');
    const panel=noteComparison(skipped,{...opt,budget});
    assert.equal(panel.items.length,2);
    assert.equal(panel.jointControls,undefined);
  }
});
test('every experimental draft has the locked hash, raw value and both decisions regardless of balanced partitions',()=>{
  const data=require('../research/v2/measurement/drafts.json');
  const z=JSON.parse(gunzipSync(readFileSync(require.resolve('../research/v2/measurement/experiment.json.gz'))));
  const records=new Map(z.records.map(r=>[r.id,r]));
  for(const role of ['abstract','introduction']){
    const ref=profiles[role];
    const totals={p05:0,p01:0};
    for(const d of data){
      const source=d[role],rows=view(source,role);
      const row=records.get(d.paper+'-'+role+'-generated-'+(role==='abstract'?'app':'equal'));
      assert.equal(rows.length,1);
      assert.equal(createHash('sha256').update(rows[0].text).digest('hex'),row.hash);
      for(const budget of Object.keys(totals)){
        const x=noteComparison(rows,{...opt,budget}).items[0];
        assert.equal(x.words,row.n);
        assert.equal(x.raw,row.values.note);
        assert.equal(x.threshold,ref[budget].cut);
        assert.equal(x.state,x.raw>x.threshold?'above':'at-or-below');
        assert.ok(x.rank>=0&&x.rank<=100);
        assert.equal(x.effects.length,6);
        assert.ok(!JSON.stringify(x).includes('undefined'));
        assert.ok(x.effects.every(e=>e.label&&!e.label.includes('undefined')&&Number.isFinite(e.contribution)));
        assert.ok(Math.abs(x.raw-x.effects.reduce((s,e)=>s+e.contribution,x.otherContribution))<1e-12);
        totals[budget]+=Number(x.state==='above');
      }
    }
    for(const budget of Object.keys(totals))assert.equal(totals[budget],ref[budget].draft[0]);
    assert.deepEqual(totals,role==='abstract'?{p05:54,p01:35}:{p05:60,p01:57});
  }
});
test('strict cutoff and limited length eligibility, no artificial probability and no figure fallback',()=>{
  for(const role of ['abstract','introduction']){
    for(const n of [70,119,120,121,149,150,163,180,181,260,261,359,380]){
      const items=view(phrase(n),role),a=noteComparison(items,opt).items[0];
      if(n<120||role==='abstract'&&n>260){assert.equal(a.state,'length');assert.equal(a.raw,undefined);continue;}
      assert.equal(a.words,role==='abstract'?n:120);
      if(n===150&&role==='introduction')assert.deepEqual(a.windows,[0,1]);
      assert.equal(a.raw,similarity(phrase(a.words),role,weights).raw);
      assert.equal(a.probability,undefined);
    }
    const p=profiles[role].p05,cut=p.cut,items=view(phrase(121),role);
    try{
      p.cut=noteComparison(items,opt).items[0].raw;
      assert.equal(noteComparison(items,opt).items[0].state,'at-or-below');
    }finally{p.cut=cut;}
  }
  for(const role of ['results','discussion','body','figure','caption','auto']){
    assert.deepEqual(view('Figure 3 shows the phase. '+phrase(155),role),[]);
  }
  const proof='\\section{Introduction}\n\\begin{proof} '+phrase(150)+' \\end{proof}';
  assert.equal(noteComparison(view(proof,'auto'),opt).items[0].state,'interrupted');
  assert.equal(noteComparison(view('ABC '.repeat(145),'abstract'),opt).items[0].state,'language');
});
test('an edited, reflowed prefix anchors the first 120 words with UTF-16 indices and leaves no source in the panel',()=>{
  const text='# Title 🪶\n\n## Introduction\n\n'+phrase(63)+'\n\n'+phrase(93);
  const cache=createCache(),old=audit(text,opt,cache);
  const a=old.research.noteComparison.items[0];
  assert.equal(a.line,5);assert.equal(a.column,1);
  assert.equal(text.slice(a.start,a.end),phrase(63)+'\n\n'+phrase(57));
  assert.equal(a.windows.length,2);
  const revised=text.replace('We measured','They measured');
  const b=audit(revised,opt,cache).research.noteComparison.items[0];
  assert.equal(b.end,a.end+2);
  assert.notEqual(a.raw,b.raw);
  assert.ok(!JSON.stringify(b).includes('measured the local displacement'));
  assert.deepEqual(b,audit(revised,opt).research.noteComparison.items[0]);
});
test('CLI refuses incompatible options and includes only the chosen reference',async()=>{
  const arg=['examples/note-drafts.md','--note-drafts','--budget','p01'];
  for(const part of [['--domain','general'],['--raw-only']])assert.throws(()=>parse([...arg,...part]),/Physics/);
  const a=await run(parse(arg));
  assert.equal(a.research.noteComparison.budget,'p01');
  assert.equal(a.research.noteComparison.items[0].threshold,profiles.abstract.p01.cut);
  assert.equal(a.research.noteComparison.items[0].historical.draft[0],35);
});
test('TeX numerical comment warnings point only at %, respect visible text and do not reintroduce hidden words',()=>{
  const secret='HiddenPhraseInComment';
  const source='\\documentclass{article}\nPreamble 32% note\n\\begin{document}\n\\section{Results}\nProbe 🪶 1.7% '+secret+'\n24\\% of events. % 77% none\n\\verb|6%| versus 99 % here\n\\end{document}\n3%';
  const result=audit(source,opt);
  assert.deepEqual(result.inputs.formatWarnings.map(w=>[w.line,source.slice(w.start,w.end)]),[[5,'%'],[7,'%']]);
  assert.equal(result.inputs.formatWarnings[0].start,source.indexOf('% '+secret));
  assert.ok(!JSON.stringify(result).includes(secret));
  assert.equal(audit('We observed 91% yield.',opt).inputs.formatWarnings.length,0);
});
