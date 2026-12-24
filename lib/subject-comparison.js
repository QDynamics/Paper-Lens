'use strict';
// A separate, explicitly selected GPABench2 reading of one complete abstract.
// It never changes a passage, its reference, an imported score or the primary map.
const subjects=require('./references/subjects.json');
const {abstractValue,reference}=require('./signals');
const labels=Object.freeze({quantum:'Quantum physics',physics:'Other physics'});

function compareSubject(doc,blocks,options={},position=r=>({start:r.start,end:r.end})){
  const {subject='off',budget='p05',domain='physics',rawOnly=false}=options;
  if(subject==='off'||rawOnly||domain!=='physics')return null;
  if(!Object.hasOwn(labels,subject)||!Object.hasOwn(subjects.groups,subject))throw Error('Unknown abstract subject reference.');
  if(!['p05','p01'].includes(budget))throw Error('Unknown abstract reference budget.');
  const list=blocks.filter(b=>b.kind==='abstract');
  const base={subject,label:labels[subject],method:subjects.method,budget,corpus:subjects.corpus,study:subjects.study,
    scope:'Historical abstract reference, independent of primary highlights and author identity.'};
  const unsupported=reason=>({...base,state:'unassessed',reason});
  if(list.length!==1)return unsupported('Select a single abstract of 80–360 prose words.');
  const b=list[0];
  if(!b.eligible||b.unmatched||b.ref!=='abstract'||b.role!=='abstract0'||b.n<80||b.n>360||
    doc.sections[b.section]?.n!==b.n||typeof b.view!=='string')return unsupported('A complete English abstract of 80–360 words is required.');
  const reading=abstractValue(b.view,b.rank,subjects.method,b.start);
  if(!Number.isFinite(reading?.raw))return unsupported('No complete combination score.');
  const raw=reading.raw;
  const g=subjects.groups[subject],ref=g[budget];
  const baseline=reference(raw,'abstract',subjects.method,budget,'abstract0');
  if(!baseline||baseline.threshold!==ref.physics)throw Error('Incompatible abstract reference. Rebuild the application.');
  const above=raw>ref.cutoff;
  return {...base,state:above?'above':'at-or-below',anchor:position(b),window:b.id,words:b.n,raw,
    calibration:{n:g.n,dates:g.dates},cutoff:ref.cutoff,physicsCutoff:ref.physics,
    physicsAbove:baseline.above,changed:above!==baseline.above,test:ref.test,later:ref.later};
}
module.exports={compareSubject,labels};
