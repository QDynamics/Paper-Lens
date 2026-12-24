'use strict';
const {createInterface}=require('node:readline');
const {createHash}=require('node:crypto');
const {readFileSync}=require('node:fs');
const {structure}=require('../../lib/structure');
const {candidates}=require('../../lib/scan-windows');
const {shift}=require('../../lib/phrasing');
const sha=t=>createHash('sha256').update(t).digest('hex');
const excluded=new Set('section sections figure figures fig figs table tables appendix theorem equation equations eq lemma proposition proof corollary al et see note noted'.split(' '));
function without(weights){
  return Object.fromEntries(Object.entries(weights).filter(([s])=>s.split(' ').every(w=>!excluded.has(w))));
}
function first(blocks,weights){
  let top=null;
  for(const b of blocks){
    const value=shift(b.text,weights);
    if(!Number.isFinite(value))throw Error('Unexpected unscored window');
    if(!top||top.value<value)top={value,at:b.first,start:b.start,end:b.end};
  }
  return top;
}
function visit(text,weights,short,auto){
  const doc=structure(text,auto?'auto':'plain','body');
  const {sliding}=candidates(doc);
  const raw=first(sliding,weights),drop=first(sliding,short);
  return {n:doc.tokens.length,k:sliding.length,sha:sha(text),raw,drop,doc};
}
async function run(){
  const table=JSON.parse(readFileSync(process.argv[2],'utf8')).weights,short=without(table);
  console.error(Object.keys(table).length-Object.keys(short).length,'terms removed');
  for await(const line of createInterface({input:process.stdin,crlfDelay:Infinity})){
    const r=JSON.parse(line);
    if(process.argv[3]==='one'){
      console.log(JSON.stringify({id:r.id,hash:sha(r.text),value:shift(r.text,short)}));
      continue;
    }
    const {doc,...out}=visit(r.text,table,short,r.full);
    if(r.target){
      const [a,b]=r.target;
      const inTarget=token=>a<=(token.start+token.end)/2&&(token.start+token.end)/2<b;
      out.trueWords=doc.tokens.filter(inTarget).length;
      for(const item of [out.raw,out.drop])if(item)
        item.overlap=doc.tokens.slice(item.at,item.at+120).filter(inTarget).length;
    }
    console.log(JSON.stringify(out));
  }
}
if(require.main===module)run().catch(e=>{console.error(e);process.exitCode=1;});
module.exports={first,without,visit};
