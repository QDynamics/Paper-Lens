'use strict';
// The group and window denominators answer different questions. UI and the
// short checklist must name both, using the same unrounded decision.
const titles={paper:'All supplied text',introduction:'Introduction',figure:'Figure discussion'};
const pct=(x,n=1)=>(x*100).toFixed(n)+'%';
function percentages(value,cutoff){
  let n=1;
  if(!Number.isFinite(cutoff))return [pct(value),null];
  while(value!==cutoff&&n<9&&pct(value,n)===pct(cutoff,n))n++;
  if(value!==cutoff&&pct(value,n)===pct(cutoff,n))return [value*100+'%',cutoff*100+'%'];
  return [pct(value,n),pct(cutoff,n)];
}
function coverageNote(r,budget='p05'){
  if(!r||r.state==='no-windows')return null;
  const title=titles[r.role];
  const [fraction,cutoff]=percentages(r.fraction,r.threshold);
  const counts=r.aboveWords+' of '+r.words+' compared words flagged in '+r.hits+' of '+r.blocks+' windows.';
  const note={title,fraction,counts};
  if(r.state==='too-short')return {...note,line:'Needs '+r.minBlocks+' windows and '+r.minWords+' comparable words for this group.'};
  if(r.state==='different-method')return {...note,line:'No matching paper reference for the selected scoring methods.'};
  if(r.state!=='experimental')return {...note,line:'Insufficient reference papers for a group comparison.'};
  const {any:a,aggregate:b}=r.historical;
  const line=(r.above?'Above':'At or below')+' the '+cutoff+' coverage cutoff from '+r.calibration+
    ' reference papers. Mean window percentile '+r.mean.toFixed(1)+'.';
  const history='Earlier quantum-topic papers · '+a[0]+'/'+a[1]+' ('+pct(a[2])+') with at least one alert in this group. '+
    b[0]+'/'+b[1]+' above the coverage cutoff ('+pct(b[2])+', 95% interval '+pct(b[3])+'–'+pct(b[4])+').';
  return {...note,line,history,caution:b[2]>(budget==='p01'?0.01:0.05)?'Historical coverage alerts exceeded the selected target.':null};
}
module.exports={coverageNote};
