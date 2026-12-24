'use strict';
const {contributions}=require('./fresh-pattern.cjs');
const {createInterface}=require('node:readline');
const {createHash}=require('node:crypto');
function passage(text){
  // Remove recognisable link and citation fragments rather than awarding
  // positive or negative points for a bibliography conversion.
  return text.replace(/\b(?:https?:\/\/|www\.)[^\s]+/gi,' ')
    .replace(/\b\S+@\S+\.\S+\b/g,' ')
    .replace(/\b[eE]t\s+al\.?(?=\W|$)/g,' ')
    .replace(/\b(?:figs?|eqs?|refs?)\.\s*\d+/gi,' ');
}
function measure(text,weights,detail=false){
  return contributions(passage(text),weights,detail);
}
if(require.main===module)(async()=>{
  const weights=require(process.argv[2]);
  for await(const line of createInterface({input:process.stdin,crlfDelay:Infinity})){
    const {id,text}=JSON.parse(line);
    const hash=createHash('sha256').update(text).digest('hex');
    console.log(JSON.stringify({id,hash,...measure(text,weights)}));
  }
})().catch(e=>{console.error(e);process.exitCode=1;});
module.exports={measure,passage};
