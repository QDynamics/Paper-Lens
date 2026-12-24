'use strict';
const {createInterface}=require('node:readline');
const {createHash}=require('node:crypto');
const {contrast}=require('../../lib/contrast');
const {bodyValue}=require('../../lib/signals');
const {wordPattern}=require('../../lib/structure');
const profiles=require('../../lib/body-statistics.json');
async function execute(){
  for await(const line of createInterface({input:process.stdin,crlfDelay:Infinity})){
    const r=JSON.parse(line);
    const n=Array.from(r.text.matchAll(wordPattern)).length;
    if(n!==r.n||![60,120].includes(n))throw Error('Bad length '+r.id);
    const raw=contrast(r.text,profiles[n]);
    const edits=n===120?bodyValue(r.text,raw).raw:undefined;
    const hash=createHash('sha256').update(r.text).digest('hex');
    console.log(JSON.stringify({id:r.id,hash,contrast:raw,edits}));
  }
}
execute().catch(e=>{console.error(e);process.exitCode=1;});
