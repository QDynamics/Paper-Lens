'use strict';
const {protect,tokenize}=require('../../lib/prose');
const {local}=require('../../lib/detect');
const {createInterface}=require('node:readline');
function center(text) {
  const words=Array.from(text.matchAll(/[\p{L}\p{N}]+(?:['’][\p{L}\p{N}]+)*/gu));
  const first=Math.floor((words.length-120)/2), last=words[first+119];
  return text.slice(words[first].index,last.index+last[0].length).replace(/\s+/g,' ');
}
async function run(){
  for await (const line of createInterface({input:process.stdin,crlfDelay:Infinity})) {
    const row=JSON.parse(line);
    const start=performance.now();
    if(row.set==='body')row.text=center(protect(row.text,'auto',true).text);
    const result=local(row.text,row.set==='body'?'plain':'auto');
    row.ms=performance.now()-start;
    row.rank=result.chunks.reduce((sum,c)=>sum+c.n*c.index,0)/result.total;
    row.coverage=result.score;
    row.n=result.total;
    row.text=result.masked.replace(/\s+/g,' ').trim();
    if(!row.n || (row.set==='body' && (tokenize(row.text).length!==120 || row.coverage!==row.old)))
      throw Error('Unexpected input '+row.id);
    console.log(JSON.stringify(row));
  }
}
run().catch(e=>{console.error(e.message);process.exitCode=1});
