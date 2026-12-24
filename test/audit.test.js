'use strict';
const {test}=require('node:test');
const assert=require('node:assert/strict');
const {readFileSync}=require('node:fs');
const {createHash}=require('node:crypto');
const {resolve}=require('node:path');
const {analyze,compactReview}=require('../lib/manuscript');
const {inspect}=require('../lib/abstract-scan');
const {createReport,indexLines,inputDigests}=require('../lib/audit');
const {parseData}=require('../lib/datasets');
const {parse,run,main}=require('../scripts/analyze.cjs');
const data=readFileSync('examples/figure.csv','utf8').trim();
const draft=readFileSync('examples/manuscript.md','utf8').replace(/\r\n?/g,'\n');
const sha=x=>createHash('sha256').update(x).digest('hex');
const options=parse(['examples/manuscript.md','--data','examples/figure.csv','--abstract','combined','--contexts']);
test('line positions remain half-open, local and UTF-16 with CRLF and symbols',()=>{
  const text='abc\r\n🧪 X\nnext';
  const locate=indexLines(text);
  assert.deepEqual(locate({start:8,end:9}),{start:8,end:9,line:2,column:4});
  assert.equal(locate({start:10,end:11}).line,3);
  for(const r of [null,{start:9,end:8},{start:9,end:200},{start:-1,end:1}])assert.equal(locate(r),undefined);
});
test('CLI matches compact webview reports on the same normalized revision',async()=>{
  const cli=await run(options);
  const rows=parseData(data);
  const r=compactReview(analyze(draft,'auto',{data:rows}));
  const settings={abstractMetric:'combined',neighborhood:true};
  const b=inspect(r.blocks,null,settings);
  const report=createReport({source:draft,result:r,data:rows,blocks:b,options:settings,fingerprints:await inputDigests(draft,'',rows)});
  assert.deepEqual(JSON.parse(JSON.stringify(report)),JSON.parse(JSON.stringify(cli)));
  assert.equal(report.inputs.sha256.draft,sha(draft));
  assert.equal(report.inputs.sha256.evidence,sha(JSON.stringify(rows)));
  assert.equal(report.research.windows[0].engine,'combined');
  assert.ok(report.research.windows[0].contexts.rows.length);
  assert.equal(report.document.paragraphs.length,r.doc.paragraphs.length);
  assert.equal(report.research.summary.total,r.doc.words);
  for(const x of report.science.findings){
    assert.ok(x.anchor.line&&x.anchor.column&&draft.slice(x.anchor.start,x.anchor.end));
    for(const ref of x.evidence){
      if(ref.series!=null)assert.ok(report.document.series[ref.series]);
      else assert.ok(draft.slice(ref.start,ref.end));
    }
  }
  assert.equal(report.version,require('../package.json').version);
});
test('export omits raw private text, prior sentences, image paths and full tables',async()=>{
  const source=String.raw`\begin{abstract}
This is an unpublished canary phrase for the test article. We describe the loss of contrast as temperature increases.
\end{abstract}
\section{Results}
The power is 4 mW at 2 ms in Fig.~\ref{fig:sweep}.
\begin{figure}\includegraphics{C:/private/example-sensitive.png}
\caption{A power sweep.}\label{fig:sweep}\end{figure}`;
  const prior=source.replace('unpublished canary','private old text').replace('4 mW','3 mW');
  const data=parseData(JSON.stringify({figure:'fig:sweep',xUnit:'ms',yUnit:'mW',yLabel:'power',points:[[1,0.123456],[2,4]]}));
  const result=analyze(source,'auto',{prior,data});
  const blocks=inspect(result.blocks);
  const report=createReport({source,result,data,blocks,fingerprints:await inputDigests(source,prior,data)});
  const raw=JSON.stringify(report);
  assert.equal(report.inputs.sha256.previous,sha(prior));
  for(const s of ['unpublished canary','private old text','example-sensitive.png','0.123456','"view"','"masked"','"excerpt"'])assert.ok(!raw.includes(s),s);
  const evidence=report.science.findings.find(x=>x.rule==='figure-comparison')?.evidence;
  assert.ok(evidence?.some(x=>x.series===0&&x.point===1));
  assert.ok(report.revisions.events.length>0);
});
test('CLI refuses ambiguous configurations, missing paths, overwrites and invalid input files',async()=>{
  for(const args of [[],['a','b'],['a','--cpu'],['a','--output','test.tex'],['a','--domain','wrong'],['a','--engine','luca','--abstract','combined'],['a','--engine','unknown']])assert.throws(()=>parse(args));
  assert.ok(parse(['--help']).help);
  const pkg=resolve('package.json'),before=readFileSync(pkg,'utf8');
  await assert.rejects(main(['examples/manuscript.md','--output',pkg]),/unused/);
  assert.equal(readFileSync(pkg,'utf8'),before);
  await assert.rejects(run(parse(['examples'])),/file/);
  await assert.rejects(run(parse(['examples/manuscript.md','--data','examples/manuscript.md'])),/header/);
});
