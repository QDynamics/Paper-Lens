'use strict';
const {structure}=require('../../lib/structure');
const {createInterface}=require('node:readline');
function locate(doc,start,end){
  if(start==='')return null;
  const a=Number(start),b=Number(end);
  if(!Number.isInteger(a)||a<0||b<=a||b>doc.visible.length)throw Error('Invalid source span');
  return doc.sentences.filter(r=>r.start<b&&r.end>a).map(r=>r.id);
}
(async()=>{
  for await(const line of createInterface({input:process.stdin,crlfDelay:Infinity})){
    const {x,y,labels,n}=JSON.parse(line);
    const a=structure(x,'plain'),b=structure(y,'plain');
    const spans=labels.map(l=>[locate(a,l.earlierStart,l.earlierEnd),locate(b,l.currentStart,l.currentEnd)]);
    console.log(JSON.stringify({n,spans}));
  }
})().catch(e=>{console.error(e);process.exitCode=1;});
