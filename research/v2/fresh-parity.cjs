'use strict';
const {measure}=require('../../lib/triple');
const {createInterface}=require('node:readline');
const assert=require('node:assert/strict');
const {createHash}=require('node:crypto');
async function run(){
  const v=createInterface({input:process.stdin,crlfDelay:Infinity});
  for await(const line of v){
    const {id,text}=JSON.parse(line);
    const {terms,score}=measure(text,0);
    for(const t of terms){
      assert.ok(t.pieces.every(p=>p.start>=0&&p.start<p.end&&p.end<=text.length));
      assert.equal(t.pieces.map(p=>text.slice(p.start,p.end).toLowerCase()).join(' '),t.key);
    }
    console.log(JSON.stringify({id,hash:createHash('sha256').update(text).digest('hex'),score,links:terms.length}));
  }
}
run().catch(e=>{console.error(e);process.exitCode=1;});
