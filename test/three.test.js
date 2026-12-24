'use strict';
const {test}=require('node:test');
const assert=require('node:assert/strict');
const {readFileSync}=require('node:fs');
const {resolve}=require('node:path');
const {inspectThree,measure}=require('../lib/triple');
const {analyze,compactReview}=require('../lib/manuscript');
const {indexLines}=require('../lib/audit');
const {parse,run}=require('../scripts/analyze.cjs');

const path=resolve(__dirname,'../examples/long-form.md');
const source=readFileSync(path,'utf8').replace(/\r\n?/g,'\n');
const full=analyze(source);
const body=full.doc.paragraphs.slice(1,4).map(x=>source.slice(x.start,x.end));
const asText=ps=>ps.join('\n\n');
function compare(text,opts={three:1},format='auto'){
  return inspectThree(text,compactReview(analyze(text,format,opts)),opts,indexLines(text));
}
test('three is off by default and leaves main results intact',async()=>{
  const a=await run(parse([path])),b=await run(parse([path,'--three','2']));
  assert.equal(a.research.three,null);
  assert.equal(b.settings.three,2);
  assert.deepEqual(a.research.summary,b.research.summary);
  assert.deepEqual(a.research.windows,b.research.windows);
  assert.deepEqual(a.archive,b.archive);
  const q=b.research.three;
  assert.equal(q.referenceCount,504);
  assert.equal(q.less,342);
  assert.equal(q.rows.length,3);
  assert.equal(q.sample.cut,2.6682049631152385);
  assert.deepEqual(q.sample.physicalFigure,[3,29]);
  assert.equal(q.sample.found,137);
  assert.equal(q.repeated.false,46);
  for(const row of q.rows){
    assert.ok(!JSON.stringify(row).includes(source.slice(row.location.start,row.location.end)));
    for(const t of row.terms)assert.equal(t.key,t.pieces.map(p=>source.slice(p.start,p.end).toLowerCase()).join(' '));
  }
});
test('all six positions are interchangeable in a group',()=>{
  const single=compare(asText(body)).rows.map(r=>r.score);
  for(const x of [[0,1,2],[0,2,1],[1,0,2],[1,2,0],[2,1,0],[2,0,1]]){
    const q=compare(asText(x.map(i=>body[i])),{three:1,budget:'p01'});
    assert.equal(q.sample.cut,3.6390345247634737);
    assert.deepEqual(q.rows.map(r=>r.score),x.map(i=>single[i]));
    assert.equal(q.peak,Math.max(...single));
  }
});
test('boundaries, raw mode, proofs, lengths and roles are explicit',()=>{
  assert.match(compare(source).reason,/section/);
  assert.match(compare(asText(body.slice(1))).reason,/two more/);
  assert.match(compare(asText(body),{three:1,profile:'abstract'}).reason,/abstract/);
  assert.match(compare(asText(body),{three:1,profile:'caption'}).reason,/caption/);
  assert.match(compare(asText(body),{three:1,rawOnly:true}).reason,/off/);
  assert.match(compare(asText(['Too short.',...body])).reason,/45/);
  assert.match(compare(asText(['word '.repeat(361),...body])).reason,/360/);
  assert.match(compare('# Proof\n\n'+asText(body)).reason,/proof/);
  for(const n of ['-1','0','2.5','4x','0x1','Infinity','1e2','10000000000000000000',''])
    assert.throws(()=>parse([path,'--three='+n]),/three/);
  assert.throws(()=>parse([path,'--three','2','--raw-only']),/three/);
  assert.throws(()=>parse([path,'--three','2','--profile','figure-summary']),/three/);
});
test('links keep UTF-16 coordinates after masks, references and equations',()=>{
  const x='😀 et al. https://example.org/Intro  First person@example.edu Fig. 5 of the \n through this work.';
  const prior='α\nδ\n';
  const z=measure(x,prior.length,indexLines(prior+x));
  assert.ok(z.terms.length);
  for(const t of z.terms){
    assert.equal(t.key,t.pieces.map(p=>(prior+x).slice(p.start,p.end).toLowerCase()).join(' '));
    assert.ok(t.pieces.every(p=>p.line>=3));
  }
  const text=asText(body.map(s=>'The $\\Phi_{k,2}$ and \\cite{PRIVATEKEY} '+s));
  const q=compare(text,{three:1},'latex');
  assert.equal(q.available,true,q.reason);
  assert.equal(JSON.stringify(q).includes('PRIVATEKEY'),false);
  assert.equal(inspectThree(text,analyze(text,'latex'),{three:1}).peak,q.peak);
});
