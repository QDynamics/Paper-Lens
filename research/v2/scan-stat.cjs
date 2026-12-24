'use strict';
const {createInterface}=require('node:readline');
const {vocabulary,shift}=require('../../lib/phrasing');
const {evaluate}=require('./paragraph-stat.cjs');
async function run(){
  const counts=process.argv[2]==='counts';
  const weights=counts?null:JSON.parse(require('fs').readFileSync(process.argv[2],'utf8')).weights;
  for await(const line of createInterface({input:process.stdin,crlfDelay:Infinity})){
    const r=JSON.parse(line);
    if(counts){
      const {keep,n}=vocabulary(r);
      console.log(JSON.stringify([n,[...keep.keys()]]));
    }else{
      const paired=shift(r.text,weights);
      if(!Number.isFinite(paired))throw Error('Non-finite frequency contrast');
      console.log(JSON.stringify({id:r.id,...evaluate(r.text),paired}));
    }
  }
}
run().catch(e=>{console.error(e);process.exitCode=1;});
