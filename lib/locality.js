'use strict';
const reference=require('./mixed-reference.json');

// Separate descriptive view for Desklib. Compare a window to an original-
// window cutoff, even if it has neighbors. Never count their words twice.
function locality(blocks,budget='p05'){
  if(!['p05','p01'].includes(budget))throw Error('Unknown location budget.');
  if(!blocks.some(b=>b.engine==='desklib'))return null;
  const keep=blocks.filter(b=>b.engine==='desklib'&&b.ref==='body'&&b.n>=90&&b.n<=149&&
    b.eligible&&!b.unmatched&&!b.clipped&&Number.isFinite(b.raw));
  const size=keep.length,total=keep.reduce((n,b)=>n+b.n,0);
  const common={engine:'desklib',budget,size,total,minimum:5};
  if(size<5)return {...common,state:'too-short',rows:[],aboveWords:null};
  const cutoff=reference.cutoffs.local[budget],single=reference.cutoffs.single[budget];
  const rows=keep.map((b,i)=>{
    const peers=[keep[i-1],keep[i+1]].filter(q=>q&&Math.abs(q.id-b.id)===1&&q.section===b.section&&q.kind===b.kind);
    const raw=(2*b.raw+peers.reduce((n,p)=>n+p.raw,0))/(2+peers.length);
    return {id:b.id,n:b.n,neighbors:peers.map(p=>p.id),raw,above:raw>cutoff,solo:b.raw>single,near:Math.abs(raw-cutoff)<.1};
  });
  const hits=rows.filter(x=>x.above),aboveWords=hits.reduce((s,x)=>s+x.n,0);
  return {...common,state:'experimental',calibration:reference.calibration,cutoff,single,rows,
    above:hits.length,aboveWords,fraction:aboveWords/total,observed:reference.measured[budget]};
}
module.exports={locality};
