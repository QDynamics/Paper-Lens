'use strict';
const {changes,distance}=require('../../lib/version-words');
const {vocabulary}=require('../../lib/phrasing');
const {createInterface}=require('node:readline');
const assert=require('node:assert/strict');
async function run(){
  const [path]=process.argv.slice(2);
  const weights=path?require(path):null;
  for await(const line of createInterface({input:process.stdin,crlfDelay:Infinity})){
    const {paper,part,values}=JSON.parse(line);
    if(!weights){
      assert.equal(part,'derive');
      if(!distance(values.initial,values.original).amount)continue;
      const keys=k=>Array.from(vocabulary(values[k]).keep.keys());
      console.log(JSON.stringify({paper,original:keys('original'),one:keys('polish1'),four:keys('polish4')}));
      continue;
    }
    const scores={};
    for(const name of Object.keys(values)){
      if(name==='initial')continue;
      for(const key of name==='original'?['initial']:['initial','original']){
        if(!(key in values))continue;
        const z=changes(values[key],values[name],weights);
        assert.ok(z);delete z.links;
        const id=key==='initial'?name:'direct-'+name;
        scores[id]=z;
      }
    }
    console.log(JSON.stringify({paper,scores}));
  }
}
run().catch(e=>{console.error(e);process.exitCode=1;});
