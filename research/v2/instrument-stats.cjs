'use strict';
// Use exactly the same window and denominators for all local methods.
const {createInterface}=require('node:readline');
const {similarity}=require('./note-pattern.cjs');
const spec=require('./measurement/direction.json');
const {abstractValue,bodyValue,reference}=require('../../lib/signals');
const {local}=require('../../lib/detect');
const {contrast}=require('../../lib/contrast');
const profile=require('../../lib/body-statistics.json');
const {createHash}=require('node:crypto');
const assert=require('node:assert/strict');
function inspect(r){
  const t=r.text,role=r.role,n=r.n;
  const mode=role==='abstract'?'abstract':n===120?'body':n===60?'short':null;
  const hash=createHash('sha256').update(t).digest('hex');
  assert.ok(!r.hash||hash===r.hash);
  const values={};
  if(mode==='abstract'){
    values.rank=local(t,'masked').meanRank;
    for(const method of ['shift','combined'])values[method]=abstractValue(t,values.rank,method).raw;
  }else if(mode){
    values.contrast=contrast(t,profile[n]);
    if(n===120)for(const method of ['edits','cross'])values[method]=bodyValue(t,values.contrast,0,method).raw;
  }
  if(mode==='body'||mode==='abstract')values.note=similarity(t,role,spec).raw;
  for(const value of Object.values(values))assert.ok(Number.isFinite(value));
  return {id:r.id,hash,values};
}
async function run(){
  for await(const line of createInterface({input:process.stdin,crlfDelay:Infinity})){
    console.log(JSON.stringify(inspect(JSON.parse(line))));
  }
}
if(require.main===module)run().catch(e=>{console.error(e);process.exitCode=1;});
module.exports={inspect};
