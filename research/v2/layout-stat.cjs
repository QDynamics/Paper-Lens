'use strict';
const {createInterface}=require('node:readline');
const {local}=require('../../lib/detect');
const {contrast}=require('../../lib/contrast');
const profiles=require('../../lib/body-statistics.json');
const {wordPattern}=require('../../lib/structure');
const {createHash}=require('node:crypto');
async function run(){
  for await(const row of createInterface({input:process.stdin,crlfDelay:Infinity})){
    const {id,text}=JSON.parse(row);
    const hash=createHash('sha256').update(text).digest('hex');
    console.log(JSON.stringify({id,hash,words:[...text.matchAll(wordPattern)].length,
      rank:local(text,'masked').meanRank,contrast:contrast(text,profiles['120'])}));
  }
}
run().catch(e=>{console.error(e);process.exitCode=1;});
