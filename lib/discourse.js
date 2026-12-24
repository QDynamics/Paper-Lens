'use strict';
// Counts of sentence functions in one published corpus. The comparison is
// descriptive. No expected order, authorship judgement or editing rule.
const names=['Background','Objective','Method','Result','Other'];
const cueRoles=['Question','Prior work','Gap','Method','Result','Contribution','Quantitative result','Interpretation','Limitation'];
const idx=xs=>xs.reduce((a,x,i)=>x>xs[a]?i:a,0);
const zeros=()=>names.map(()=>0);
const plus=(a,b)=>a.map((x,i)=>x+b[i]);
const weighted=(a,k)=>a.map(x=>k*x);
const useful=(key,token)=>key.length<=44&&token.end>token.start;
function extract(text,offset,roles,i,n){
  const words=[];
  for(const m of text.matchAll(/[a-zA-Z]+(?:'[a-zA-Z]+)?|\d+(?:\.\d+)?/g)){
    const key=/^\d/.test(m[0])?'#':m[0].toLowerCase();
    words.push({start:offset+m.index,end:offset+m.index+m[0].length,key});
  }
  const features=new Map();
  function add(key,token){
    if(useful(key,token)&&!features.has(key))features.set(key,{start:token.start,end:token.end});
  }
  for(const [j,w] of words.entries()){
    add(w.key,w);
    if(j<2)add('^'+w.key,w);
    const v=words[j-1];
    if(v&&w.start-v.end<=3)add(v.key+' '+w.key,{start:v.start,end:w.end});
  }
  const manual=cueRoles.filter(x=>roles.includes(x));
  const first=i===0,last=i===n-1;
  const pos=first?'start':last?'end':String(Math.min(4,Math.floor(5*(i+.5)/n)));
  const rule=manual.includes('Result')||manual.includes('Quantitative result')?3:
    manual.includes('Question')?1:manual.includes('Method')?2:manual.includes('Prior work')||manual.includes('Gap')?0:4;
  return {features,manual,pos,rule};
}
function ratio(counts,base,mass=10){
  if(!counts)return zeros();
  const n=counts.reduce((s,t)=>s+t,0);
  return counts.map((c,i)=>Math.log((c+mass*base[i])/((n+mass)*base[i])));
}
function profile(stats){
  const sum=stats.count.reduce((a,b)=>a+b);
  const p=stats.count.map(v=>v/sum);
  const factors=new Map(Object.entries(stats.words).map(([key,freq])=>{
    const x=ratio(freq,p,24);
    return [key,{x,range:Math.max(...x)-Math.min(...x)}];
  }));
  return {stats,p,bias:p.map(Math.log),factors,edges:stats.edges.map(z=>ratio(z,p,24))};
}
function cues(v,ref){
  const {stats,p,bias,factors}=ref;
  const lexical=[];
  for(const [key,target] of v.features){
    const f=factors.get(key);
    if(f)lexical.push({...f,target});
  }
  lexical.sort((a,b)=>b.range-a.range);
  // A phrase and both of its words should not vote three times.
  const active=[];
  for(const f of lexical){
    if(active.some(x=>x.target.start<f.target.end&&x.target.end>f.target.start))continue;
    active.push(f);
    if(active.length===8)break;
  }
  const phrase=active.reduce((xs,t)=>plus(xs,t.x),zeros());
  const manual=v.manual.reduce((xs,key)=>plus(xs,ratio(stats.cues[key],p,16)),zeros());
  const pos=ratio(stats.positions[v.pos],p,5);
  const combined=ratio(stats.bins[v.pos+'-'+v.rule],p,5);
  const position=idx(plus(pos,bias));
  return {active,phrase,manual,pos,position,rule:v.rule,
    fallback:v.rule===4?position:v.rule,grouped:idx(plus(bias,combined))};
}
function localScores(x,rule,ref){
  const offset=weighted(ref.bias,rule.prior);
  const position=weighted(x.pos,rule.position);
  const manual=weighted(x.manual,rule.tags);
  const token=weighted(x.phrase,rule.words);
  return {offset,position,manual,token,scores:plus(plus(offset,position),plus(manual,token))};
}
// Max-sum comparison over all role sequences. For a given sentence, explicitly
// compare the best sequence through each of the five possible roles.
function decode(rows,rule,ref){
  if(!rows.length)return [];
  const q=rows.map(x=>localScores(x,rule,ref));
  const edge=ref.edges.map(v=>weighted(v,rule.context));
  const n=q.length,fwd=[zeros()],back=[];
  back[n-1]=zeros();
  for(let i=1;i<n;i++){
    const last=plus(fwd[i-1],q[i-1].scores);
    fwd[i]=last.map((_,j)=>Math.max(...last.map((x,k)=>x+edge[k][j])));
  }
  for(let i=n-2;i>=0;i--){
    const next=plus(back[i+1],q[i+1].scores);
    back[i]=next.map((_,j)=>Math.max(...next.map((x,k)=>x+edge[j][k])));
  }
  const path=[];
  for(let i=n-1;i>=0;i--){
    const v=plus(fwd[i],q[i].scores);
    path[i]=idx(i+1===n?v:v.map((x,k)=>x+edge[k][path[i+1]]));
  }
  return rows.map((x,i)=>{
    const local=q[i],winner=path[i],context=plus(fwd[i],back[i]);
    const values=plus(context,local.scores);
    const alt=idx(values.map((v,j)=>j===winner?-Infinity:v));
    const diff=a=>a[winner]-a[alt];
    const span=x.active.slice().sort((a,b)=>diff(b.x)-diff(a.x))[0];
    const clue=span&&rule.words*diff(span.x)>.12?span.target:null;
    const basis={prior:diff(local.offset),position:diff(local.position),tags:diff(local.manual),
      wording:diff(local.token),neighbours:diff(context)};
    return {choice:winner,other:alt,margin:Math.max(0,diff(values)),clue,basis};
  });
}
module.exports={names,extract,profile,cues,decode};
