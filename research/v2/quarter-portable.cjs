'use strict';
const {createInterface}=require('node:readline');
const {createHash}=require('node:crypto');
const {bodyValue}=require('../../lib/signals');
const {contrast}=require('../../lib/contrast');
const stats=require('../../lib/body-statistics.json')['120'];
async function run(){
  let seen=0;
  for await(const line of createInterface({input:process.stdin,crlfDelay:Infinity})){
    const {text,id}=JSON.parse(line);
    const hash=createHash('sha256').update(text).digest('hex');
    const raw=bodyValue(text,contrast(text,stats)).raw;
    console.log(JSON.stringify([id,hash,raw]));
    if(++seen%50000===0)console.error('scored',seen);
  }
}
run().catch(e=>{console.error(e);process.exitCode=1;});
