'use strict';
const {index,links}=require('./figure-spans');
const bounds=v=>({start:v.start,end:v.end});
function panelIndex(doc){
  if(!doc.refs.length)return [];
  const entries=[],seen=new Set();
  // Keep number lists and explicit panel text. An ordinary neighboring
  // sentence never inherits a figure. A second sentence that names a panel
  // must show where the possible number came from.
  const rows=index(doc);
  for(const g of links(rows,'guarded')){
    if(g.distance&&!g.local)continue;
    const s=doc.sentences[g.sentence];
    const origin=doc.sentences[g.anchor];
    const alongside=n=>{
      const v=doc.sentences[g.sentence+n];
      if(v&&v.paragraph===g.paragraph)return {sentence:v.id,...bounds(v)};
    };
    for(const r of g.refs){
      const preceding=doc.visible.slice(Math.max(origin.start,r.at.start-40),r.at.start);
      const supplement=/\b(?:supplementary|supporting|extended data|supplemental)\s*$/i.test(preceding);
      const group=(supplement?'supplement:':'main:')+r.number+':'+r.panel;
      const id=[s.id,group,r.at.start].join('/');
      if(seen.has(id))continue;
      seen.add(id);
      const at=g.local||r.at;
      const source=doc.visible.slice(r.at.start,r.at.end);
      const doubtful=!!g.local||r.origin==='range'||/\b(?:ref|cref|autoref)\*?\{/i.test(source);
      const caption=!supplement&&!g.local?r.caption:undefined;
      entries.push({group,supplement,number:r.number,panel:r.panel,origin:r.origin,check:doubtful,
        ...bounds(s),sentence:s.id,paragraph:s.paragraph,section:s.section,reference:bounds(at),
        numberSource:g.local?bounds(r.at):undefined,caption,
        before:alongside(-1),after:alongside(1)});
    }
  }
  return entries;
}
// Reconcile navigation on cards which already declined a comparison.
// No numerical or evidential conclusion is upgraded by finding a caption.
function attachCaptions(doc,findings,entries){
  const at=new Map();
  for(const x of entries){
    if(x.numberSource||!x.panel||x.supplement)continue;
    if(!at.has(x.reference.start))at.set(x.reference.start,[]);
    at.get(x.reference.start).push(x);
  }
  for(const f of findings){
    if(f.rule!=='figure-link'||f.status!=='insufficient'||f.scope!=='Reference only')continue;
    const items=at.get(f.anchor.start);
    if(!items||items[0].sentence!==f.sentence)continue;
    const first=items[0];
    const heading=r=>'Fig. '+r.number+'('+r.panel+')';
    const exact=items.filter(r=>r.caption);
    const distinct=doc.figures.filter(v=>v.kind==='figure'&&v.number===first.number);
    if(distinct.length===1&&!exact.length&&items.length===1){
      if(distinct[0].captions.every(c=>c.panel&&c.panel!==first.panel))f.evidence=[];
      continue;
    }
    if(items.length===1&&(!exact.length||distinct.length<2))continue;
    f.anchor={...f.anchor,...first.reference};
    f.evidence=exact.map(x=>({...x.caption,label:'Caption '+heading(x)}));
    f.title=items.length===1?'Check '+heading(first):'Check the panels separately';
    f.scope=exact.length?'Caption location only':'Reference only';
    f.why=items.length===1?'The panel has a matching caption, but the figure number occurs more than once.':
      'Several panels share this reference. '+exact.length+' of '+items.length+' have separate matching captions.';
    f.action='Read the matching panel and check its series, units and interval before comparing values.';
  }
}
function panelReport(entries,position){
  const move=p=>p&&position(p);
  const neighbour=p=>p&&{sentence:p.sentence,...position(p)};
  return {scope:'References for manual reading. A panel name may borrow its number from an earlier sentence. Adjacent sentences are navigation only. No visual or numerical verification.',
    entries:(entries||[]).map(r=>({...r,...position(r),reference:move(r.reference),numberSource:move(r.numberSource),
      before:neighbour(r.before),after:neighbour(r.after),caption:move(r.caption)}))};
}
module.exports={panelIndex,panelReport,attachCaptions};
