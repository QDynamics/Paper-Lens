'use strict';
const {structure}=require('./structure');
const {quantities}=require('./quantities');

function parts(s){
  return Array.from(s.text.matchAll(/(?:\d+(?:\.\d+)?(?:[eE][+-]?\d+)?|[\p{L}\p{N}]+(?:['’][\p{L}\p{N}]+)*|[≤≥±≠=<>%+\u2212-])/gu),
    m=>({start:s.start+m.index,end:s.start+m.index+m[0].length,key:m[0].toLowerCase()}));
}
function runIds(words){
  return new Set(words.slice(1).map((w,i)=>words[i].key+' '+w.key));
}
function changed(a,b){
  // Token LCS. Bound the matrix for pathological unpunctuated paragraphs.
  if(a.length*b.length>180000||Math.max(a.length,b.length)>1600)return b.length?[{start:b[0].start,end:b.at(-1).end}]:[];
  const dp=Array.from({length:a.length+1},()=>new Uint16Array(b.length+1));
  for(let i=a.length-1;i>=0;i--)for(let j=b.length-1;j>=0;j--)
    dp[i][j]=a[i].key===b[j].key?1+dp[i+1][j+1]:Math.max(dp[i+1][j],dp[i][j+1]);
  const gaps=[];
  let gap=null;
  for(let i=0,j=0;j<b.length;){
    if(i<a.length&&a[i].key===b[j].key){gap=null;i++;j++;}
    else if(i<a.length&&dp[i+1][j]>dp[i][j+1])i++;
    else{
      if(!gap){gap={start:b[j].start,end:b[j].end};gaps.push(gap);}else gap.end=b[j].end;
      j++;
    }
  }
  return gaps;
}
function sensitive(before,after){
  const qs=s=>quantities(s).map(q=>[q.value,q.dim,q.factor,q.error]);
  const labels=s=>s.match(/\\(?:[a-zA-Z]*ref|cite\w*)\{[^}]+\}|\b(?:fig(?:ure)?|sample|panel|device|group|table)\.?\s*[A-Z0-9](?:\([a-z]\))?(?!\w)/gi)||[];
  const polarity=s=>s.toLowerCase().match(/\b(?:not|never|only|unless|no|none|all|every|may|might|cannot|suggest\w*|prov(?:e[snd]?|ing)|confirm\w*|experimental\w*|simulated|increases?|decreases?|above|below|larger|smaller|higher|lower)\b/g)||[];
  const math=s=>s.match(/\$[^$]+\$|\\\(.+?\\\)|[<>≤≥±≠=]/g)||[];
  return [['Quantity or unit',qs],['Reference or object',labels],['Scope or interpretation',polarity],['Mathematical expression',math]]
    .filter(([,fn])=>JSON.stringify(fn(before))!==JSON.stringify(fn(after))).map(([name])=>name);
}
function list(doc){
  return doc.sentences.map(s=>{
    const tokens=parts(s);
    return {s,tokens,grams:runIds(tokens),key:s.text.replace(/\s+/g,' ').trim()};
  });
}
function initial(a,b){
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
// Reopen a match only when the primary pairing left a sentence unassigned.
// Look for recoverable content words between ordered, known neighbours.
const filler=new Set('the and for with our are this that than was have has its can not all from which each were using these into use their but between both any also may same thus when those one other such see then first result results math equation ref citation figure shown while used where show'.split(' '));
function topics(x){
  return x.topics??=new Set(x.tokens.map(w=>w.key).filter(t=>t.length>=3&&!filler.has(t)&&/\p{L}/u.test(t)));
}
function countShared(a,b){
  let n=0;
  for(const word of a)if(b.has(word))n++;
  return n;
}
function align(a,b){
  const linked=initial(a,b);
  const seen=new Set([...linked.values()].map(x=>x.i));
  const remaining=[];
  for(let j=0;j<b.length;j++)if(!linked.has(j)){
    const before=linked.get(j-1)?.i,after=linked.get(j+1)?.i;
    if(before==null&&after==null)continue;
    const lo=before!=null?before+1:Math.max(0,after-2);
    const hi=after!=null?after:Math.min(a.length,before+3);
    if(hi-lo>3||lo>=hi)continue;
    const bracket=before!=null&&after!=null;
    for(let i=lo;i<hi;i++)if(!seen.has(i)){
      const x=topics(a[i]),y=topics(b[j]),n=countShared(x,y);
      if(n<3)continue;
      const ratio=2*n/(x.size+y.size);
      const score=ratio+(bracket&&hi-lo===1?.12:0);
      if(score>=.58&&Math.max(x.size,y.size)<=3*Math.min(x.size,y.size))
        remaining.push({j,i,ratio,score});
    }
  }
  for(const {j,i,ratio} of remaining.sort((x,y)=>y.score-x.score))if(!linked.has(j)&&!seen.has(i)){
    linked.set(j,{i,ratio,method:'words within aligned neighbours'});
    seen.add(i);
  }
  return linked;
}

// Keep splits and merges as secondary suggestions. They do not erase an
// addition or deletion, or edit the former one-to-one sentence alignment.
function secondary(a,b,links){
  const out=[];
  function find(old,newer,index,mode){
    const used=new Set();
    for(let j=0;j<newer.length;j++){
      if(index.has(j))continue;
      let best;
      for(const k of [j-1,j+1]){
        const match=index.get(k);
        if(!match||match.exact||used.has(match.i))continue;
        const i=match.i;
        const x=old[i],y=newer[j],z=newer[k];
        if(x.tokens.length<=Math.max(y.tokens.length,z.tokens.length)||x.tokens.length<12)continue;
        if(y.s.paragraph!==z.s.paragraph)continue;
        const target=topics(x),part=topics(y),other=topics(z);
        const retained=[...part].filter(t=>!other.has(t));
        const n=countShared(retained,target);
        const hits=countShared(y.grams,x.grams);
        const ratio=n/(retained.length||1);
        if(n<3||ratio<.55||countShared(target,other)<2||hits<2||hits/(y.grams.size||1)<.18)continue;
        const aHits=2*(n+countShared(target,other))/(target.size+new Set([...part,...other]).size);
        if(aHits<.50||best&&best.ratio>=ratio)continue;
        best={k,i,ratio};
      }
      if(best){
        used.add(best.i);
        out.push({type:mode,i:mode==='split'?best.i:j,j:mode==='split'?j:best.i,neighbor:best.k,similarity:best.ratio});
      }
    }
  }
  const reverse=new Map([...links].map(([j,x])=>[x.i,{i:j,exact:x.exact}]));
  find(a,b,links,'split');
  find(b,a,reverse,'merge');
  return out;
}
function compareDrafts(before,current,format='auto'){
  const original=typeof before==='string'?structure(before,format):before;
  const draft=typeof current==='string'?structure(current,format):current;
  const a=list(original),b=list(draft),linked=align(a,b);
  const seen=new Set([...linked.values()].map(x=>x.i));
  const related=secondary(a,b,linked);
  const moves=new Set();
  let last=-1;
  for(let j=0;j<b.length;j++)if(linked.has(j)){
    const idx=linked.get(j).i;
    if(idx<last)moves.add(j);
    last=Math.max(last,idx);
  }
  last=Infinity;
  for(let j=b.length-1;j>=0;j--)if(linked.has(j)){
    const idx=linked.get(j).i;
    if(idx>last)moves.add(j);
    last=Math.min(last,idx);
  }
  const events=[];
  for(const [j,x] of b.entries()){
    const pair=linked.get(j),prev=pair&&a[pair.i];
    const moved=moves.has(j);
    const type=!pair?'added':pair.exact?moved?'moved':'unchanged':'revised';
    if(type==='unchanged')continue;
    events.push({type,moved,sentence:j,oldId:pair?.i,old:prev?.s.text||'',start:x.s.start,end:x.s.end,
      paragraph:x.s.paragraph,similarity:pair?.ratio??(pair?1:0),method:pair?.method??(pair?.exact?'identical':pair?'word pairs':null),
      changes:prev?changed(prev.tokens,x.tokens):[{start:x.s.start,end:x.s.end}],
      checks:prev?sensitive(prev.s.text,x.s.text):[]});
  }
  for(const [i,x] of a.entries())if(!seen.has(i))events.push({type:'removed',oldId:i,old:x.s.text,checks:[],changes:[]});
  const counts=Object.fromEntries(['added','removed','moved','revised'].map(k=>[k,events.filter(e=>e.type===k).length]));
  const suggestions=related.map(({type,i,j,neighbor,similarity})=>({type,oldId:i,sentence:j,neighbor,similarity,
    old:a[i].s.text,start:b[j].s.start,end:b[j].s.end,
    related:type==='split'?{start:b[neighbor].s.start,end:b[neighbor].s.end}:null,
    before:type==='merge'?a[neighbor].s.text:null}));
  return {events,counts,suggestions,original:a.length,current:b.length,unchanged:b.length-counts.revised-counts.added-counts.moved};
}
module.exports={compareDrafts,sensitive,changed,parts,list,align,secondary};
