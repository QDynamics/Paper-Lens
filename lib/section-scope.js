'use strict';
// The frozen tokenizer drops headings with no prose of their own. Walk
// the original heading list before scoring. Never create an empty window.
function sectionScope(doc){
  const active=[];
  const positions=new Map(doc.sections.filter(x=>x.heading.end>x.heading.start).map(s=>[s.heading.start,s]));
  for(const h of doc.headings){
    const src=doc.visible.slice(h.start,h.end).trimStart();
    const md=src.match(/^#{1,6}(?=[ \t])/);
    const tex=src.match(/^\\((?:sub)*)section\b/);
    const level=md?md[0].length:tex?2+tex[1].length/3:/^\\chapter\b/.test(src)?1:2;
    while(active.length&&active.at(-1).level>=level)active.pop();
    const parent=active.at(-1);
    const proof=!!parent?.proof||/^(?:proofs?|mathematical proofs?)\b/i.test(h.title)&&
      !/^(?:mathematical )?proofs?[-\s]+of[-\s]+(?:principle|concept)\b/i.test(h.title);
    const kind=h.kind==='body'&&parent&&h.sub?parent.kind:h.kind;
    const s=positions.get(h.start);
    if(s){
      if(proof)s.proof=true;
      if(h.sub&&parent&&!parent.section){
        s.parentHeading={start:parent.start,end:parent.end};
        if(s.kind==='body'&&kind!=='body'){
          s.kind=kind;
          for(const p of s.paragraphs.map(i=>doc.paragraphs[i])){
            if(p.kind!=='body')continue;
            p.kind=kind;
            for(const j of p.sentences)doc.sentences[j].kind=kind;
          }
        }
      }
    }
    active.push({level,proof,kind,section:s,start:h.start,end:h.end});
  }
  return doc;
}
module.exports={sectionScope};
