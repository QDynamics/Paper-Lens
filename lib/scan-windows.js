'use strict';

// Overlapping windows are candidates for a single visit. Never add the
// overlap to the coverage count, or concatenate prose across section breaks.
const {compact}=require('./structure');
const {windows}=require('./signals');
function candidates(doc,pieces=windows(doc)){
  const base=[],sliding=[];
  for(let i=0;i<pieces.length;){
    const start=i,b=pieces[i++];
    const valid=x=>x.eligible&&!x.unmatched&&!['abstract','caption'].includes(x.kind)&&['body','short'].includes(x.ref);
    if(!valid(b))continue;
    while(i<pieces.length&&valid(pieces[i])&&pieces[i].kind===b.kind&&pieces[i].section===b.section&&
      pieces[i].first===pieces[i-1].first+pieces[i-1].n)i++;
    const last=pieces[i-1],end=last.first+last.n;
    for(let j=start;j<i;j++){
      const {first,n,text,start:a,end:z}=pieces[j];
      base.push({first,n,text,start:a,end:z});
    }
    for(let first=b.first;first+120<=end;first=Math.min(first+60,end-120)){
      const start=doc.tokens[first].start;
      let stop=doc.tokens[first+119].end;
      while(stop<doc.masked.length&&/[.!?,”’"')\]]/.test(doc.masked[stop]))stop++;
      const text=compact(doc.masked.slice(start,stop));
      const chars=text.match(/\p{L}/gu)||[];
      if(chars.length&&(text.match(/[a-z]/gi)||[]).length>=.85*chars.length)
        sliding.push({first,n:120,text,start,end:stop});
      if(first+120===end)break;
    }
  }
  return {base,sliding};
}
module.exports={candidates};
