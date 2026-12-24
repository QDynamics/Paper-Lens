'use strict';
const reference=require('./triple-reference');
const {wordPattern,structure}=require('./structure');
const {windows}=require('./signals');

// Mirror the frozen feature extractor. Preserve UTF-16 source coordinates
// through masking, including a pair separated by a citation or an equation.
const blank=m=>' '.repeat(m.length);
const functionStart=new Set('a the an there here these those this that our we i he they it in to as if where because when while unlike therefore whereas for by with from no one another such is are although however both before after without since then first thus yet hence using given each more despite only all most some many at on among across rather than under also finally instead now'.split(' '));
function lexical(view){
  const keep=new Map();
  let prev=null,n=0;
  for(const m of view.matchAll(wordPattern)){
    const v=m[0],key=v.toLowerCase();
    const valid=/^[A-Za-z]{1,19}$/.test(v)&&(!/[A-Z]/.test(v)||functionStart.has(key)&&!/[A-Z]/.test(v.slice(1)));
    if(!valid||v.length===1&&key!=='a'&&key!=='i'){prev=null;continue;}
    const start=m.index,end=start+v.length;
    n++;
    if(!keep.has(key))keep.set(key,{start,end});
    if(prev&&/^\s+$/.test(view.slice(prev.end,start))){
      const phrase=prev.key+' '+key;
      if(!keep.has(phrase))keep.set(phrase,{start:prev.start,end,split:[prev.end,start]});
    }
    prev={key,start,end};
  }
  return {keep,n};
}
function passage(text){
  // Remove recognisable link and citation fragments rather than awarding
  // positive or negative points for a bibliography conversion.
  return text.replace(/\b(?:https?:\/\/|www\.)[^\s]+/gi,blank)
    .replace(/\b\S+@\S+\.\S+\b/g,blank)
    .replace(/\b[eE]t\s+al\.?(?=\W|$)/g,blank)
    .replace(/\b(?:figs?|eqs?|refs?)\.\s*\d+/gi,blank);
}

const clip=x=>Math.max(-4,Math.min(4,x));
function measure(text,offset=0,position=x=>x,details=true){
  const {keep,n}=lexical(passage(text));
  const incidence=10/Math.sqrt(Math.max(25,n));
  const terms=[];
  let score=0,baseline=0;
  for(const [key,mean,scale,weight] of reference.terms){
    const hit=keep.get(key);
    const neutral=clip(-mean/scale)*weight;
    const value=hit?clip((incidence-mean)/scale)*weight:neutral;
    score+=value;baseline+=neutral;
    if(hit&&details&&value!==neutral){
      const {start,end,split}=hit;
      const point=(a,b)=>position({start:offset+a,end:offset+b});
      const pieces=split?[point(start,split[0]),point(split[1],end)]:[point(start,end)];
      terms.push({key,pieces,effect:value-neutral});
    }
  }
  terms.sort((a,b)=>Math.abs(b.effect)-Math.abs(a.effect)||a.pieces[0].start-b.pieces[0].start);
  return {score,baseline,eligibleWords:n,matches:terms.length,terms:terms.slice(0,5)};
}
function inspectThree(source,result,options={},position=x=>({start:x.start,end:x.end})){
  const first=options.three;
  if(first==null||first===0)return null;
  const skip=(reason,at)=>({first,reason,...(at?{at}:{}),available:false});
  if(!Number.isSafeInteger(first)||first<1)return skip('Use a paragraph number starting at 1.');
  if(options.rawOnly||result.standalone)return skip('Prose comparisons are off.');
  const doc=result.doc;
  const ps=doc.paragraphs.slice(first-1,first+2);
  if(ps.length!==3)return skip('Choose a starting paragraph with two more paragraphs after it.');
  if(ps.some(p=>p.section!==ps[0].section))return skip('Choose three consecutive paragraphs within one section.');
  const budget=options.budget==='p01'?'p01':'p05';
  const sample=reference.budgets[budget];
  const rows=[];
  for(const p of ps){
    const at=p.id+1;
    if(['abstract','caption','figure-summary'].includes(p.kind)||doc.sections[p.section].proof||
        result.blocks?.some(b=>b.unmatched&&p.start<b.end&&p.end>b.start))
      return skip('This comparison excludes abstracts, captions, proofs and unmatched passages.',at);
    if(p.n<45||p.n>360)return skip('Choose body paragraphs with 45–360 words each.',at);
    if(p.end-p.start>50000)return skip('This paragraph has more than 50,000 source characters.',at);
    const t=structure(source.slice(p.start,p.end),doc.tex?'latex':'plain','auto');
    if(t.sections.length!==1||t.sections[0].heading?.end||t.paragraphs.length!==1||t.tokens.length!==p.n||t.paragraphs[0].n!==p.n)
      return skip('The paragraph boundaries changed when parsed separately. Check the markup.',at);
    const blocks=windows(t);
    if(!blocks.length||blocks.some(x=>!x.eligible||x.unmatched||!['body','short'].includes(x.ref))||
       blocks.reduce((a,x)=>a+x.n,0)!==p.n)return skip('An English body-prose reference is unavailable here.',at);
    const r=t.paragraphs[0];
    const z=measure(t.masked.slice(r.start,r.end),p.start+r.start,position);
    rows.push({number:at,location:position(p),words:p.n,...z,marked:z.score>sample.cut});
  }
  const peak=Math.max(...rows.map(x=>x.score));
  const less=reference.peaks.filter(v=>v<peak).length;
  return {first,available:true,method:'conference-words-v1',study:reference.study,budget,sample,
    peak,less,referenceCount:reference.peaks.length,repeated:reference.repeated,rows,
    limits:'One three-paragraph group per computer science paper. Review word use in context. A word’s effect is the score change from activating that feature at fixed length. The highest score is compared with original groups. Repeated searches inflate false alarms. Independent physical-science recall remains unknown.'};
}
module.exports={inspectThree,measure};
