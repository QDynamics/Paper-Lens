'use strict';
const {createInterface}=require('node:readline');
const {createHash}=require('node:crypto');
const {vocabulary}=require('../../lib/phrasing');
const {contrast}=require('../../lib/contrast');
const body=require('../../lib/body-statistics.json')['120'];
const maps={
  phrase:require('../../lib/abstract-language.json').weights,
  paraphrase:require('./results/ledger-counts.json').paraphrase.weights,
  summary:require('./results/ledger-counts.json').summary.weights
};
const hash=x=>createHash('sha256').update(x).digest('hex');
function score(t){
  const {keep,n}=vocabulary(t);
  const scores={contrast:contrast(t,body)};
  for(const [method,table] of Object.entries(maps)){
    let z=0;
    for(const w of keep.keys())if(Object.hasOwn(table,w))z+=table[w]*(w.includes(' ')?.5:1)/Math.sqrt(n);
    scores[method]=z;
  }
  return scores;
}
function cell(c){
  const {text,...base}=c;
  return text?{...base,hash:hash(text),values:score(text)}:base;
}
async function run(){
  for await(const line of createInterface({input:process.stdin,crlfDelay:Infinity})){
    const record=JSON.parse(line);
    if(record.cells){
      record.cells=record.cells.map(cell);
      console.log(JSON.stringify(record));
    }else if(record.sections){
      for(const k of Object.keys(record.sections))record.sections[k]=cell(record.sections[k]);
      console.log(JSON.stringify(record));
    }else console.log(JSON.stringify(cell(record)));
  }
}
run().catch(e=>{console.error(e);process.exitCode=1;});
