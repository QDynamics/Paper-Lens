'use strict';
const {contrast}=require('../../lib/contrast');
const profiles=require('../../lib/body-statistics.json');
const {createInterface}=require('node:readline');
const lines=createInterface({input:process.stdin,crlfDelay:Infinity});
lines.on('line',line=>{
  const r=JSON.parse(line);
  const profile=profiles[r.n<=89?'60':'120'];
  const start=performance.now();
  const x=contrast(r.text,profile);
  console.log(JSON.stringify([r.id,x,performance.now()-start]));
});
