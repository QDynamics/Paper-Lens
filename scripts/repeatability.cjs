'use strict';
// Optional second pass over ordinary windows only. Do not reuse the process or
// the first pass's scores. Preserve the delivered decision in the main report.
const {LocalProcess,validateReply}=require('../lib/deep');
const {reference}=require('../lib/signals');

function observation(raw,channels,clipped,check){
  return {raw,channels:channels.slice(),clipped,centile:check?.centile??null,above:check?.above??null};
}
function compareWindow(b,anchor,other,settings){
  const {budget,domain}=settings;
  const ref=raw=>reference(raw,b.ref,b.engine,budget,domain==='physics'?b.role:null);
  const baseline=b.check;
  if(baseline){
    const q=ref(b.raw);
    if(!q||q.threshold!==baseline.threshold||q.centile!==baseline.centile||q.above!==baseline.above)
      throw Error('The reference for this window changed. Start a new comparison.');
  }
  const tested=other.clipped||!baseline?null:ref(other.margin);
  const grouped=observation(b.raw,b.channels,!!b.clipped,baseline);
  const single=observation(other.margin,other.raw,other.clipped,tested);
  const state=grouped.clipped||single.clipped?'clipped':!baseline?'no-reference':
    grouped.above===single.above?'same':single.above?'added':'lost';
  const {id,start,end,line,column}=anchor;
  const change=single.raw-grouped.raw;
  if(!Number.isFinite(change))throw Error('The change is outside the supported numerical range.');
  return {id,start,end,line,column,threshold:baseline?.threshold??null,grouped,single,change,state};
}
async function inspectBatch(report,blocks,runner){
  const {settings,research}=report;
  const {engine,device,revision,precision}=settings.detector;
  const readings=new Map(),rows=[];
  if(blocks.length!==research.windows.length)throw Error('Window count changed.');
  for(const [i,b] of blocks.entries()){
    const w=research.windows[i];
    if(w.id!==b.id||w.start!==b.start||w.end!==b.end)throw Error('Window location changed.');
    if(!b.eligible)continue;
    if(b.engine!==engine||w.engine!==engine||w.raw!==b.raw)throw Error('Original score changed.');
    if(!readings.has(b.text)){
      const texts=[b.text];
      const reply=validateReply(await runner.score(texts),texts,engine);
      if(reply.device!==device||reply.precision!==precision||reply.revision!==revision||reply.evaluated!==1)
        throw Error('Each new text needs a fresh single score on the original device and revision.');
      readings.set(b.text,reply.rows[0]);
    }
    rows.push(compareWindow(b,w,readings.get(b.text),settings));
  }
  const compared=rows.filter(x=>x.single.above!=null);
  const count=state=>rows.filter(x=>x.state===state).length;
  return {method:'same-input-single-window/1',engine,device,precision,revision,
    scope:'Primary windows only. A fresh process scored each distinct input separately. Auxiliary and shortened texts are excluded. Original decisions stay unchanged.',
    interpretation:'A change across the cutoff calls for a manual review. Equal readings in this pair do not guarantee stability on other inputs or devices.',
    windows:rows.length,uniqueInputs:readings.size,unsupported:blocks.length-rows.length,
    clipped:count('clipped'),withoutReference:count('no-reference'),
    rawChanged:rows.filter(x=>x.change!==0).length,compared:compared.length,
    centileChanged:compared.filter(x=>x.grouped.centile!==x.single.centile).length,
    added:count('added'),lost:count('lost'),same:count('same'),rows};
}
async function repeatBatch(report,blocks,cpu){
  const runner=new LocalProcess({engine:report.settings.detector.engine,cpu});
  try{return await inspectBatch(report,blocks,runner);}
  finally{runner.dispose();}
}
module.exports={repeatBatch,inspectBatch};
