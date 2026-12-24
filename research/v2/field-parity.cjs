'use strict';
// Independent path from the archived raw readings to what the workbench displays.
// Never generate or default a classifier score, including for clipped passages.
const assert=require('node:assert/strict');
const {createInterface}=require('node:readline');
const {createHash}=require('node:crypto');
const {structure}=require('../../lib/structure');
const {score}=require('../../lib/signals');
const {inspect}=require('../../lib/abstract-scan');
const {adapters}=require('../../lib/adapters');
const hash=x=>createHash('sha256').update(x).digest('hex');

function check(item,summary){
  const {original}=item.raw;
  const doc=structure(original,'auto','abstract');
  const split=Math.floor(doc.sentences.length/2);
  const prefix=split?original.slice(0,doc.sentences[split-1].end).trimEnd()+' ':'';
  for(const r of item.entries){
    const text=(r.name.startsWith('complete')?prefix:'')+item.raw[r.name];
    assert.equal(hash(text),r.rawTextHash);
    const blocks=score(r.name==='original'?doc:structure(text,'auto','abstract'));
    assert.equal(blocks.length,1);
    const b=blocks[0];
    assert.equal(b.n,r.n);
    assert.equal(hash(b.text),r.hash);
    assert.equal(b.ref,'abstract');
    assert.equal(b.role,'abstract0');
    summary.windows++;
    if(b.text!==b.view)summary.whitespace++;
    if(r.latex)summary.latex++;
    for(const budget of ['p05','p01'])for(const [domain,key] of [['physics','physics'],['general','archive']]){
      for(const [engine,cuts] of Object.entries(item.reference)){
        const classifier=Object.hasOwn(adapters,engine);
        const scores=classifier?{engine,revision:adapters[engine].revision,schema:'paper-lens-scores/2',
          rows:[r[engine]],device:'cuda',precision:'fp16'}:null;
        const [block]=inspect(blocks,scores,{budget,domain,abstractMetric:classifier?'rank':engine});
        assert.equal(block.engine,engine);
        assert.equal(block.raw,classifier?r[engine].margin:r.values[engine]);
        summary.raw++;
        if(classifier&&r[engine].clipped){
          assert.equal(block.check,null);
          summary.skipped++;
        }else{
          assert.equal(block.check.threshold,cuts[key][budget]);
          assert.equal(block.check.above,block.raw>cuts[key][budget]);
          summary.comparisons++;
        }
      }
    }
  }
}
async function run(){
  const summary={windows:0,whitespace:0,latex:0,raw:0,comparisons:0,skipped:0};
  for await(const line of createInterface({input:process.stdin,crlfDelay:Infinity})){
    check(JSON.parse(line),summary);
  }
  assert.equal(summary.windows*20,summary.raw);
  assert.equal(summary.raw,summary.comparisons+summary.skipped);
  console.log(JSON.stringify(summary));
}
if(require.main===module)run().catch(e=>{console.error(e);process.exitCode=1;});
module.exports={check};
