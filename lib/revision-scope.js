'use strict';

// This is the context affected by a textual revision. A retained term can
// sit within a rewritten statement. No authorship status is assigned here.
function revisionScope(doc,revisions){
  if(!revisions)return null;
  const items=[];
  let changed=0,review=0,unaligned=0;
  for(const e of revisions.events){
    if(e.type!=='added'&&e.type!=='revised')continue;
    const s=doc.sentences[e.sentence];
    if(!s||s.start!==e.start||s.end!==e.end)throw Error('Stale draft changes');
    if(!s.n)continue;
    let marked=0,at=0;
    for(let i=s.first;i<s.first+s.n;i++){
      const t=doc.tokens[i];
      while(at<e.changes.length&&e.changes[at].end<=t.start)at++;
      if(e.changes[at]?.start<t.end)marked++;
    }
    if(e.type==='added')unaligned+=s.n;
    changed+=marked;
    review+=s.n;
    items.push({start:s.start,end:s.end,sentence:s.id,section:s.section,paragraph:s.paragraph,
      words:s.n,marked,paired:e.type==='revised',moved:e.moved});
  }
  return {items,changed,review,unaligned,words:doc.tokens.length};
}
module.exports={revisionScope};
