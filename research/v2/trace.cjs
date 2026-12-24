'use strict';
const {createInterface}=require('node:readline');
const {terms}=require('../../lib/science');
const {makeIndex,lexical,retrieve,plausible,distinct}=require('../../lib/trace');

function rank(query,targets){
  const old=terms(query);
  const scores=targets.map((s,i)=>({i,n:terms(s).filter(k=>old.includes(k)).length}))
    .sort((a,b)=>b.n-a.n||a.i-b.i);
  const index=makeIndex(targets);
  const rows=retrieve(index,lexical(query));
  const rounded=rows.map(x=>({...x,score:+x.score.toFixed(5)}));
  if(distinct(rounded,targets.length)!==distinct(rows,targets.length))throw Error('precision changed the decision');
  if(distinct(rows,targets.length)!==!!(targets.length>=2&&rows[0]?.shared.length>=3&&rows[0]?.phrases.length>=2&&rows[0].score>=3*(rows[1]?.score||0)))
    throw Error('check the frozen criterion');
  return {old:scores.filter(row=>row.n).map(row=>row.i),
    candidates:rows.map(x=>[x.id,x.shared.length,x.phrases.length,+x.score.toFixed(5),Number(plausible(x))])};
}
async function run(){
  for await(const input of createInterface({input:process.stdin,crlfDelay:Infinity})){
    const {query,targets,answer}=JSON.parse(input);
    const result=rank(query,targets);
    const negative=rank(query,targets.filter((_,i)=>i!==answer));
    console.log(JSON.stringify({...result,negative:negative.candidates}));
  }
}
run().catch(error=>{console.error(error);process.exitCode=1;});
