'use strict';
// Return only the application's existing aggregate measurements, without a new decision.
const assert = require('node:assert/strict');
const {createInterface} = require('node:readline');
const {inspect} = require('../../lib/abstract-scan');
const {readLocal} = require('../../lib/local-sentences');
const {summarizeGroup} = require('../../lib/aggregate');

function measure({blocks, section, count, scores}){
  const output = {};
  for(const key of ['quick', 'desklib', 'luca']){
    const extra = key === 'quick' ? null :
      readLocal({texts: new Array(count), original: count, paragraphs: false}, scores[key], key);
    const result = output[key] = {};
    for(const budget of ['p05', 'p01']){
      const options = {budget, domain:'physics'};
      const measured = inspect(blocks, extra, options);
      if(section === 'abstract'){
        assert.equal(measured[0].role,'abstract0');
        assert.equal(measured.filter(b=>b.check).length,1);
        assert(measured[0].check);
        result.raw = measured[0].raw;
        continue;
      }
      const g = summarizeGroup(measured, 'introduction', options);
      assert.equal(g.state,'experimental');
      assert.equal(g.method,key);
      assert.equal(g.blocks, measured.filter(b=>b.check).length);
      if(budget === 'p01'){
        assert.equal(g.mean,result.mean);
        assert.equal(g.upper,result.upper);
      }
      result[budget] = g.fraction;
      result.mean = g.mean;
      result.upper = g.upper;
    }
  }
  return output;
}

(async()=>{
  for await(const line of createInterface({input:process.stdin, crlfDelay:Infinity})){
    process.stdout.write(JSON.stringify(measure(JSON.parse(line)))+'\n');
  }
})().catch(err=>{console.error(err.stack);process.exitCode=1;});
