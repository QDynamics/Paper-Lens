'use strict';
const {createInterface}=require('node:readline');
const {wordPattern}=require('../../lib/structure');
const {bodyValue}=require('../../lib/signals');
const {contrast}=require('../../lib/contrast');
const profiles=require('../../lib/body-statistics.json');
const {createHash}=require('node:crypto');
function evaluate(text){
  const n=Array.from(text.matchAll(wordPattern)).length;
  const baseline=contrast(text,profiles[n<90?'60':'120']);
  const cross=bodyValue(text,baseline,0,'cross').raw;
  if(!Number.isFinite(cross))throw Error('Invalid full reading');
  return {n,contrast:baseline,cross};
}
async function run(){
  let count=0;
  for await(const line of createInterface({input:process.stdin,crlfDelay:Infinity})){
    const r=JSON.parse(line);
    if(r.id!=='p'+count++)throw Error('Input changed');
    const hash=createHash('sha256').update(r.text).digest('hex');
    console.log(JSON.stringify({id:r.id,hash,...evaluate(r.text)}));
  }
}
if(require.main===module)run().catch(e=>{console.error(e);process.exitCode=1;});
module.exports={evaluate};
