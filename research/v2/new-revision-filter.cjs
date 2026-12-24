'use strict';
const {createInterface}=require('node:readline');
const {evaluate}=require('./field-windows.cjs');
const {distance}=require('../../lib/version-words');
// Eligibility only. Do not compute a detector output or expose the later abstract.
(async()=>{
  for await(const line of createInterface({input:process.stdin,crlfDelay:Infinity})){
    const [first,last]=JSON.parse(line);
    const a=evaluate(first),b=evaluate(last);
    const skip=a.skip?'first/'+a.skip:b.skip?'last/'+b.skip:
      a.n<100||a.n>170?'first/length':distance(a.text,b.text).amount===0?'unchanged visible prose':null;
    console.log(JSON.stringify({skip,first:a.n,last:b.n,hash:[a.hash||null,b.hash||null]}));
  }
})().catch(e=>{console.error(e);process.exitCode=1;});
