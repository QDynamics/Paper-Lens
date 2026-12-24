'use strict';

// Compare the role of the two observations after retrieval. A context warning
// cannot select a nicer number, manufacture a discrepancy or validate a claim.
const {compatible}=require('./quantities');
const design=/\b(?:rated|specified|nominal|target|expected|projected|forecast|anticipated|predicted|theoretical limit|predictions?|theoretically achievable|design value|designed to|can (?:reach|achieve|operate)|would (?:reach|achieve))\b/i;
const limits=/\b(?:better than|worse than|as (?:high|low|large|small) as|down to|up to|in excess of|no higher than|not exceeding|in the range of)\s*[$~]*$/i;
const indirect=/\b(?:this|that|these|those|such|its|their)\s+(?:same\s+|additional\s+)?(?:interaction|transition|mechanism|process|configuration|regime|treatment|scheme|effect|channel|state|specimen|condition|case|approach|contribution|protocol|procedure|method|strategy|mode|technique)s?\b/i;
const around=/\b(?:approximately|about|nearly|almost|roughly|around|on the order of)\s*[$~]*$|(?:[≅≈≃∼~]|\\(?:simeq|approx|sim|cong))\s*[$~]*$/i;
const roles=[
  ['stage',/\b(?:overall|total|net|end[- ]to[- ]end|aggregate|intrinsic|extrinsic|internal|external|device[- ]level|system[- ]level|on[- ]chip|off[- ]chip|round[- ]trip|single[- ]pass)\b/i,
    'a component, total or measurement stage may differ'],
  ['resonance',/\b(?:(?:at|on|off)[- ]resonance|(?:on|off)[- ]resonant|resonantly|at the resonance)\b/i,
    'the resonance condition is missing or differs'],
  ['basis',/\bper\s+(?:(?:input|collected|detected|emitted|successful|absorbed|incident|transmitted|heralded|physical|logical)\s+)?(?:photon|pulse|cycle|sample|gate|event|trial|operation|use|particle|atom|site|qubit|device|pass|shot|attempt|round|pixel|channel|mode)\b/i,
    'the normalization or denominator may differ'],
  ['control',/\b(?:shutter|pump|probe|feedback|amplifier|filter|cooler|lock|control|detector|drive|switch|beam|field)\s+(?:(?:was|is|switched|turned)\s+)?(?:open|closed|enabled|disabled|off|on|blocked|unblocked)\b/i,
    'the state of an instrument or control may differ'],
  ['acceptance',/\b(?:numerical aperture|collection angle|acceptance angle|integration window|gate width|excitation wavelength|collection cone|integration bandwidth|acceptance window|detection bandwidth)\b(?:\s*(?:of|=|was|:|is)\s*[\d.]+\s*(?:[a-zµμ]+)?)?/i,
    'a limit on the measurement or collection is missing or differs'],
  ['cohort',/\b(?:among|out of|restricted to|conditional on|conditioned on|based on|limited to|after excluding|after removing|prior to excluding|excluding)\s+(?:(?:all|these|the|our)\s+)?(?:[a-z\d-]+\s+){0,3}(?:devices?|trials?|samples?|cases?|patients?|participants?|objects?|animals?|sensors?|events?|records?|successes|operations?|replicates?|measurements?|chips?|states?|channels?)\b(?:\s+(?:that|who|which|with|without|having|meeting|passing)\s+[^,.;]{1,55})?/i,
    'the scope of the sample or selection rule is unclear'],
  ['scale',/\b(?:relative (?:gain|change|decrease|increase|loss|error|difference|reduction)|absolute (?:gain|change|decrease|increase|loss|error|difference|reduction)|(?:percentage|percent) points?|with respect to (?:the )?baseline|relative to (?:the )?baseline)\b/i,
    'the reference level or change convention may differ']
];
const norm=s=>s.toLowerCase().trim().replace(/[-\s]+/g,' ')
  .replace(/^(?:overall|total|net|aggregate|system level|end to end)$/,'overall')
  .replace(/^(?:at (?:the )?resonance|on resonance|resonantly|on resonant)$/,'on resonance')
  .replace(/^(?:off resonance|off resonant)$/,'off resonance')
  .replace(/\s(?:was|is|switched|turned) /,' ');
function cue(s,m){
  const start=s.start+m.index;
  return {start,end:start+m[0].trimEnd().length};
}
function qualify(a,b){
  const reasons=[],explanations=[],links=[];
  const add=(code,reason,s,match)=>{
    if(reasons.includes(code)||links.length>=4||!match)return;
    reasons.push(code);explanations.push(reason);
    links.push({...cue(s,match),label:'Check context · '+code});
  };
  // A match for part of a symbol or a confidence statistic is not a
  // quantity measurement even if its isolated digits agree.
  const ta=a.s.text,tb=b.s.text;
  const prefix=z=>z.s.text.slice(0,z.q.start-z.s.start);
  for(const r of [a,b]){
    const before=prefix(r),s=r.s;
    if(!r.q.unit){
      const m=/(?:\b\p{L}[\s$]*[−–-]|\p{L}\s*\^\{?\s*[-+−]?|\\(?:propto|sim|approx)\s*\w+\s*\^\{?[-+−]?)$/u.exec(before);
      add('expression','the sign or exponent may belong to a larger expression',s,m);
    }
    if((!r.q.unit||r.q.unit==='m')&&/^\d/.test(r.q.raw))
      add('identifier','these digits may be part of a label or isotope',s,/\b[A-Z][a-z]?[-−‑]$/.exec(before));
    add('statistic','a significance level may have been selected as the measurement',s,
      /(?:\b[pP](?:[- ]?values?)?|[αχ²])\s*(?:\(|[$~])*\s*(?:[=≃<>≤≥]|\\(?:lt|gt|leq?|geq?))\s*[$~]*$/i.exec(before));
    if(s.quantities.length>1)add('pairing','map each observation to its sample before comparing',s,/\brespectively\b/i.exec(s.text));
  }
  const unresolved=indirect.exec(tb);
  if(unresolved&&!ta.toLowerCase().includes(unresolved[0].toLowerCase()))
    add('referent','identify the antecedent of the linked observation',b.s,unresolved);
  const da=design.exec(ta),db=design.exec(tb);
  if(!!da!==!!db)add('estimate','a specification, projection or operating limit may differ from a measured value',da?a.s:b.s,da||db);
  add('limit','a limit or comparison alone may leave the measured value unknown',b.s,limits.exec(prefix(b)));
  if(a.bound)add('approximation','an approximate reading cannot settle this bound without a tolerance',b.s,around.exec(prefix(b)));
  for(const [code,re,reason] of roles){
    const l=re.exec(ta),r=re.exec(tb);
    if((l||r)&&norm(l?.[0]||'')!==norm(r?.[0]||''))add(code,reason,l?a.s:b.s,l||r);
  }
  if(!links.length)return null;
  const notation=reasons.some(v=>v==='expression'||v==='identifier'||v==='statistic');
  return {reasons,links,notation,why:'Check the two passages together. '+explanations.map(x=>x[0].toUpperCase()+x.slice(1)+'.').join(' ')};
}
function possibleSetting(a,candidates){
  // A single stated rating can be shown for navigation. It is never used as
  // the missing observation, even if its units and numerical value coincide.
  if(!a.noun)return null;
  const found=[];
  for(const s of candidates){
    if(s.quantities.length!==1||!compatible(a.q,s.quantities[0])||!s.text.toLowerCase().includes(a.noun))continue;
    const m=design.exec(s.text);
    if(m&&s.start+m.index<s.quantities[0].start)found.push({q:s.quantities[0],cue:cue(s,m)});
  }
  return found.length===1?found[0]:null;
}
module.exports={qualify,possibleSetting};
