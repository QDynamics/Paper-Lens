'use strict';
// A display-only sensitivity check. Never modify the score or request a new
// classifier reading. All boundaries refer to one run of the same prose role.
const {reference,windowSizes}=require('../lib/signals');
const {contrast}=require('../lib/contrast');
const profiles=require('../lib/body-statistics.json');

function alternatives(b,settings){
  if(!['contrast','desklib','luca'].includes(b.engine)||!b.check||
     (b.engine==='contrast'&&settings.bodyMetric==='edits'))return null;
  const kind=b.n===89?'short':'body';
  if(b.ref!==kind||b.role&&!/^(introduction|figure)(60|120)$/.test(b.role))return null;
  const rows=['short','body'].map(ref=>{
    const length=ref==='short'?60:120;
    const role=settings.domain==='physics'&&b.role?b.role.replace(/(60|120)$/,String(length)):null;
    const raw=b.engine==='contrast'?contrast(b.text,profiles[length]):b.raw;
    const value=reference(raw,ref,b.engine,settings.budget,role);
    return value&&{active:ref===kind,length,raw,cutoff:value.threshold,above:value.above,role:value.role};
  });
  if(!rows.every(Boolean))return null;
  const use=rows.find(r=>r.active);
  if(use.raw!==b.raw||use.raw!==b.check.raw||use.cutoff!==b.check.threshold||
     use.above!==b.check.above||use.role!==b.check.role||b.check.budget!==settings.budget||
     b.check.kind!==kind||b.check.engine!==b.engine)return null;
  return rows;
}

function lengthGuide(blocks,options={},index=0){
  const settings={budget:'p05',domain:'physics',...options};
  const b=blocks[index];
  if(!b||settings.rawOnly||b.kind==='caption')return null;
  const same=(x,y)=>x&&y&&x.section===y.section&&x.kind===y.kind&&x.first+x.n===y.first;
  let i=index,j=index;
  while(i>0&&same(blocks[i-1],blocks[i]))--i;
  while(j+1<blocks.length&&same(blocks[j],blocks[j+1]))++j;
  const group=blocks.slice(i,j+1);
  if(group.some(x=>!x.eligible||x.unmatched||x.clipped))return null;
  const n=group.reduce((total,x)=>total+x.n,0);
  const sizes=windowSizes(n,b.kind);
  if(sizes.length!==group.length||sizes.some((x,k)=>x!==group[k].n))return null;
  const base={n,first:i,last:j};
  if(b.kind==='abstract'){
    if([79,80,360,361].includes(n)&&group.every(x=>!!x.check===(n>=80&&n<=360))){
      return {...base,type:n<100?'abstract-start':'abstract-end'};
    }
    return null;
  }
  if(n===44||n===45)return !!b.check===(n===45)?{...base,type:'body-start'}:null;
  // Beyond 180 words, complete 120-word windows at the front stay fixed.
  // Rebalancing changes only the remaining one or two windows.
  const prefix=Math.max(0,Math.ceil((n-180)/120));
  const tail=n-120*prefix;
  if(!group.every(x=>x.check))return null;
  const region={...base,tail,prefix,first:i+prefix};
  if(tail===89||tail===90){
    const last=blocks[j];
    const rows=alternatives(last,settings);
    return {...region,type:'reference',rows,changed:rows?rows[0].above!==rows[1].above:null,
      engine:last.engine};
  }
  if(tail===149||tail===150)return {...region,type:'split'};
  if(tail>=178&&tail<=180)return {...region,type:'rebalance'};
  return null;
}

function pairNumbers(raw,cut){
  // Retain the sign of near-ties, even where the main UI rounds both to 3 decimals.
  const compact=[raw,cut].map(x=>String(Number(x.toPrecision(5))));
  return raw!==cut&&compact[0]===compact[1]?[String(raw),String(cut)]:compact;
}
module.exports={lengthGuide,pairNumbers};
