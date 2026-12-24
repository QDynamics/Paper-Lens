'use strict';

// A numerical disagreement is useful to show even when two passages may
// describe different measurements. Never replace a link or make a new claim.
const {words}=require('./pair-reading');
const {compare}=require('./quantities');
const span=x=>({start:x.start,end:x.end});
const pos=(x,y)=>x.start===y.start&&x.end===y.end;
const skip=/^(?:high|low|good|small|large|different|similar|one|two|three|obtain\w*|result\w*|reach\w*|demonstrat\w*|achiev\w*|respectively|report\w*|can|found|using|used|show\w*|our|also|new|present\w*|propos\w*|correspond\w*|higher|lower|enhanc\w*)$/i;
const hint={
  alternative:'Another quantity in one of these sentences matches the other reading. Check the assignment of values to objects.',
  limit:'A bound or approximate value may be compared with a rounded reading. Check the precision and the inequality.',
  scale:'The readings differ by at least a factor of ten and the two statements lack a close object match. Check the unit scale and what was measured.',
  label:'The nearby identifiers differ. Compare the sample, mode or device labels.',
  variant:'A qualifier on one side may refer to a modified sample, another configuration or a combined measurement.',
  companion:'Both statements contain other values that remain unmatched. Check whether they describe different sets of results.',
  list:'Several values occur close to the reading. Check which value describes the claimed measurement.',
  relation:'The two sentences share too little local information to establish that they describe the same measurement.'
};
function describe(s,q){
  const spans=words(s,q);
  const near=spans.filter(w=>w.type&&!skip.test(w.key)&&w.gap<=100)
    .sort((x,y)=>x.gap-y.gap||x.start-y.start);
  const terms=new Map();
  for(const w of near)if(!terms.has(w.key)&&terms.size<10)terms.set(w.key,w);
  const labels=near.filter(w=>w.gap<=34&&w.type==='identifier'&&!/^(?:fig|table|eq|ref)\d*$/i.test(w.key));
  const at=q.start-s.start;
  const left=s.text.slice(Math.max(0,at-38),at);
  const loose=/(?:\b(?:above|below|over|beyond|between|about|almost|roughly|approximately|around|up to|at most|at least|order of|as (?:high|low|small) as)\s*|[~≈≤≥∼]|\\(?:sim|approx)\s*)[$\s]*$/i.test(left);
  const numbers=s.quantities||[];
  const variant=[...s.text.matchAll(/\b(?:un[- ]?doped|non[- ]?doped|co[- ]?doped|doped|untreated|unmodified|modified|redesigned|improved|uncoated|coated|unstrained|strained|fabricated|pristine|bare|in series|in parallel|combined)\b/gi)]
    .filter(m=>Math.abs(m.index-at)<=100&&!/[;]|,\s+(?:whereas|which|but|and)\b/i.test(s.text.slice(Math.min(m.index,at),Math.max(m.index,at))))
    .sort((a,b)=>Math.abs(a.index-at)-Math.abs(b.index-at))[0];
  const feature=variant&&{name:variant[0].toLowerCase(),start:s.start+variant.index,end:s.start+variant.index+variant[0].length};
  return {terms,labels,loose,feature,other:numbers.filter(x=>!pos(x,q)),number:numbers.find(x=>pos(x,q)),size:spans.length};
}
function testPair(a,q,b,r){
  const x=describe(a,q),y=describe(b,r);
  const same=[];
  for(const [key,w] of x.terms)if(y.terms.has(key))same.push([w,y.terms.get(key)]);
  const links=same.sort(([u,v],[w,z])=>u.gap+v.gap-w.gap-z.gap).slice(0,3)
    .map(([u,v])=>({abstract:span(u),body:span(v)}));
  const marker=(code,at=[])=>({code,explanation:hint[code],locations:at.map(span),shared:links});
  const u=x.number,v=y.number;
  if(!u||!v)return marker('relation');
  const wide=Math.max(x.size,y.size)>13;
  if(wide&&x.feature?.name!==y.feature?.name)
    return marker('variant',[x.feature,y.feature].filter(Boolean));
  if(wide&&compare(u,v)===0&&(x.loose||y.loose))return marker('limit',[x.loose?q:r]);
  // "Device B" can disambiguate a list in which Device A happens to
  // have the value claimed in the abstract for Device B.
  const tag=x.labels.some(c=>y.labels.some(w=>w.key===c.key&&(/\d/.test(w.key)||w.key.length===1)));
  if(tag)return null;
  const other=(side,target)=>side.other.find(z=>compare(z,target)===0);
  const alternative=compare(u,v)!==0&&(other(x,v)||other(y,u));
  if(alternative)return marker('alternative',[alternative]);
  if(x.labels.length&&y.labels.length&&!x.labels.some(c=>y.labels.some(w=>w.key===c.key)))
    return marker('label',[x.labels[0],y.labels[0]]);
  const near=same.filter(([p,z])=>p.gap<=65&&z.gap<=65);
  const named=near.some(([p])=>p.type==='object')&&near.some(([p])=>p.type==='quantity');
  const strong=near.length>=3||near.length>=2&&same.length>=4||named&&!x.loose&&!y.loose;
  if((x.loose||y.loose)&&wide&&!strong)return marker('limit',[x.loose?q:r]);
  const scale=[Math.abs(u.value*u.factor),Math.abs(v.value*v.factor)];
  if(u.dim===v.dim&&Math.min(...scale)>0&&Math.max(...scale)>=10*Math.min(...scale)&&
    wide&&!strong)return marker('scale');
  const multi=(side,z)=>side.other.find(w=>w.dim===z.dim&&Math.abs(w.start-z.start)<115);
  const adjacent=multi(x,u)||multi(y,v);
  if(wide){
    if(x.other.filter(p=>p.dim===u.dim).length>=2&&!y.other.some(p=>p.dim===v.dim)||
       y.other.filter(p=>p.dim===v.dim).length>=2&&!x.other.some(p=>p.dim===u.dim))
      return marker('list',[adjacent].filter(Boolean));
    for(const p of x.other){
      if(!p.unit||Math.abs(p.start-q.start)>=100||y.other.some(z=>compare(p,z)===0))continue;
      const second=y.other.find(z=>p.dim===z.dim&&Math.abs(z.start-r.start)<100&&
        !x.other.some(m=>compare(z,m)===0));
      if(second)return marker('companion',[p,second]);
    }
  }
  if(adjacent&&!strong&&wide)return marker('list',[adjacent]);
  const commonName=near.some(([a])=>['quantity','identifier','object'].includes(a.type));
  if(!near.length||wide&&(!commonName&&near.length<3||near.length<2))
    return marker('relation',links.flatMap(z=>[z.abstract,z.body]).slice(0,2));
  return null;
}
function reviseObservations(doc,checks){
  let index;
  const findings=checks.findings.map(f=>{
    if(f.rule!=='abstract-value'||f.status!=='conflict')return f;
    const location=f.evidence.find(z=>z.label==='Body statement');
    const q=f.evidence.find(z=>z.label==='Body quantity');
    if(!location||!q)return f;
    index??=new Map(doc.sentences.map(s=>[s.start,s]));
    const a=doc.sentences[f.sentence],b=index.get(location.start);
    if(!b||!a||b.end!==location.end)return f;
    const review=testPair(a,f.anchor,b,q);
    if(!review)return f;
    const {code,locations,explanation,shared}=review;
    const contextReview={before:f.status,code,shared};
    const bookmarks=locations.map(u=>({...u,label:'Compare context · '+code}));
    return {...f,status:'insufficient',title:'Check that the readings describe the same observation',
      why:explanation,action:'Open both statements. Compare the quantity, sample, condition and statistic before resolving the numerical difference.',
      contextReview,evidence:[...f.evidence,...bookmarks]};
  });
  return {...checks,findings};
}
module.exports={testPair,reviseObservations};
