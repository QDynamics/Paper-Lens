'use strict';
const test=require('node:test'),assert=require('node:assert/strict');
const {structure}=require('../lib/structure');
const {compareDrafts}=require('../lib/revision');
const {reviewStrength}=require('../lib/claim-match');
const {inference,compare}=require('../lib/claim-strength');
const {analyze,compactReview}=require('../lib/manuscript');
const {createReport}=require('../lib/audit');
function check(prior,text){
  const a=structure(prior),b=structure(text);
  return reviewStrength(a,b,compareDrafts(a,b));
}
function words(prior,text){
  return check(prior,text).items.flatMap(x=>x.alerts.map(y=>[y.key,text.slice(y.cue.start,y.cue.end)]));
}
const prior='The cavity linewidth is associated with weaker contrast in the driven lattice.';
const draft='The cavity linewidth causes weaker contrast in the driven lattice.';
test('correlation, a qualified explanation and unqualified causation differ',()=>{
  const weak=draft.replace('causes','may cause');
  assert.deepEqual([prior,weak,draft].map(x=>inference(x).level),[1,2,3]);
  assert.deepEqual(words(prior,draft),[['cause','causes']]);
  assert.deepEqual(words(weak,draft),[['certainty','causes']]);
  assert.deepEqual(words(draft,weak),[]);
  assert.deepEqual(words(weak,weak),[]);
  assert.deepEqual(words(prior,draft.replace('causes','does not cause')),[]);
  assert.deepEqual(words(prior,draft.replace('causes','is the possible cause of')),[]);
});
test('scope, evidence status and priority produce local review questions',()=>{
  const x='We simulate a phase reversal in the ring when the detuning is small.';
  const y='We experimentally observe a phase reversal in the ring for the first time.';
  assert.deepEqual(words(x,y),[['priority','for the first time'],['experiment','experimentally observe']]);
  assert.deepEqual(words(x,y.replace('We experimentally','We could experimentally').replace(' for the first time','')),[]);
  assert.deepEqual(words(x,'We prove a phase reversal in the ring at all temperatures.'),[['scope','all temperatures'],['proof','We prove']]);
  const before='The pump power is adjustable and sets the photon flux.';
  assert.deepEqual(words(before,before.replace('adjustable','continuously adjustable')),[['continuum','continuously adjustable']]);
});
test('superlatives across unaligned edits retrieve the same experiment',()=>{
  const a='Narrow pulses eject particles from the left trap. In the second cavity the feedback gives a sizable reduction in scattered power under weak driving. We estimate the temperature separately.';
  const b='With weak driving we obtain the greatest drop in scattered power. Separate measurements set the temperature. Particles escape from the left trap after a narrow pulse.';
  const r=check(a,b);
  const item=r.items.find(x=>x.sentence===0);
  assert.equal(item.oldId,1);
  assert.equal(item.method,'shared terms');
  assert.equal(item.alerts[0].key,'rank');
  assert.ok(item.shared>=3);
  assert.equal(a.slice(item.previous.start,item.previous.end),a.split('. ')[1]+'.');
});
test('adjective, reference, mathematical and quoted notation do not assert causation or ranking',()=>{
  const p='We find a lower bound for the precision of the optical measurement.';
  assert.deepEqual(words(p,p.replace('find a','find the tight')),[]);
  assert.deepEqual(words(p,p.replace('a lower bound','the largest eigenvalue')),[]);
  assert.deepEqual(words(p,p.replace('bound','bound $L=\\mathrm{largest}$')),[]);
  assert.deepEqual(words(p,p.replace('a lower bound','no universal lower bound')),[]);
  const a='The comparison gives the best contrast on the optical platform.';
  assert.deepEqual(words(a,a.replace('best','highest')),[]);
  assert.deepEqual(words(a,a.replace('best','strongest')),[]);
  assert.deepEqual(words(p,p.replace('a lower bound','the largest Lyapunov exponent')),[]);
  assert.deepEqual(words(p,p.replace('find a lower bound','find what is best viewed as a lower bound')),[]);
});
test('a mechanism can be qualified in a passive construction',()=>{
  const p='The broadening of the optical resonance could arise from magnetic disorder.';
  const q='The broadening of the optical resonance is caused by magnetic disorder.';
  assert.equal(words(p,q)[0][0],'certainty');
  assert.deepEqual(words(p,p.replace('could arise','may arise')),[]);
  assert.deepEqual(words(p,p.replace('could arise','does not arise')),[]);
  const x='The grating can be tilted, which gives rise to displacement of the peak.';
  assert.deepEqual(words(x,x.replace('gives rise to','causes')),[]);
});
test('abstain when scope or referent is unclear, do not over-link across topics',()=>{
  assert.equal(check(prior,'The weakest pulse splits two particles in the torus.').unmatched,1);
  const z='This thermometry scheme gives less noise in the atomic sensor. This thermometry scheme gives less noise in the optical sensor.';
  const a=check(z,'With the thermometry scheme, the lowest noise is obtained on a sensor.');
  assert.equal(a.ambiguous,1);
  assert.deepEqual(a.items,[]);
  assert.deepEqual(words('The fit holds for every state in the sample.','The fit holds for all states in the sample.'),[]);
  assert.deepEqual(words('The fit holds for two states in the sample.','The fit holds for all states we tested.'),[]);
  assert.deepEqual(words('We experimentally observed coherent recoil of the grating.','Coherent recoil of the grating was experimentally demonstrated.'),[]);
});
test('no prompt for an exact move and no retroactive change to the ordinary diff',()=>{
  const a=draft+' A dark field remains in the unoccupied channel.',b='A dark field remains in the unoccupied channel. '+draft;
  assert.equal(check(a,b).changed,0);
  const r=compareDrafts(prior,draft),copy=structuredClone(r);
  reviewStrength(structure(prior),structure(draft),r);
  assert.deepEqual(r,copy);
});
test('UTF-16 source anchors and earlier qualifiers survive report export without text',()=>{
  const p='## Results\r\n🟢 '+prior,s='## Results\r\n🟢 '+draft;
  const opts={prior:p},r=analyze(s,'markdown',opts);
  assert.deepEqual(r.summary,analyze(s,'markdown').summary);
  const view=compactReview(r);
  assert.equal(view.claimStrength.items[0].alerts[0].cue.start,s.indexOf('causes'));
  const obj=createReport({result:r,source:s,options:opts,blocks:r.blocks});
  const claim=obj.revisions.strength.items[0];
  assert.equal(claim.previous.line,2);
  assert.equal(claim.current.line,2);
  const x=claim.alerts[0];
  assert.equal(x.cue.column,s.indexOf('causes')-s.indexOf('\n'));
  assert.equal(p.slice(x.earlierCue.start,x.earlierCue.end),'associated');
  assert.ok(!JSON.stringify(obj.revisions.strength).includes('linewidth'));
});
