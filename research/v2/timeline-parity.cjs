'use strict';
// End-to-end through the worker output, independent of the paper-selection code.
const {createInterface}=require('node:readline');
const assert=require('node:assert/strict');
const {analyze,compactReview}=require('../../lib/manuscript');
const {versionView}=require('../../lib/version-comparison');
const {structure}=require('../../lib/structure');
const ref=require('../../lib/version-reference');
const counted={papers:0,pairs:0,unchanged:0,budgets:0,terms:0,ranges:0};
const close=(x,y)=>assert.ok(Number.isFinite(x)&&Math.abs(x-y)<1e-11,'Different statistic');
function run({first,original,tests}){
  counted.papers++;
  const segments=structure(original,'auto','abstract').sentences;
  const lead=segments[Math.floor(segments.length/2)-1];
  for(const {body,completion,direct,expected} of tests){
    const prior=direct?original:first;
    const text=completion?original.slice(0,lead.end).trimEnd()+' '+body:body;
    const options={versionCheck:true,domain:'physics',prior,profile:'abstract'};
    const r=compactReview(analyze(text,'auto',options));
    const z=r.versionPair;
    if(!expected.amount){assert.equal(z.skip,'unchanged');counted.unchanged++;continue;}
    assert.ok(z&&!z.skip,z?.skip);
    counted.pairs++;
    for(const k of ['added','removed','retained','amount','final','half'])close(z[k],expected[k]);
    close(z.prior.raw,expected.prior);
    close(z.terms.reduce((a,t)=>a+t.effect,0),z.half);
    close(z.terms.reduce((a,t)=>a+t.after,0),z.final);
    const read=(pieces,input)=>pieces.map(p=>input.slice(p.start,p.end).toLowerCase()).join(' ');
    for(const t of z.terms){
      if(t.prior.length)assert.equal(read(t.prior,prior),t.term);
      if(t.current.length)assert.equal(read(t.current,text),t.term);
      assert.ok(t.prior.length||t.current.length);
      counted.terms++;
      counted.ranges+=t.prior.length+t.current.length;
    }
    for(const budget of ['p05','p01']){
      const report=versionView(z,{...options,budget});
      for(const [k,field] of [['half','paired'],['final','final']]){
        assert.equal(report[field].above,expected[k]>ref.history[budget][k].cut);
        assert.equal(report[field].less,ref.ordered[k].filter(v=>v<expected[k]).length);
      }
      counted.budgets++;
    }
  }
}
(async()=>{
  for await(const line of createInterface({input:process.stdin,crlfDelay:Infinity}))run(JSON.parse(line));
  console.log(JSON.stringify(counted));
})().catch(e=>{console.error(e);process.exitCode=1;});
