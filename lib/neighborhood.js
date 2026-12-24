'use strict';
const {wordPattern,compact}=require('./structure');
const {contrast}=require('./contrast');
const {local}=require('./detect');
const stats=require('./body-statistics.json');

function centers(n,step=20){
  if(!Number.isSafeInteger(n)||n<60||n>360||![20,60].includes(step))return [];
  const starts=[0];
  while(starts.at(-1)+60<n)starts.push(Math.min(n-60,starts.at(-1)+step));
  // Token centers are i + 0.5. For ties assign the token to the left.
  const split=(a,b)=>30+Math.ceil((a+b)/2);
  return starts.map((i,k)=>({i,lo:k?split(starts[k-1],i):0,hi:k+1<starts.length?split(i,starts[k+1]):n}));
}
function contextSlices(view,offset=0){
  const tokens=Array.from(view.matchAll(wordPattern),m=>({a:m.index,b:m.index+m[0].length}));
  const n=tokens.length;
  if(n<80||n>360)return [];
  const coarse=new Map(centers(n,60).map(x=>[x.i,x]));
  return centers(n).map(({i,lo,hi})=>{
    const a=tokens[i].a,b=tokens[i+59].b;
    const text=compact(view.slice(a,b));
    const c=coarse.get(i);
    return {i,lo,hi,coarse:c?[c.lo,c.hi]:null,
      start:offset+tokens[lo].a,end:offset+tokens[hi-1].b,contextStart:offset+a,contextEnd:offset+b,text};
  });
}
function values(text){
  const r=local(text,'masked');
  return {rank:r.meanRank,contrast:contrast(text,stats['60'])};
}
module.exports={centers,contextSlices,values};
