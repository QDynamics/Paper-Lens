'use strict';
// Fixed released statistics. The proposed score uses only three paired
// lexical contrasts and the reference moments of each length.
const {createInterface}=require('node:readline');
const {contrast}=require('../../lib/contrast');
const {bodyValue}=require('../../lib/signals');
const {shift}=require('../../lib/phrasing');
const abstract=require('../../lib/abstract-language.json');
const body=require('../../lib/body-language.json');
const statistics=require('../../lib/body-statistics.json');
async function run(){
  for await(const line of createInterface({input:process.stdin,crlfDelay:Infinity})){
    const {id,n,text}=JSON.parse(line);
    const base=contrast(text,statistics[n]);
    const lexical={abstract:shift(text,abstract.weights),paraphrase:shift(text,body.weights.paraphrase),
      summary:shift(text,body.weights.summary)};
    if(Object.values(lexical).some(x=>!Number.isFinite(x)))throw Error('No phrasing score '+id);
    const values={contrast:base};
    if(n===120)values.edits=bodyValue(text,base).raw;
    console.log(JSON.stringify({id,lexical,values}));
  }
}
run().catch(e=>{console.error(e);process.exitCode=1;});
