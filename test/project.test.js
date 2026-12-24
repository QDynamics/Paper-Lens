'use strict';
const test=require('node:test');
const assert=require('node:assert/strict');
const {readFileSync}=require('node:fs');
const {join}=require('node:path');
const {createHash}=require('node:crypto');
const {assemble,sources,stamp,describe,projectName}=require('../lib/project');
const {fingerprint}=require('../lib/audit');
const {parse,run}=require('../scripts/analyze.cjs');
const input=(name,text)=>({name,text});
const root=text=>input('main.tex','\\begin{document}\n'+text+'\n\\end{document}');
const sample=['main.tex','summary.tex','results.tex','plots.tex'].map(x=>join(__dirname,'..','examples','project',x));

test('combined review maps each evidence span back to its own LaTeX file',async()=>{
  const report=await run(parse(sample.flatMap((s,i)=>i?['--include',s]:[s])));
  const {files,segments}=report.inputs.project;
  assert.equal(files.length,4);
  assert.ok(segments.length>=7);
  const local=p=>{
    assert.equal(p.sources.length,1);
    const {file,start,end}=p.sources[0];
    const t=readFileSync(sample[file],'utf8').replace(/\r\n/g,'\n');
    assert.equal(files[file].sha256,createHash('sha256').update(t).digest('hex'));
    assert.equal(t.length,files[file].characters);
    return [files[file].name,t.slice(start,end)];
  };
  const trend=report.science.findings.find(f=>f.rule==='figure-comparison');
  assert.deepEqual(local(trend.anchor),['results.tex','rises']);
  assert.equal(trend.panel,'a');
  assert.equal(trend.status,'conflict');
  assert.equal(local(trend.evidence[0])[0],'plots.tex');
  assert.ok(local(trend.evidence[0])[1].includes('0.81, 0.62'));
  const limit=report.science.findings.find(f=>f.rule==='scope-count');
  assert.equal(local(limit.anchor)[0],'summary.tex');
  assert.equal(local(limit.evidence.at(-1))[0],'results.tex');
  assert.equal(report.document.figures[0].sources[0].file,3);
  assert.ok(!JSON.stringify(report.inputs.project).includes('spin'));
  assert.ok(!JSON.stringify(report.inputs.project).includes(__dirname));
});

test('nested inputs preserve non-BMP characters, mixed line endings and gaps',async()=>{
  const joined=assemble([input('outer/a.tex','More\r\n  🧬 evidence \\input{b.ltx} at dusk'),root('First \\input{outer/a} ends'),input('outer/b.ltx','🕖\r\nvalid')]);
  const map=await stamp(joined,fingerprint);
  const from=joined.text.indexOf('evidence'),to=joined.text.indexOf(' ends');
  const hits=sources(map,from,to);
  assert.equal(hits.length,3);
  assert.equal(hits[0].line,2);assert.equal(hits[0].column,6);
  assert.deepEqual(hits.map(r=>joined.originals[r.file].slice(r.start,r.end)),['evidence ','🕖\nvalid',' at dusk']);
  assert.equal(sources(map,from,from).length,0);
  for(const [i,c] of joined.text.split('').entries()){
    const part=sources(map,i,i+1);
    if(!part.length){assert.equal(c,' ');continue;}
    assert.equal(part.length,1);
    const r=part[0];
    assert.equal(joined.originals[r.file][r.start],c);
    assert.equal(r.end-r.start,1);
  }
  assert.ok(!describe(map).files[0].lines);
  assert.equal(describe(null),undefined);
});

test('unreferenced files stay unread in the editor and textual examples are inert',()=>{
  const main='\\input{preamble}\n\\begin{document}\n% \\input{hidden}\n\\verb|\\input{inline}|\n\\begin{verbatim}\n\\input{copy}\n\\end{verbatim}\n\\input one\n\\end{document}\n\\include{late}';
  const joined=assemble([input('main.tex',main),input('one.tex','Only the chosen text.'),{name:'three.tex',read(){throw Error('read extra');}}],'main.tex');
  assert.equal(joined.map.ignored,1);
  assert.equal(joined.map.files.length,2);
  assert.ok(joined.text.includes('Only the chosen text.'));
});
test('flat browser upload resolves unique basenames but rejects cycles, missing files and ambiguous projects',()=>{
  const pair=[root('\\input{chapter/data}'),input('data.tex','Available')];
  assert.throws(()=>assemble(pair),/missing/);
  assert.match(assemble(pair,null,{flat:true}).text,/Available/);
  assert.throws(()=>assemble([...pair,pair[1]],null,{flat:true}),/Repeated/);
  assert.throws(()=>assemble([...pair,input('alternate.tex','\\begin{document}')]),/one main/);
  assert.throws(()=>assemble([root('\\input{main.tex}')]),/Circular/);
  assert.throws(()=>assemble([root('\\input{data}\\input{data}'),pair[1]]),/more than once/);
  assert.throws(()=>assemble([root('\\input{\\jobname}')]),/literal/);
  assert.throws(()=>assemble([input('n.tex','\0')]),/UTF-8/);
});
test('only literal relative sources are accepted, including CLI inputs',async()=>{
  for(const name of ['../a.tex','a/../b.tex','D:/b.tex','/a.tex','\\\\host\\a.tex','file:///secret.tex','a.js','~/a.tex','local\\a.tex','a\0.tex'])
    assert.throws(()=>projectName(name));
  assert.throws(()=>parse([sample[0],'--format','plain','--include',sample[1]]),/LaTeX/);
  await assert.rejects(run(parse([sample[0],'--include',join(__dirname,'not-source.tex')])),/inside/);
  assert.throws(()=>assemble(Array.from({length:121},(_,i)=>input(i+'.tex','test'))),/120/);
});
