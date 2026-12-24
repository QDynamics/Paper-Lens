'use strict';
// Read-only evidence next to a match. A second occurrence of a shorter
// sequence does not determine which longer alignment should be preferred.
const {interval}=require('./overlap-core');
const size=6;
function units(d,dict){
  const cells=[];
  let last=null;
  for(const t of d.tokens){
    if(!last||t.start>=last.end){
      let start=t.start,end=t.end;
      while(start>0&&!/\s/u.test(d.source[start-1]))--start;
      while(end<d.source.length&&!/\s/u.test(d.source[end]))++end;
      const raw=d.source.slice(start,end);
      if(!dict.has(raw))dict.set(raw,dict.size);
      last={start,end,value:dict.get(raw)};
    }
    cells.push(last);
  }
  return cells;
}
// Include all intervening characters and every source-token boundary in the
// key. Only two starts are needed to return a counterexample at a given word.
// The two links being compared need not start at the same relative word.
function keys(d){
  const ks=[],ts=d.tokens;
  for(let j=0;j+size<=ts.length;j++){
    const x=ts[j],y=ts[j+size-1];
    if(x.p!==y.p)continue;
    let ranges='';
    for(let z=j;z<j+size;z++)ranges+=(ts[z].start-x.start)+','+(ts[z].end-x.start)+',';
    ks.push([j,ranges+'|'+d.source.slice(x.start,y.end)]);
  }
  return ks;
}
function another(left,right,paired){
  const idx=new Map();
  for(const [n,k] of left){
    const list=idx.get(k);
    if(!list)idx.set(k,[n]);
    else if(list.length===1)list.push(n);
  }
  const out=new Map();
  for(const [j,k] of right){
    const where=idx.get(k);
    if(!where)continue;
    for(let t=0;t<size;t++){
      const current=j+t;
      const primary=paired[current];
      if(primary<0||out.has(current))continue;
      const at=where[0]+t===primary?where[1]:where[0];
      if(at!==undefined)out.set(current,[at,t]);
    }
  }
  return out;
}
function cautions({a,c,view:v}){
  const ac=keys(a),cc=keys(c);
  const back=new Int32Array(a.tokens.length).fill(-1);
  for(const [j,i] of v.old.entries())if(i>=0)back[i]=j;
  const ax=another(ac,cc,v.old),cx=another(cc,ac,back);
  const dict=new Map();
  const tokens=[units(a,dict),units(c,dict)];
  const codes=new Uint8Array(c.tokens.length);
  const counts=[0,0,0];
  for(const [j,i] of v.old.entries()){
    if(i<0)continue;
    let code=0;
    if(tokens[0][i].value!==tokens[1][j].value){code=1;counts[0]++;}
    if(ax.has(j)||cx.has(i)){code|=2;counts[1]++;}
    if(code)counts[2]++;
    codes[j]=code;
  }
  function place(d,item){
    if(!item)return null;
    const [at,t]=item;
    const target=interval(d,at+t,at+t+1);
    return {target,span:interval(d,at,at+size),context:interval(d,Math.max(0,at-6),Math.min(d.tokens.length,at+size+6))};
  }
  function detail(j){
    if(!codes[j])return null;
    const i=v.old[j];
    const limits=t=>({start:t.start,end:t.end});
    return {surface:codes[j]&1?[limits(tokens[0][i]),limits(tokens[1][j])]:null,
      other:[place(a,ax.get(j)),place(c,cx.get(i))]};
  }
  return {codes,counts,detail};
}
module.exports={cautions};
