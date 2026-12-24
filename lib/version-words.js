'use strict';
const {vocabulary}=require('./phrasing');
const {wordPattern}=require('./structure');

// Two bounded abstract windows. Whitespace and casing do not affect the
// amount of revision. A swapped phrase is counted as a removal and addition.
function distance(first,last){
  const words=v=>Array.from(v.matchAll(wordPattern),m=>m[0].toLowerCase());
  const a=words(first),b=words(last);
  if(Math.min(a.length,b.length)<1||Math.max(a.length,b.length)>360)return null;
  const row=new Uint16Array(b.length+1);
  for(const token of a){
    let nw=0;
    for(let j=1;j<=b.length;j++){
      const above=row[j];
      row[j]=token===b[j-1]?nw+1:Math.max(above,row[j-1]);
      nw=above;
    }
  }
  const retained=row[b.length],removed=a.length-retained,added=b.length-retained;
  return {removed,added,retained,amount:(removed+added)/(a.length+b.length)};
}
function changes(first,last,weights,explain=false){
  const diff=distance(first,last);
  if(!diff)return null;
  const a=vocabulary(first),b=vocabulary(last);
  function total(view,other,sign){
    let sum=0,directional=0;
    const links=[];
    for(const [term,span] of view.keep){
      if(!Object.hasOwn(weights,term))continue;
      const v=weights[term];
      sum+=v;
      if(!other.keep.has(term)){
        directional+=sign*v;
        if(explain)links.push({term,side:sign===1?'current':'prior',...span,weight:sign*v});
      }
    }
    return {raw:sum/Math.sqrt(view.n),directional,links};
  }
  const old=total(a,b,-1),now=total(b,a,1);
  const normal=Math.sqrt(Math.max(8,diff.added+diff.removed));
  const edit=(now.directional+old.directional)/normal;
  const links=explain?[...now.links,...old.links].map(x=>({...x,effect:x.weight/normal}))
      .sort((a,b)=>Math.abs(b.effect)-Math.abs(a.effect)||a.start-b.start):[];
  return {...diff,prior:old.raw,final:now.raw,delta:now.raw-old.raw,half:now.raw-.5*old.raw,edit,links};
}
module.exports={changes,distance};
