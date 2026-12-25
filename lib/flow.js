'use strict';
const {compact,overlaps}=require('./structure');
const {contrast}=require('./contrast');
const stats=require('./body-statistics.json');
const {joinDecorations}=require('./typesetting');

// Review cues, not labels. Keep anchors on visible, offset-preserving prose.
const patterns=[
  ['Motivation',/\b(?:need(?:s|ed)?|requires?|essential|can fail|challenge|limited by|bottleneck|difficult|must)\b/i],
  ['Open question',/\b(?:unclear|remains? (?:unknown|open|unresolved)|unexplained|cannot|fails? to|not yet|little is known|whether)\b/i],
  ['Example',/\b(?:consider|suppose|for example|for instance|as an example)\b/i],
  ['Mechanism',/\b(?:because|arises? from|results? from|due to|induces?|mediates?|cancels?|commutes?|reverses?|accumulat(?:es?|ion)|depends? on|leads? to|driven by)\b/i],
  ['Contribution',/\b(?:here\s+we|we\s+(?:propose|introduce|present|identify|derive|isolate|develop|demonstrate|report|establish|show)|our\s+(?:method|approach|model|results?|work))\b/i],
  ['Comparison',/\b(?:relative to|compared (?:with|to)|baseline|in contrast|whereas|control group|outperforms?)\b/i]
];
const labels=new Set(['Question','Gap','Method','Result','Contribution','Quantitative result','Interpretation','Limitation','Mechanism','Prior work','Observation']);
const stop=new Set('these those their which where while hence since using without within whether through other first after before would could shows study shown figure results between about above below because there however across under method found quantum general different similar'.split(' '));
function keywords(text,start){
  const out=new Map();
  for(const m of text.matchAll(/\b[A-Za-z][a-zA-Z-]{4,}\b/g)){
    const w=m[0].toLowerCase();
    if(!stop.has(w)&&!out.has(w))out.set(w,{start:start+m.index,end:start+m.index+w.length});
  }
  return out;
}
function outline(doc,p,masked){
  const cues=new Map();
  for(const id of p.sentences){
    const s=doc.sentences[id],v=masked.slice(s.start,s.end);
    for(const [label,re] of patterns){
      const m=v.match(re);
      if(m&&!cues.has(label))cues.set(label,{label,sentence:id,start:s.start+m.index,end:s.start+m.index+m[0].length});
    }
    if(s.citations.length&&!cues.has('Prior work')){
      const {start,end}=s.citations[0];
      cues.set('Prior work',{label:'Prior work',sentence:id,start,end});
    }
    for(const label of s.roles||[])if(labels.has(label)&&!cues.has(label))
      cues.set(label,{label,sentence:id,start:s.start,end:s.end});
  }
  return [...cues.values()].sort((a,b)=>a.start-b.start);
}
function question(prev,current){
  const before=new Set(prev.cues.map(c=>c.label)),now=new Set(current.cues.map(c=>c.label));
  if(before.has('Prior work')&&!now.has('Prior work'))
    return 'Which limitation of the cited work motivates this step?';
  if(now.has('Contribution')&&before.has('Mechanism'))
    return 'Which prediction of the mechanism does the proposed method test?';
  if(before.has('Example')&&now.has('Mechanism'))
    return 'What assumption lets the example support the general explanation?';
  if(now.has('Comparison')||now.has('Result'))
    return 'Does the comparison keep the observable, baseline and conditions fixed?';
  if(now.has('Method'))return 'Which question does this choice of method address?';
  return 'What premise or quantity carries over to the next paragraph?';
}
function buildFlow(doc,source,blocks){
  const rows=[],paragraphs=[],links=[],masked=doc.masked;
  const excluded=new Set();
  for(const b of blocks)if(b.unmatched==='proof'||!b.eligible)
    for(let i=b.paragraph;i<=doc.sentences[b.to].paragraph;i++)excluded.add(i);
  function group(kind,first,last){
    const a=doc.sentences[first],b=doc.sentences[last],start=a.start,end=b.end;
    const n=b.first+b.n-a.first,v=masked.slice(start,end);
    const text=(doc.layout?.decorations&&joinDecorations(v,source,start))||compact(v);
    const alpha=text.match(/\p{L}/gu)?.length||0;
    const reason=n<30?'short':n>360||text.length>12000?'long':
      !alpha||(text.match(/[A-Za-z]/g)||[]).length<.85*alpha?'language':null;
    const id=rows.length;
    rows.push({id,kind,first,last,start,end,n,paragraph:a.paragraph,toParagraph:b.paragraph,
      reason,text:reason?null:text,quick:reason?null:contrast(text,stats[n<90?'60':'120'])});
    return id;
  }
  let prev=null,lastWords;
  for(const p of doc.paragraphs){
    if(!['abstract','body','introduction','results','discussion','figure'].includes(p.kind)||doc.sections[p.section].proof||excluded.has(p.id)){
      prev=null;continue;
    }
    const ids=p.sentences,from=ids[0],to=ids.at(-1);
    const entry={paragraph:p.id,section:p.section,kind:p.kind,start:p.start,end:p.end,
      cues:outline(doc,p,masked),whole:group('paragraph',from,to),groups:[],
      formulae:overlaps(doc.equations,p.start,p.end).map(({start,end})=>({start,end}))};
    paragraphs.push(entry);
    // Non-overlapping sentence groups. Never cut a sentence to hit the target.
    if(p.n>120&&ids.length>1){
      let anchor=from,total=0,remaining=p.n;
      for(const id of ids){
        const n=doc.sentences[id].n;
        if((total>=60&&total+n>120&&remaining>=30)||(total&&n>120)||total>120){
          entry.groups.push(group('sentences',anchor,id-1));anchor=id;total=0;
        }
        total+=n;remaining-=n;
      }
      if(anchor!==from)entry.groups.push(group('sentences',anchor,to));
    }
    const words=keywords(masked.slice(p.start,p.end),p.start);
    if(prev&&prev.section===p.section&&prev.kind===p.kind){
      const shared=[];
      for(const [key,left] of lastWords)if(words.has(key)){
        shared.push({left,right:words.get(key)});
        if(shared.length===3)break;
      }
      const left=doc.paragraphs[prev.paragraph].sentences;
      // Keep text on both sides. Do not rescore hidden intervening markup.
      const i=left[Math.max(0,left.length-2)],j=ids[Math.min(1,ids.length-1)];
      links.push({from:prev.paragraph,to:p.id,shared,question:question(prev,entry),row:group('bridge',i,j)});
    }
    prev=entry;lastWords=words;
  }
  return {paragraphs,links,rows};
}
function flowReport(flow,extra,position){
  if(!flow)return;
  const locate=({start,end,...rest})=>({...rest,...position({start,end})});
  return {scope:'Context scores have no cutoffs. Editorial cues and shared terms do not establish logic or authorship.',
    paragraphs:flow.paragraphs.map(p=>({...locate(p),cues:p.cues.map(locate),formulae:p.formulae.map(position)})),
    links:flow.links.map(l=>({...l,shared:l.shared.map(s=>({left:position(s.left),right:position(s.right)}))})),
    rows:flow.rows.map(({text,...r})=>({...locate(r),local:extra?.flow?.[r.id]}))};
}
module.exports={buildFlow,flowReport};
