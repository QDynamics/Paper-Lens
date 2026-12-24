'use strict';
const {createInterface}=require('node:readline');
const {structure}=require('../../lib/structure');
const {candidates}=require('../../lib/scan-windows');
function measure(t,regions){
  const doc=structure(t,'plain','body');
  const {base,sliding}=candidates(doc);
  // Link synthetic labels only after scoring inputs are determined. Each
  // token belongs to the span containing the middle of its UTF-16 range.
  const truth=[];
  for(let i=0;i<doc.tokens.length;i++){
    const token=doc.tokens[i],at=(token.start+token.end)/2;
    if(!regions.some(([a,b])=>a<=at&&at<b))continue;
    if(truth.at(-1)?.[1]===i)truth.at(-1)[1]++;
    else truth.push([i,i+1]);
  }
  return {length:t.length,n:doc.tokens.length,base,sliding,truth};
}
async function run(){
  for await(const line of createInterface({input:process.stdin,crlfDelay:Infinity})){
    console.log(JSON.stringify(measure(...JSON.parse(line))));
  }
}
if(require.main===module)run().catch(e=>{console.error(e);process.exitCode=1;});
module.exports={measure};
