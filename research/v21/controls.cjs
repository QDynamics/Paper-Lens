'use strict';
const fs=require('node:fs');
const {analyze}=require('../../lib/manuscript');
const {parseSource}=require('../../lib/typesetting');
const {LocalProcess}=require('../../lib/deep');
function halves(a,b){
  const items=[a,b].map(x=>{
    const doc=parseSource(x,'plain');
    if(doc.sentences.length<2)return null;
    const tail=doc.sentences.slice(1).reduce((p,s)=>Math.abs(s.first-doc.tokens.length/2)<Math.abs(p.first-doc.tokens.length/2)?s:p);
    return [x.slice(0,tail.start).trim(),x.slice(tail.start).trim()];
  });
  return items.every(Boolean)?items[0][0]+' '+items[1][1]:null;
}
async function main(){
  const data=JSON.parse(fs.readFileSync(0,'utf8')),texts=[],items=[];
  for(const [set,arm,profile,a,b] of data){
    const src=b?halves(a,b):a;
    const key=set+'/'+arm,item={key,profile,blocks:[]};
    items.push(item);
    if(!src)continue;
    const r=analyze(src,'auto',{profile,domain:'physics',budget:'p05'});
    for(const x of r.blocks){
      if(!x.check||x.kind!==profile)continue;
      item.blocks.push({x,idx:texts.length});
      texts.push(x.text);
    }
  }
  const {reference}=require('../../lib/signals');
  const out={};
  for(const engine of ['quick','desklib','luca']){
    const c=engine==='quick'?null:new LocalProcess({engine});
    const result=out[engine]={};
    const rows=[];
    try{
      if(c)for(let i=0;i<texts.length;i+=250){
        const y=await c.score(texts.slice(i,i+250));
        rows.push(...y.rows);
        result.component={revision:y.revision,device:y.device,precision:y.precision};
      }
    }finally{c?.dispose();}
    for(const item of items){
      const r=result[item.key]??={n:0,assessed:0,alert:0,omitted:0};
      r.n++;
      if(!item.blocks.length||item.blocks.some(({idx})=>rows[idx]?.clipped)){r.omitted++;continue;}
      r.assessed++;
      if(item.blocks.some(({x,idx})=>c?reference(rows[idx].margin,x.ref,engine,'p05',x.role).above:x.check.above))r.alert++;
    }
  }
  console.log(JSON.stringify(out));
}
main().catch(e=>{console.error(e.message);process.exitCode=1;});
