'use strict';
const {reference}=require('./signals');
const {summarizeGroup}=require('./aggregate');
const study=require('./references/intro-mean.json');

// Compare two references on the very same inputs, never rescan or select
// the more sensitive result. A figure reference is a third profile.
function compareSections(blocks,options={}){
  const {domain='physics',budget='p05'}=options;
  if(domain!=='physics'||options.rawOnly)return [];
  const sections=new Map();
  for(const b of blocks){
    if(!['introduction','body'].includes(b.kind))continue;
    if(!sections.has(b.section))sections.set(b.section,[]);
    sections.get(b.section).push(b);
  }
  const items=[];
  for(const [section,all] of sections){
    const rows=[],used=[];
    let body=0,intro=0,words=0;
    for(const b of all){
      if(b.unmatched||b.clipped||!b.check||b.check.budget!==budget||
          !['body','short'].includes(b.ref)||b.role?.startsWith('figure'))continue;
      const a=reference(b.raw,b.ref,b.engine,budget);
      const z=reference(b.raw,b.ref,b.engine,budget,b.ref==='short'?'introduction60':'introduction120');
      if(!a||!z?.role)continue;
      rows.push({id:b.id,raw:b.raw,words:b.n,body:a.threshold,introduction:z.threshold,
        bodyAbove:a.above,introAbove:z.above,changed:a.above!==z.above});
      words+=b.n;
      if(a.above)body+=b.n;
      if(z.above)intro+=b.n;
      used.push(b);
    }
    if(!words)continue;
    const r={section,active:all[0].kind,words,body,intro,skipped:all.length-used.length,
      changes:rows.filter(b=>b.changed).map(b=>b.id),rows};
    if(r.active==='introduction'){
      const g=summarizeGroup(used,'introduction',options);
      if(g.state==='experimental'){
        const gapPP=(g.fraction-g.threshold)*100;
        const swing=used.filter(b=>((g.aboveWords+(b.check.above?-b.n:b.n))/words>g.threshold)!==g.above).map(b=>b.id);
        r.coverage={threshold:g.threshold,above:g.above,gapPP,swing};
        const t=study.methods[g.method]?.[budget];
        if(Number.isFinite(t)&&all[0]===used[0]&&all.every(b=>!b.clipped&&!b.unmatched)&&
           used.every(b=>b.check.role?.startsWith('introduction'))){
          r.mean={method:g.method,score:g.mean,threshold:t,above:g.mean>t,study:study.study,
            calibration:study.calibration,independentOfHighlights:true};
        }
      }
    }
    items.push(r);
  }
  return items;
}
module.exports={compareSections};
