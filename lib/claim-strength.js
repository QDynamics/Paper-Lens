'use strict';
// Independent review of the language of an inference. None of these values
// participate in alignment, provenance scoring, ranking or evidence verdicts.
const negated=/\b(?:no|not|never|neither|nor|without|cannot|can't|couldn't|didn't|doesn't|isn't|failed? to|unlikely to|rule[sd]? out|lack(?:s|ing)?|unclear (?:if|whether)|whether)\b[^,;.!?]{0,49}$/i;
const tentative=/\b(?:may|might|can|could|possibly|perhaps|potential(?:ly)?|appears? to|seems? to|likely to|suggest(?:s|ed|ing)?|hypothes(?:is|ize\w*)|would|speculat\w*|believ\w*|propos\w*|predic\w*|consistent with|expected to|estimate[ds]?)\b/i;
const association=/\b(?:associat(?:ion|ions|ed|es?|ing)|link(?:s|ed)? (?:to|with|between)|relat(?:ed to|ionships?)|correlat(?:ion|ions|es?|ed|ing)|coincid(?:es?|ed)|covar(?:ies|y|ied)|predictors? of|more likely|less likely|higher|lower|greater|smaller|risk of|compared (?:with|to)|tend(?:s|ed)? to|prevalence)\b/i;
const direct=/\b(?:causes?|caused|causing|causal(?:ly)?|responsible for|lead(?:s|ing)? to|led to|result(?:s|ed|ing)? in|giv(?:es?|ing) rise to|gave rise to|(?:is|was|were|are) (?:entirely |directly )?(?:due to|driven by|attributable to|explained by)|triggers?|triggered|induc(?:es?|ed|ing)|produc(?:es?|ed)|drives?|driven by|brings? about|prevent(?:s|ed)?|protect(?:s|ed)? (?:from|against)|eliminat(?:es?|ed)|depend(?:s|ed)? causally on)\b/gi;
const action=/\b(?:improves?|improved|impairs?|impaired|increases?|increased|reduces?|reduced|decreases?|decreased|raises?|raised|lowers?|lowered|doubles?|doubled|enhances?|enhanced|boosts?|boosted|cuts?|halves?|halved|slows?|slowed|limits?|harms?|affects?|affected|inhibits?|inhibited|suppresses?|suppressed|alters?|altered|accelerates?|accelerated|delays?|delayed|strengthens?|weakens?)\b/gi;
const absent=/\b(?:no (?:significant |clear |direct )?(?:difference|evidence|effect|link|change|association|relationship|correlation|connection)|(?:not|never) (?:significantly |clearly |directly )?(?:linked|associated|related|correlated)|unrelated|uncorrelated)\b/i;
const range=(start,end)=>({start,end});
function hits(s,re,accept){
  for(const m of s.matchAll(re)){
    const left=s.slice(Math.max(0,m.index-140),m.index);
    const right=s.slice(m.index+m[0].length,m.index+m[0].length+80);
    if(negated.test(left)||accept&&!accept(m[0],left,right))continue;
    return range(m.index,m.index+m[0].length);
  }
  return null;
}
function predicate(w,left,right){
  // Suppress frequent nominal and attributive uses such as a reduced rate.
  if(/\b(?:associated|related|correlated|linked)\s+(?:to|with)\b[^,.;:]{0,45}$/i.test(left)&&
     !/\b(?:and|but|that|which)\b[^,.;:]{0,20}$/i.test(left))return false;
  if(/\b(?:in order |measures? |designed |aim\w* |propose\w* |want\w* |attempt\w* |use\w* )to\s*$/i.test(left))return false;
  if(/^lower$/i.test(w)&&(!/\b(?:we|they|can|will|could|may|might|to|does|would|must|which|that)\s*$/i.test(left)||
    /^\s+(?:bound|limit|branch|half|panel|state|level|order|frequency|energy|range|dimension|end|value|case)s?\b/i.test(right)))return false;
  if(/\b(?:increase|decrease|cut|limit|double|harm|delay)$/i.test(w)&&!/\S/.test(right.replace(/[.!?,]/g,'')))return false;
  if(/^\s+(?:of|in|from|for|with|among|relative to|over|between|compared)\b/i.test(right)&&!/ed$/i.test(w))return false;
  if(/\b(?:an?|the|this|these|such|those|significant|similar|their|our|its|observed|large|small|at|and a|of|with|show(?:s|ed)?|found)\s*$/i.test(left))return false;
  if(/ed$/i.test(w)&&/^\s+(?:risk|probability|values?|rate|levels?|odds|number|effect|variance|errors?|frequency)\b/i.test(right)&&
    !/\b(?:which|that|also|further|significantly|substantially|markedly|and|treatment|intervention)\s*$/i.test(left))return false;
  if(/^\s+(?:the )?(?:possibility|question|prospect|assumption|hypothesis|concern)\b/i.test(right))return false;
  return /\w/.test(left);
}
// Predicates of dependence often use a passive or a prepositional
// construction. Keep the matched words separate from the qualifying modal.
const mechanism=/\b(?:aris(?:es?|ing) from|arose from|stem(?:s|med|ming)? from|result(?:s|ed|ing)? from|originate[sd]? (?:from|in)|attribut(?:e|es|ed|able) to|(?:is|are|was|were) (?:entirely |mainly |directly )?(?:set|determined|induced|caused|generated|controlled|mediated|dominated|governed|limited|produced|triggered|enabled|fixed) by|bring(?:s|ing)? about|brought about|give[sn]? (?:rise|way) to|due to|(?:has|had|have) (?:an? |the )?(?:(?:strong|measurable|direct|positive|negative|substantial|significant|marked|adverse|beneficial|protective) ){0,2}(?:impact|effect|influence) on|accounts? for|accounted for|explain(?:s|ed)? (?:the|this|these|our)|(?:is|are) responsible|make[sd]? (?:a )?difference|(?:enable[sd]?|amplif(?:ies|y|ied)|damp(?:s|ed|ens)?|attenuate[sd]?|modify|modifies|mediate[sd]?|destroy[sed]*|degrad(?:e[sd]?|ing)|generate[sd]?|elicit(?:s|ed)?|sustain(?:s|ed)?|restore[sd]?|stabili[sz](?:e[ds]?|ing)|resolv(?:es?|ed)|avoid(?:s|ed)?|protect[sed]*|relieve[sd]?|sav(?:es?|ed|ing)))\b/gi;
const link=/\b(?:trend (?:towards?|in)|relationship of|in parallel with|link between|difference(?:s)? (?:between|in)|co[- ]?occur\w*|covariance|concomitant with|dependence (?:of|on)|varies (?:as|with)|consistent with|compatible with|accompanied by|risk factor|tendency|as compared (?:to|with)|significantly (?:more|less)|in comparison (?:to|with))\b/i;
const proposal=/\b(?:may|might|could|would|can|potentially|suggests? that|likely to|expected to|(?:is|are) thought to)\s+(?!(?:also\s+)?(?:not|never)\b)/i;
function inference(s){
  const no=absent.exec(s);
  const assoc=association.exec(s.replace(/\b(?:higher|lower|greater|smaller)\s+(?:bound|limit|panel|state|level|order|end|case)s?\b/gi,w=>' '.repeat(w.length)))||link.exec(s);
  const mark=hits(s,direct,(w,l,r)=>!(/^(?:induced|causal|driven)$/i.test(w)&&(/-\s*$/.test(l)||/^\s*(?:-|[a-z-]+s?\s+(?:and|or|of|in|from|by|to|with)|[a-z-]+s?\s*\()/i.test(r)))&&!(/^caus/i.test(w)&&(/\b(?:a|the|or|of|underlying|address|investigate|test)\s*$/i.test(l)||/^\s+of\b/i.test(r))))||
      hits(s,mechanism,(w,l,r)=>!(/^(?:due|account|resolv)/i.test(w)&&/^\s*(?:to\s+)?(?:the )?(?:fact|way|method|measurement|problem|issue|question|by|for)\b/i.test(r))&&
        !/\b(?:to|a|the|their|these|an|by)\s*$/i.test(l))||
      hits(s,action,predicate);
  if(!mark){
    const modal=proposal.exec(s);
    const m=no||assoc||modal;
    if(!m)return null;
    return {level:no?0:assoc?1:2,span:range(m.index,m.index+m[0].trimEnd().length),modal:!no&&!assoc};
  }
  const lead=s.slice(Math.max(0,mark.start-140),mark.start).split(/[.;!?]|[,;]\s*(?:which|that|whose|when|where)\b|\b(?:but|whereas)\b/i).at(-1);
  return {level:tentative.test(lead)?2:3,span:mark};
}
const kinds={
  cause:['Stronger causal wording','Check the intervention or assumptions that isolate this cause. Could the result reflect an association or a common driver?'],
  certainty:['A causal qualification may have gone','Find the evidence that now supports the definite statement. Restore the qualification if the evidence has not changed.'],
  rank:['New ranking','Which alternatives and operating conditions were compared? A large effect alone cannot establish the top rank.'],
  scope:['Wider scope','Check the domain of the proof, the tested range and any exceptions. A finite sweep may leave regimes untested.'],
  priority:['New priority claim','Check the earlier literature and state exactly which demonstration the priority claim covers.'],
  proof:['New proof language','Find the proof and its assumptions. Decide which parts are supported by numerical or experimental evidence alone.'],
  experiment:['Experimental status','Locate the recorded measurement, sample or device. Check whether the earlier result was simulated or proposed.'],
  continuum:['Continuous coverage','Check whether the control sweeps a continuous interval or only a set of tested values.']
};
const rules=[
  ['rank',/\b(?:largest|greatest|strongest|weakest|smallest|fastest|slowest|highest|lowest|best|worst|most (?:effective|accurate|efficient|sensitive|robust|reliable|precise)|least (?:sensitive|costly|noisy))\b/gi,
    (w,l,r)=>!(/^\s+(?:lyapunov|schmidt|characteristic|principal|normal|floquet|order|wavenumber|angular momentum|spin component|rate constant|fourier|magnitude|modulus|wave vector|wave number|eigen\w*|singular|schmidt|integer|order|term|component|dimension|system size|degree|rank|root|weight|matrix element|frequency|mode|energy|state|occupation|value|number|prime|power|common|of the two)\b/i.test(r)||/^best$/i.test(w)&&/^\s*[- ]?(?:viewed|understood|described|regarded|interpreted|seen|fit|fitting|known|explained|of our|of my|of the authors|possible)\b/i.test(r)||/\b(?:at|for|in|using)\s+(?:the\s+)?$/i.test(l))],
  ['scope',/\b(?:all (?:possible |arbitrary |values? of |choices? of |types? of |classes? of |physical |admissible |nonzero |finite |positive |initial |input |quantum |real )?(?:states?|cases?|systems?|models?|conditions?|protocols?|channels?|parameters?|sizes?|regimes?|temperatures?|times?|frequencies|angles?|dimensions?|instances?|networks?|distributions?|inputs?|values?|couplings?|settings?|geometries|directions?|configurations?|measurements?|materials?)|every (?:possible |admissible |quantum |physical |input |initial )?(?:case|state|system|model|value|input|channel|instance|choice|size|regime|parameter|time|condition|measurement)|(?:for|under|at|to) (?:arbitrary|any) [a-z-]+|universally|without (?:any )?(?:exception|restriction)s?|always)\b/gi,
    (w,l,r)=>!/^\s+(?:we (?:measured|tested|studied|considered)|(?:that )?were (?:measured|tested|studied)|considered|studied|in (?:the|our) (?:sample|study|simulation))\b/i.test(r)],
  ['priority',/\b(?:for the first time|first[- ]ever|first (?:experimental |direct |quantum |theoretical |unambiguous |successful |practical |explicit )?(?:demonstration|evidence|realization|observation|measurement|proof|implementation|experiment|example|report|proposal|detection)|first to (?:observe|demonstrate|show|report|derive|measure|detect|realize|achieve|implement)|unprecedented|previously unknown)\b/gi],
  ['proof',/\b(?:we (?:rigorously |analytically |also |formally )?prov(?:e|ed)|provably|(?:rigorously |formally )?proven|(?:provide|give|present|obtain|supply) (?:an? |the )?(?:formal |rigorous |analytical )?proof|conclusively (?:establish\w*|demonstrat\w*|show\w*)|rigorously (?:establish\w*|deriv\w*|demonstrat\w*))\b/gi,
    (w,l,r)=>!/\b(?:may|might|could|perhaps|to be|still to be|remains? to be)\s+$/i.test(l)],
  ['experiment',/\b(?:experimentally (?:measur\w+|verif\w+|test\w+|demonstrat\w+|observ\w+|realiz\w+|confirm\w+|achiev\w+)|(?:measur\w+|verif\w+|test\w+|demonstrat\w+|observ\w+|confirm\w+|achiev\w+) experimentally|in (?:our|the) experiments?|our (?:experimental results|measurements)|we (?:also )?measured|experimental (?:observation|measurements?|demonstration|verification))\b/gi,
    (w,l,r)=>!/\b(?:will|propose\w*|future|can|feasible|may|could|might|plan\w*|simulat\w*|possible|would)\b[^,.;]{0,65}$/i.test(l)],
  ['continuum',/\b(?:continuously (?:tun\w+|adjust\w+|control\w+|var\w+|chang\w+|swe\w+)|continuous (?:control|range|tunability|variation|tuning))\b/gi]
];
const requireOld={
  experiment:/\b(?:simulat\w*|theor\w+|numerical\w*|calculat\w*|predict\w*|propos\w*|model\w*|could|feasible|possib\w+)\b/i,
  continuum:/\b(?:tun\w+|controll\w*|adjust\w+|var(?:y|ied|iable|ying)|sweep\w*|chang\w+|range)\b/i
};
function cues(s){
  const spans=new Map();
  for(const [key,re,ok] of rules){
    const h=hits(s,re,ok);
    if(h)spans.set(key,h);
  }
  return {spans,relation:inference(s)};
}
function compare(previous,current,x=cues(previous),y=cues(current)){
  const alerts=[];
  for(const [key,span] of y.spans)if(!x.spans.has(key)&&(!requireOld[key]||requireOld[key].test(previous))){
    if(key==='experiment'&&/\b(?:experimentally|we measur\w*|experimental (?:data|setup|results)|laboratory|observed in)\b/i.test(previous))continue;
    if(key==='proof'&&/\b(?:theorem|proof|prov(?:e|en|ed|es|ing))\b/i.test(previous)&&!/\b(?:not|cannot|no|without)\b/i.test(previous))continue;
    if(key==='priority'&&/\b(?:first|unprecedented)\b/i.test(previous))continue;
    alerts.push({key,span});
  }
  const a=x.relation,b=y.relation;
  if(a&&b&&!b.modal&&b.level>=2&&b.level>a.level)
    alerts.push({key:a.level===2?'certainty':'cause',span:b.span,was:a.span,before:a.level,after:b.level});
  return alerts;
}
module.exports={inference,cues,compare,kinds};
