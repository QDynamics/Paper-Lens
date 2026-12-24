'use strict';
// A single predefined statistic for drafts based on notes in one writing session.
// A non-function word is only a boundary token. Its spelling is never retained.
const groups={
  definite:'the', indefinite:'a an', pointing:'this these those', reference:'it its itself',
  authors:'we us our ours ourselves i me my mine myself', other:'you your yours they them their theirs themselves he his she her hers',
  linking:'is are was were be being been am', auxiliary:'do does did has have had having',
  modal:'can could shall should will would may might must ought', negation:'no not neither nor never without',
  addition:'and both also either or', contrast:'but yet although though whereas while despite however',
  dependent:'if unless since as when whenever because once until whether', relative:'which who whom whose where that what how why',
  of:'of', to:'to', location:'in on at inside outside into onto within throughout between among near along around across',
  relation:'for from with by via against under through upon per beyond about out', ordering:'before after during then now still already above below over',
  quantity:'any all each every some many much few several most only another such same more less than other enough',
  expletive:'there here', result:'so thus hence therefore thereby consequently instead'
};
const grammar=new Map();
for(const [key,list] of Object.entries(groups)){
  for(const word of list.split(' '))if(!grammar.has(word))grammar.set(word,key);
}
const roles=['abstract','introduction','figure'];
const floor=.50,limit=4;
function frequencies(view){
  const counters=new Map();
  function hit(k){counters.set(k,(counters.get(k)||0)+1);}
  let previous=null,n=0;
  for(const token of view.matchAll(/[\p{L}\p{N}_]+(?:['’‐‑-][\p{L}\p{N}_]+)*/gu)){
    const word=token[0];
    // Suppress symbols, alphanumerics and common transcription artefacts.
    if(/[^\x00-\x7f]|[\d_]/.test(word)||/^[A-Z]{2,}$/.test(word)||/^[B-HJ-Zb-hj-z]$/.test(word)){
      previous=null;continue;
    }
    const key=word.toLowerCase(),kind=grammar.get(key)||'_';
    n++;
    if(kind!=='_'){hit('t/'+key);hit('g/'+kind);}
    if(previous)hit('p/'+previous+'/'+kind);
    previous=kind;
  }
  if(!n)throw Error('No usable words');
  return new Map(Array.from(counters,([k,v])=>[k,100*v/n]));
}
function mean(a){return a.reduce((x,y)=>x+y,0)/a.length;}
function variance(a,m){return mean(a.map(x=>(x-m)**2));}
function normalize(sample,entry){
  return Math.max(-limit,Math.min(limit,((sample.get(entry.key)||0)-entry.center)/entry.scale));
}
function fit(data){
  const standards={},diffs=new Map();
  const coverage=new Map();
  for(const role of roles){
    const controls=data[role].early.map(frequencies);
    const pairs=data[role].pairs.map(([x,y])=>[frequencies(x),frequencies(y)]);
    if(controls.length<500||pairs.length!==40)throw Error('Incomplete development set');
    const entries=standards[role]=[];
    for(const key of Array.from(new Set(controls.flatMap(s=>[...s.keys()]))).sort()){
      const a=controls.map(s=>s.get(key)||0);
      const center=mean(a),scale=Math.sqrt(variance(a,center)+floor**2);
      const e={key,center,scale};
      entries.push(e);
      if(!diffs.has(key))diffs.set(key,[]);
      diffs.get(key).push(...pairs.map(([x,y])=>normalize(y,e)-normalize(x,e)));
      coverage.set(key,(coverage.get(key)||0)+a.filter(x=>x>0).length);
    }
  }
  // Pooled pairing with variance shrinkage, sparse transitions downweighted.
  const weights={};
  for(const [key,d] of diffs){
    if(d.length!==120)continue;
    const mu=mean(d),seen=coverage.get(key);
    const family={t:1,g:1,p:.5}[key[0]];
    weights[key]=family*seen/(seen+40)*mu/(2+variance(d,mu));
  }
  const norm=Math.sqrt(Object.values(weights).reduce((s,x)=>s+x*x,0));
  if(!norm)throw Error('Empty direction');
  for(const role of roles){
    standards[role]=standards[role].filter(e=>weights[e.key]).map(e=>({...e,weight:weights[e.key]/norm}));
  }
  return standards;
}
function similarity(view,role,spec,explain=false){
  const features=frequencies(view);
  let raw=0;
  const terms=[];
  for(const e of spec[role]){
    const part=e.weight*normalize(features,e);
    raw+=part;
    if(explain)terms.push({key:e.key,rate:features.get(e.key)||0,center:e.center,part});
  }
  return {raw,terms};
}
module.exports={fit,similarity,frequencies,roles};
