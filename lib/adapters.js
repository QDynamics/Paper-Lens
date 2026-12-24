'use strict';
// The revisions correspond to scripts/classifiers.json. The luca thresholds
// follow model.json in manifest order. No detector ever generates text.
const adapters=Object.freeze({
  luca:{revision:'907bd83ee697a8f94b4299057b4c9c5d90e26349',offsets:[9.6875,9.25,9.544375000000002]},
  desklib:{revision:'fe9b4da50ee2cca5c877d607640681609170e363',offsets:[0]}
});
function validScore(r,engine){
  const cfg=Object.hasOwn(adapters,engine)&&adapters[engine];
  if(!cfg||!r||!Number.isFinite(r.margin)||typeof r.clipped!=='boolean'||!Array.isArray(r.raw)||
    r.raw.length!==cfg.offsets.length||!r.raw.every(Number.isFinite))return false;
  const reconstructed=Math.max(...r.raw.map((x,i)=>x-cfg.offsets[i]));
  return Math.abs(reconstructed-r.margin)<1e-8;
}
function validEnvelope(data,n){
  const key=data?.engine;
  const cfg=typeof key==='string'&&Object.hasOwn(adapters,key)&&adapters[key];
  return !!cfg&&data.schema==='paper-lens-scores/2'&&data.revision===cfg.revision&&
    (data.device==='cpu'&&data.precision==='fp32'||data.device==='cuda'&&data.precision==='fp16')&&
    Array.isArray(data.rows)&&data.rows.length===n&&data.rows.every(r=>validScore(r,key))&&
    ['seconds','setup'].every(k=>data[k]==null||Number.isFinite(data[k])&&data[k]>=0);
}
module.exports={adapters,validScore,validEnvelope};
