'use strict';
// Snapshot of the original Paper Lens 2.0 version aligner before the author-revision study.
function originalLinks(a,b){
  const exact=new Map(),gramIndex=new Map(),linked=new Map(),seen=new Set();
  for(const [i,x] of a.entries()){
    if(!exact.has(x.key))exact.set(x.key,[]);
    exact.get(x.key).push(i);
    for(const g of x.grams){
      if(!gramIndex.has(g))gramIndex.set(g,[]);
      if(gramIndex.get(g).length<=40)gramIndex.get(g).push(i);
    }
  }
  for(const [j,x] of b.entries()){
    const i=exact.get(x.key)?.shift();
    if(i!=null){linked.set(j,{i,exact:true});seen.add(i);}
  }
  const candidates=[];
  for(const [j,x] of b.entries()){
    if(linked.has(j))continue;
    const tally=new Map();
    for(const g of x.grams){
      const ids=gramIndex.get(g);
      if(ids&&ids.length<=40)for(const i of ids)if(!seen.has(i))tally.set(i,1+(tally.get(i)||0));
    }
    for(const [i,n] of tally){
      const ratio=2*n/(x.grams.size+a[i].grams.size);
      if(ratio>=.3)candidates.push({i,j,ratio,distance:Math.abs(j-i)});
    }
  }
  candidates.sort((x,y)=>y.ratio-x.ratio||x.distance-y.distance);
  for(const {i,j,ratio} of candidates)if(!seen.has(i)&&!linked.has(j)){
    linked.set(j,{i,ratio});seen.add(i);
  }
  return linked;
}
module.exports={originalLinks};
