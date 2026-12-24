'use strict';

// Compare the role of the two observations after retrieval. A context warning
// cannot select a nicer number, manufacture a discrepancy or validate a claim.
const {compatible,compare}=require('./quantities');
const design=/\b(?:rated|specified|nominal|target|expected|projected|forecast|anticipated|predicted|theoretical limit|predictions?|theoretically achievable|design value|designed to|can (?:reach|achieve|operate)|would (?:reach|achieve))\b/i;
const limits=/\b(?:better than|worse than|as (?:high|low|large|small) as|down to|up to|in excess of|no higher than|not exceeding|in the range of)\s*[$~]*$/i;
const indirect=/\b(?:this|that|these|those|such|its|their)\s+(?:same\s+|additional\s+)?(?:interaction|transition|mechanism|process|configuration|regime|treatment|scheme|effect|channel|state|specimen|condition|case|approach|contribution|protocol|procedure|method|strategy|mode|technique)s?\b/i;
const around=/\b(?:approximately|about|nearly|almost|roughly|around|on the order of)\s*[$~]*$|(?:[≅≈≃∼~]|\\(?:simeq|approx|sim|cong))\s*[$~]*$/i;
const roles=[
  ['stage',/\b(?:overall|total|net|end[- ]to[- ]end|aggregate|intrinsic|extrinsic|internal|external|device[- ]level|system[- ]level|on[- ]chip|off[- ]chip|round[- ]trip|single[- ]pass)\b/i,
    'a component, total or measurement stage may differ'],
  ['resonance',/\b(?:(?:at|on|off)[- ]resonance|(?:on|off)[- ]resonant|resonantly|at the resonance)\b/i,
    'the resonance condition is missing or differs'],
  ['basis',/\bper\s+(?:(?:input|collected|detected|emitted|successful|absorbed|incident|transmitted|entanglement generation|photon generation|gate calibration|state preparation|detection|heralded|physical|logical)\s+)?(?:photon|pulse|cycle|sample|gate|event|trial|operation|use|particle|atom|site|qubit|device|pass|shot|attempt|round|pixel|channel|mode)\b/i,
    'the normalization or denominator may differ'],
  ['population',/\b(?:males?|females?|children|adolescents?|adults?|qubits? (?:individually|in parallel)|independent trials?|(?:\d+|multi|single)[- ](?:device|qubit|channel|sensor) (?:processor|system|chip|sample|array|apparatus))\b/i,
    'the tested population or device size may differ'],
  ['preparation',/\b(?:high|low|lower|higher|maximum|minimum|reduced|elevated|different|saturated|fixed|variable)\s+(?:(?:input|probe|pump|laser|drive|excitation|bias|bath|gate|annealing)\s+)?(?:power|frequency|intensit(?:y|ies)|temperatures?|current|voltage)\b/i,
    'a preparation or drive condition differs'],
  ['hypothesis',/\b(?:hypothetical|would be measured|would result|would be obtained|assumed value|could be reached|would observe|would yield|for example(?=[,\s]+\d)|e\.g\.)/i,
    'a hypothetical example cannot determine the observed value'],
  ['endpoint',/\b(?:pinch[- ]off|operating|transition|blocking|annealing|critical|startup|working|curing|activation|ambient|bath|base|freezing|boiling|growth|processing|excitation|deposition|melting)\s+(?:temperature|power|voltage|frequency|field)s?\b/i,
    'the two settings may refer to different physical processes'],
  ['statistic basis',/\b(?:in amplitude|in power|in intensity|power efficiency|amplitude efficiency|1\/e(?:\b|²)|full width at half maximum|FWHM|HWHM|half width at half maximum)\b/i,
    'the observable may use a different scale or decay convention'],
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
  .replace(/^(?:overall|total|aggregate|system level|end to end)$/,'overall')
  .replace(/^(?:at (?:the )?resonance|on resonance|resonantly|on resonant)$/,'on resonance')
  .replace(/^(?:off resonance|off resonant)$/,'off resonance')
  .replace(/\s(?:was|is|switched|turned) /,' ');
function cue(s,m){
  const start=s.start+m.index;
  return {start,end:start+m[0].trimEnd().length};
}
// Keep the qualifier attached to its observable. "Total counts" elsewhere
// in a sentence should not imply a total efficiency or a different threshold.
function stageFor(r,re){
  const t=r.s.text,at=r.q.start-r.s.start;
  const end=r.q.end-r.s.start;
  // The observable may follow the number (e.g. 64% internal efficiency).
  const right=t.slice(end,end+70);
  const relevant=r.noun||right.match(/^\s+(?:[a-z-]+\s+){1,3}(efficiency|loss|fidelity|power|gain|yield)\b/i)?.[1]?.toLowerCase();
  if(!relevant)return null;
  for(const m of t.slice(0,end+70).matchAll(new RegExp(re.source,'gi'))){
    if(m.index>=end&&!/^\s*$/.test(t.slice(end,m.index)))continue;
    const stem=m.index+m[0].length,region=m.index<at?t.slice(stem,at):t.slice(stem,stem+60);
    if(region.length>85)continue;
    const terms=region.toLowerCase().trim().replaceAll('-',' ');
    const i=terms.indexOf(relevant);
    if(i<0||terms.slice(0,i).split(/\s+/).length>5)continue;
    if(/[.,;!?]|\b(?:and|whereas|but|while|of|from|including|for)\b/i.test(terms.slice(0,i)))continue;
    if(m.index<at&&/[.,;!?]|\b(?:and|whereas|but|while|including)\b/i.test(terms.slice(i+relevant.length)))continue;
    return m;
  }
  return null;
}
function orderMatches(a,b){
  // Check an explicitly ordered list only if the values occur in the same
  // order and the assignments have corroborating words or sample labels.
  const adjacent=r=>r.s.quantities.filter(q=>q.dim===r.q.dim);
  const left=adjacent(a),right=adjacent(b);
  let i=left.indexOf(a.q),j=right.indexOf(b.q);
  if(i<0||j<0||compare(a.q,b.q)!==0)return false;
  const same=(u,v)=>u&&v&&compare(u,v)===0;
  if(!same(left[i+1],right[j+1])&&!same(left[i-1],right[j-1]))return false;
  const codes=t=>t.match(/\b(?:[A-Z][a-zA-Z]*\d+|[A-Z]{2,}(?:\/\w+)+)\b/g)||[];
  const x=codes(a.s.text),y=codes(b.s.text);
  if(x.length>=2&&x.length===y.length&&x.every((name,n)=>name===y[n]))return true;
  const phrases=s=>s.toLowerCase().match(/[a-z]{3,}(?:[-/][a-z]{2,})*/g)||[];
  const entityList=r=>phrases(r.s.text.split(/[,;]\s+(?:and |but |whereas )/i).find(s=>s.includes(r.q.raw))||r.s.text)
    .filter(v=>/[/-]/.test(v)&&!v.startsWith('single-'));
  const entities=entityList(a);
  const ordered=entityList(b).filter(e=>entities.includes(e));
  return entities.length>=2&&entities.length===ordered.length&&entities.every((e,n)=>e===ordered[n]);
}
function localMarker(r,re){
  const t=r.s.text,idx=r.q.start-r.s.start;
  const nearby=t.slice(Math.max(0,idx-105),r.q.end-r.s.start+65);
  const mark=re.exec(nearby);
  if(mark)mark.index+=Math.max(0,idx-105);
  return mark;
}
function findIdentity(r){
  // Sample labels in parentheses or with a letter and a number near the
  // selected value. Ignore bare numbers, unit names and figure references.
  const t=r.s.text,start=r.q.start-r.s.start,end=r.q.end-r.s.start;
  const left=t.slice(0,start);
  const m=/\b[A-Za-z]{2,}\d{1,4}[a-z]?\b(?=\s*[(,;:=–-]?\s*(?:at|was|is|with|of|yielded)?\s*$)/.exec(left);
  if(m&&!/\b(?:fig|table|eq|ref|section)\.?[\s~]*$/i.test(left.slice(0,m.index)))return m;
  const suffix=/^\s*\(\s*(?:[sS]ample\s+)?[A-Za-z]+\d{1,4}\s*\)/.exec(t.slice(end));
  if(suffix){suffix.index=end;return suffix;}
  return null;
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
    const before=prefix(r),s=r.s,after=s.text.slice(r.q.end-s.start);
    if(!r.q.unit){
      const m=/(?:\b\p{L}[\s$]*[−–-]|\p{L}\s*\^\{?\s*[-+−]?|\\(?:propto|sim|approx)\s*\w+\s*\^\{?[-+−]?)$/u.exec(before);
      add('expression','the sign or exponent may belong to a larger expression',s,m);
      if(/^\s*:\s*\d/.test(after)){
        const ratio=/^\d+(?:[.]\d+)?\s*:\s*\d+(?:[.]\d+)?/.exec(s.text.slice(before.length));
        if(ratio){ratio.index=before.length;add('ratio','the anchor gives only part of a ratio',s,ratio);}
      }
    }
    if(/^\d+[spdf]$/.test(r.q.raw)&&/\b(?:spectr\w*|core[- ]level|orbitals?|binding energy|photoelectrons?|XPS)\b/i.test(s.text)){
      const orbital=/\b[A-Z][a-z]?\s+$/.exec(before);
      if(orbital){orbital[0]+=r.q.raw;add('identifier','this can be an orbital label in the spectrum',s,orbital);}
    }
    if((!r.q.unit||r.q.unit==='m')&&/^\d/.test(r.q.raw))
      add('identifier','these digits may be part of a label or isotope',s,/\b[A-Z][a-z]?[-−‑]$/.exec(before));
    add('statistic','a significance level may have been selected as the measurement',s,
      /(?:\b[pP](?:[- ]?values?)?|[αχ²])\s*(?:\(|[$~])*\s*(?:[=≃<>≤≥]|\\(?:lt|gt|leq?|geq?))\s*[$~]*$/i.exec(before));
    const respectively=/\brespectively\b/i.exec(s.text);
    if(respectively&&s.quantities.length>1&&!orderMatches(a,b))add('pairing','map each observation to its sample before comparing',s,respectively);
  }
  const ai=findIdentity(a),bi=findIdentity(b);
  if(ai&&bi&&ai[0].trim()!==bi[0].trim())add('sample','sample labels near the values differ',a.s,ai);
  const unresolved=indirect.exec(tb);
  if(unresolved&&!ta.toLowerCase().includes(unresolved[0].toLowerCase()))
    add('referent','identify the antecedent of the linked observation',b.s,unresolved);
  const da=localMarker(a,design),db=localMarker(b,design);
  const ideal=s=>/\b(?:in principle|theoretical(?:ly)?|ideal(?:ly)?)\b/i.test(s);
  if(!!da!==!!db&&!(ideal(ta)&&ideal(tb)))add('estimate','a specification, projection or operating limit may differ from a measured value',da?a.s:b.s,da||db);
  const la=limits.exec(prefix(a)),lb=limits.exec(prefix(b));
  if(lb&&norm(la?.[0]||'')!==norm(lb[0]))add('limit','a limit or comparison alone may leave the measured value unknown',b.s,lb);
  const extent=/\b(?:minimal|maximal|lowest|highest|lower bound|upper bound|lower limit|upper limit|order of magnitude)\b/i;
  const mine=localMarker(a,extent),theirs=localMarker(b,extent);
  if((mine||theirs)&&norm(mine?.[0]||'')!==norm(theirs?.[0]||''))add('extreme','the stated extreme or bound may differ from an observed value',mine?a.s:b.s,mine||theirs);
  if(a.bound)add('approximation','an approximate reading cannot settle this bound without a tolerance',b.s,around.exec(prefix(b)));
  const bound=r=>/(?:[<>]=?|≤|≥|\\[lg]eq?|at (?:least|most)|(?:more|less|higher|lower) than|exceed(?:ed|s)?|below|above)\s*[$~]*$/i.exec(prefix(r));
  const aa=bound(a),bb=bound(b);
  if((aa&&!a.bound)||(bb&&!b.bound))add('bound','identify which inequality applies to this quantity',aa&&!a.bound?a.s:b.s,aa&&!a.bound?aa:bb);
  for(const [code,re,reason] of roles){
    const pick=v=>code==='stage'?stageFor(v,re):['endpoint','preparation','statistic basis','hypothesis'].includes(code)?localMarker(v,re):re.exec(v.s.text);
    const l=pick(a),r=pick(b);
    if((l||r)&&norm(l?.[0]||'')!==norm(r?.[0]||''))add(code,reason,l?a.s:b.s,l||r);
  }
  if(!links.length)return null;
  const notation=reasons.some(v=>v==='expression'||v==='identifier'||v==='statistic'||v==='ratio');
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
