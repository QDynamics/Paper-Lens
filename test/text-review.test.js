'use strict';
const {test}=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs/promises');
const path=require('node:path');
const {tmpdir}=require('node:os');
const {parse,run,main}=require('../scripts/analyze.cjs');
const {parseReview,saveReview}=require('../lib/editor');
const {textReview}=require('../lib/text-review');
const {coverageNote}=require('../lib/coverage-note');
const {analyze}=require('../lib/manuscript');
const {createReport,inputDigests}=require('../lib/audit');
const pair=['examples/manuscript.md','--data','examples/figure.csv'];
async function checklist(...args){return textReview(await run(parse(args)));}
test('reading checklist separates evidence from alerts and names the measured series',async()=>{
  const r=await run(parse(pair));
  const x=textReview(r);
  assert.equal(x,textReview(parseReview(JSON.stringify(r))));
  assert.equal(x,(await fs.readFile('examples/review-checklist.txt','utf8')).replace(/\r\n/g,'\n'));
  assert.match(x,/0 of 3 windows above cutoff · 0 of 211 compared words/);
  assert.match(x,/Claims and evidence[\s\S]*L3 C328[^\n]*different number[\s\S]*3 of 4 reported/);
  assert.match(x,/L15 C35[^\n]*Trend and evidence disagree[\s\S]*Series 1 · echo · 3 points · 0\.81 → 0\.43/);
  assert.match(x,/Argument and clarity[\s\S]*Reading map[\s\S]*Question · S1 · L3 C1/);
  assert.ok(x.includes(r.inputs.sha256.draft)&&x.includes(r.inputs.sha256.evidence));
  assert.doesNotMatch(x,/Can alternating/);
});
test('the paired manuscript fixes the count and direction and leaves panel b unverified',async()=>{
  const file='examples/manuscript-revised.md';
  const draft=(await fs.readFile(file,'utf8')).replace(/\r\n?/g,'\n');
  const before=await run(parse(pair));
  const after=await run(parse([file,'--prior',...pair]));
  const plain=textReview(after);
  assert.equal(plain,(await fs.readFile('examples/revised-checklist.txt','utf8')).replace(/\r\n/g,'\n'));
  assert.equal(before.inputs.sha256.evidence,after.inputs.sha256.evidence);
  assert.equal(before.inputs.sha256.draft,after.inputs.sha256.previous);
  assert.equal(before.research.summary.above,0);
  assert.equal(after.research.summary.above,0);
  assert.equal(after.research.summary.checked,315);
  assert.ok(before.research.windows[0].raw < after.research.windows[0].raw);
  assert.deepEqual(after.science.findings.map(({rule,status,anchor})=>
    [rule,status,draft.slice(anchor.start,anchor.end)]).sort(),[
    ['figure-comparison','supported','falls'],
    ['figure-link','insufficient','Fig. 2(b)'],
    ['scope-count','supported','three of the four devices']
  ]);
  assert.match(plain,/1 scientific item to review · 2 local evidence matches/);
  assert.match(plain,/L15 C204 · Evidence incomplete/);
  assert.match(plain,/Contribution · check manually/);
  assert.equal(plain,textReview(parseReview(JSON.stringify(after))));
});
test('coverage has a denominator, historical error and an explicit interpretation',async()=>{
  const r=await run(parse(['examples/coincidence.md','--domain','general']));
  const x=textReview(r);
  assert.match(x,/1 of 4 windows above cutoff · 69 of 256 compared words \(27%\)/);
  assert.match(x,/5% reference target per window/);
  assert.match(x,/Historical originals flagged in this group · 149\/668 \(22\.3%\)/);
  assert.match(x,/cannot identify who wrote/);
  assert.match(x,/Separate archive rank · 67\.4/);
  assert.doesNotMatch(x,/Coverage across windows/);
  assert.match(x,/Raw 0\.112 \/ cutoff 0\.071 · above/);
  const w=r.research.windows.find(b=>b.state==='above');
  w.raw=.0711422;w.reference.threshold=.0711421;
  assert.match(textReview(r),/0\.0711422 \/ cutoff 0\.0711421 · above/);
});
test('one alert anywhere and a group coverage alert have distinct counts and shared report wording',async()=>{
  const r=await run(parse(['examples/long-form.md']));
  const x=textReview(r);
  const g=r.research.groups[0];
  const note=coverageNote(g);
  assert.ok(x.includes(note.title)&&x.includes(note.line)&&x.includes(note.history));
  assert.match(x,/273\/905 \(30\.2%\) with at least one alert in this group\. 25\/905 above the coverage cutoff/);
  assert.match(x,/95% interval 1\.9%–4\.0%/);
  assert.equal(note.caution,null);
  assert.match(coverageNote(g,'p01').caution,/exceeded/);
  assert.equal(coverageNote({state:'no-windows'}),null);
  for(const state of ['limited-reference','different-method','too-short']){
    const {line,history}=coverageNote({...g,state});
    assert.doesNotMatch(line,/At or below|Above/);
    assert.equal(history,undefined);
  }
  const tie=coverageNote({...g,fraction:.08014,threshold:.08013,above:true});
  assert.equal(tie.fraction,'8.014%');
  assert.match(tie.line,/Above the 8\.013%/);
});
test('unscored and raw results stay separate from a measured zero',async()=>{
  const x=await checklist(...pair,'--raw-only','--sentence-effects');
  assert.match(x,/No windows with an applicable cutoff/);
  assert.match(x,/211 without a cutoff · 52 unassessed/);
  assert.match(x,/Omission check · 7 of 7/);
  assert.doesNotMatch(x,/0%|above cutoff ·|target per window/);
  for(const source of ['','These data remain unresolved.','这是一段不在英文评估范围内的示例。']){
    const result=analyze(source);
    const text=textReview(createReport({source,result,blocks:result.blocks,fingerprints:await inputDigests(source)}));
    assert.match(text,/No windows with an applicable cutoff/);
    assert.doesNotMatch(text,/No window exceeded/);
  }
});
test('source parts and revisions keep their own relative positions and fingerprints',async()=>{
  const x=await checklist('examples/project/main.tex',...['summary','plots','results'].flatMap(name=>['--include','examples/project/'+name+'.tex']));
  assert.match(x,/summary\.tex · L1 C1/);
  assert.match(x,/results\.tex · L1 C1/);
  assert.doesNotMatch(x,/examples\/project\//);
  const changed=await checklist('examples/strength-after.md','--prior','examples/strength-before.md');
  assert.match(changed,/2 revised · 0 added · 0 removed · 0 moved/);
  assert.match(changed,/L3 C19 · Stronger causal wording · earlier L3 C22/);
  assert.match(changed,/Earlier draft SHA-256 · [0-9a-f]{64}/);
  assert.doesNotMatch(changed,/1 sections/);
});
test('single-line labels, explicit external origin, limited lists and no implicit input',async()=>{
  const r=await run(parse(pair));
  r.document.sections[0].title='A\u202e\r\n[ ] Not a real finding\u2029Raw\tB\0';
  r.settings.detector={engine:'desklib',source:'imported-unverified'};
  const first=r.science.findings.find(f=>f.channel==='evidence');
  r.science.findings=Array.from({length:14},()=>first);
  const x=textReview(r);
  assert.match(x,/Imported file · origin unverified/);
  assert.match(x,/A \[ \] Not a real finding Raw B/);
  assert.doesNotMatch(x,/\r|\0|\u202e|\u2029|^\[ \] Not a real finding/m);
  assert.match(x,/2 more in the JSON report/);
  assert.throws(()=>textReview({}),/valid draft/);
});
test('command and editor save identical UTF-8 bytes only to a new local text file',async t=>{
  const folder=await fs.mkdtemp(path.join(tmpdir(),'paper-lens-check-'));
  const cli=path.join(folder,'cli.txt');
  const target={scheme:'file',fsPath:path.join(folder,'saved.TXT')};
  t.after(async()=>{
    for(const filename of [cli,target.fsPath])await fs.rm(filename,{force:true});
    await fs.rmdir(folder);
  });
  const r=await run(parse(pair));
  assert.throws(()=>parse([...pair,'--output',cli]),/new .json/);
  assert.throws(()=>parse([...pair,'--text-report','--output','file.json']),/new .txt/);
  await assert.rejects(saveReview(target,r),/new JSON/);
  await assert.rejects(saveReview({...target,scheme:'other'},r,'text'),/new text/);
  await assert.rejects(saveReview(target,r,'html'),/Unknown review/);
  const opts=[...pair,'--text-report','--output',cli];
  await main(opts);
  await saveReview(target,r,'text');
  await assert.rejects(main(opts),/unused output/);
  await assert.rejects(saveReview(target,r,'text'),{code:'EEXIST'});
  for(const f of [target.fsPath,cli])assert.equal(await fs.readFile(f,'utf8'),textReview(r));
});
