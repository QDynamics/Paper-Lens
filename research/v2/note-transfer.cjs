'use strict';
// Score the same archived scientific prose with each of the two 120-word
// references. No model calls, generation, image transfer or adaptation.
const {createInterface}=require('node:readline');
const spec=require('./measurement/direction.json');
const {similarity}=require('./note-pattern.cjs');
async function run(){
  for await(const line of createInterface({input:process.stdin,crlfDelay:Infinity})){
    const x=JSON.parse(line);
    console.log(JSON.stringify([x.id,...['introduction','figure'].map(k=>similarity(x.text,k,spec).raw)]));
  }
}
run().catch(e=>{console.error(e);process.exitCode=1;});
