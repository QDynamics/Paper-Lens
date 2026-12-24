'use strict';
const {createInterface}=require('node:readline');
const {structure,wordPattern}=require('../../lib/structure');
const {windows}=require('../../lib/signals');
const {noteInputs}=require('../../lib/note-comparison');
const {lcs}=require('./revision-language.cjs');

function window(text){
  const d=structure(text,'plain','abstract');
  const blocks=windows(d),b=blocks[0];
  if(blocks.length!==1||!b.eligible||b.unmatched||b.ref!=='abstract'||b.n!==d.tokens.length)
    return {skip:!b||!b.eligible?'input':'length or section',n:d.tokens.length};
  const n=noteInputs(d,blocks)[0];
  if(n?.state==='ready'&&b.text!==n.text)throw Error('Different input for the note statistic');
  return {n:b.n,text:b.text,note:n?.state==='ready'};
}
function observe(x){
  const terms=t=>Array.from(t.matchAll(wordPattern),m=>m[0].toLowerCase());
  const a=terms(x.start),b=terms(x.end);
  const distance=1-2*lcs(a,b)/(a.length+b.length);
  const status=x.start===x.end?'same':distance===0?'same terms':'changed';
  return {start:window(x.start),end:window(x.end),distance,status};
}
(async()=>{
  for await (const line of createInterface({input:process.stdin,crlfDelay:Infinity}))
    console.log(JSON.stringify(observe(JSON.parse(line))));
})().catch(e=>{console.error(e);process.exitCode=1;});
