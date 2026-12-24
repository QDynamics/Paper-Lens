'use strict';

// Sentence relations for navigation only. The physical event, the reason
// for interest in a topic and an asserted causal explanation are distinct.
const patterns={
  aim:/\b(?:purpose|objective|goal|research question|task|aims? (?:of|at|to)|seek to|attempt to|whether|how (?:can|does|to)|to (?:understand|test whether|investigate|determine|address|find out|assess whether)|(?:we|this (?:work|study)) (?:study|investigate|explore|address|examine|consider|focus on|ask|seek|analy[sz]e))\b/i,
  obstacle:/\b(?:obstacles?|disadvantages?|drawbacks?|shortcomings?|bottlenecks?|trade[- ]?offs?|limits? (?:the|their|its)|restrict\w* (?:the|their|its)|at the cost of|comes? at|suffer\w* from|challeng\w+|issue[s]? (?:for|in|with)|significant issues?|subject to|prohibitively|hamper\w*|hinder\w*|impractical|undesirable|poor (?:performance|stability|sensitivity|efficiency)|low (?:operating|efficiency|yield)|inadequate|limited by|constraint\w*)\b/i,
  missing:/\b(?:remains? (?:to be|a major|unresolved|unexplained|unknown|uncertain|unclear|elusive|unanswered)|untested|unexplored|not (?:yet |widely |fully |well |entirely )?(?:known|possible|understood|clear|explained|established|available|demonstrated|explored)|no (?:such |prior |systematic )?(?:data|consensus|information|evidence|solution|studies|method)|has (?:so far )?not (?:yet )?been|few (?:studies|experiments)|little is known|open question|still (?:unknown|unclear|an open)|unaddressed)\b/i,
  restriction:/\b(?:only (?:if|when|at|under|with|for)|need(?:s|ed)? (?:to|for)|(?:highly |strongly )?dependent on|subjected to|restricted to|requires?|can only|at most|must (?:be|have|maintain|preserve)|imposes?|limited (?:to|by)|susceptible to|not sufficient|cannot|less sensitive|reduced sensitivity|hard to|difficult\w*)\b/i,
  prior:/\b(?:it is (?:well )?known|is known (?:as|that|to(?! be)|how)|to date|in recent (?:years|decades|work)|in the past|since (?:the )?\d{4}|(?:demonstrated|reported|proposed|introduced|studied|shown) (?:in|by|previously)|(?:have|has) (?:recently |already |also )?(?:shown|found|led|presented|demonstrated|been|attracted)|is (?:commonly|often|typically|widely) used|(?:studies|reports|groups|experiments) (?:show|suggest|indicate|have)|well[- ]known|conventional (?:methods?|techniques?))\b/i,
  instrument:/\b(?:by (?:using|applying|measuring|comparing|collecting|analy[sz]ing|solving|simulating)|(?:measured|recorded|characteri[sz]ed|prepared|extracted|obtained|determined|studied|fabricated|implemented|evaluated|calculated|investigated) (?:with|by|using|on|via|through|under)|(?:are|is|were|was) (?:observed|tested|measured|investigated|fabricated|calculated|simulated|computed|prepared|studied|analy[sz]ed|performed|collected|applied|proposed|developed)|(?:we|authors) (?:also |first |then |further |experimentally |numerically |theoretically )?(?:use[ds]?|measure[ds]?|derive[ds]?|prepare[ds]?|build|built|fabricate[ds]?|investigate[ds]?|perform\w*|design\w*|propose[ds]?|construct\w*|calculate[ds]?|implement\w*|test\w*|compare[ds]?|collect\w*|compute[ds]?|simulate[ds]?|appl(?:y|ied)|combine[ds]?|employ\w*|obtain\w*|fit\w*)|via (?:a|an|the)|using (?:a|an|the|two|three)|(?:experimental|numerical|analytical|simulation) (?:approach|method|procedure|study|technique))\b/i,
  physical:/\b(?:coupling|oscillat\w*|propagat\w*|fluctuat\w*|interfere\w*|transition[s]?|scattering|polariz\w*|diffusion|reflec\w*|absorp\w+|emission|absorb\w*|confine\w*|relax\w+|excitat\w*|coheren\w+|interaction\w*|induct\w*|conduction|conversion|amplifi\w+|dissipation|modulation|transfer|dephas\w+|scatte\w+|displacement|deplet\w+|tunnell?\w*|recombination|attenuation|decay|dispersion|diffraction|noise|loss(?:es)?|resonan\w+|radiation)\b/i,
  process:/\b(?:suppress(?:es|ing)?|cancel(?:s|ling)?|convert(?:s|ing)?|scatter(?:s|ing)?|confine[sd]?|trap(?:s|ping)|emit(?:s|ting)?|absorbs?|interferes?|scatter[sd]?|reflects?|propagates?|transfer(?:s|ring)|modulates?|couples? (?:to|with|the)|hybridi[sz]\w*|mixes?|amplif(?:y|ies)|relaxes?|recombine[sd]?|filters?|split[s]? into|store[sd]? in|produce[sd]?|triggers?|generates?|arises?|originates?|counteracts?|induces?|enhances?|excites?|mediates?|shifts?|deflects?|reduces? (?:the|its)|act(?:s)? (?:as|on|in)|turns? into|relies? on|consists? (?:in|of)|operates? by|works? by|exploits?|makes? use of|(?:can|are|is) (?:be )?(?:transformed|converted|purified|separated|mapped|combined|transferred|confined|enhanced|amplified|generated|transmitted|trapped|absorbed|emitted)|by (?:fusing|joining|splitting|combining|coupling|modulating|switching|exciting|illuminating|separating|injecting|shifting|driving|filtering|placing|varying|replacing|returning))\b/i,
  causal:/\b(?:causes?|caused by|cause of|responsible for|gives? rise to|as a consequence of|(?:a |the )?result of|leads? to|results? (?:from|in)|because(?: of)?|due to|owing to|triggers?|stems? from|determines?|drives|induces?|creates?|thereby|so that|yields? (?:a|an|the)|generated (?:via|by)|created (?:via|by)|from which|is attributed to|(?:is|are|was|were|be|been)\s+(?:\w+ly\s+)?(?:activated|excited|formed|generated|driven|induced|controlled|affected|broadened|shifted|split|enhanced|mediated|reduced|constrained|amplified|caused|dominated|stabilized|triggered|suppressed|converted|confined|determined)\s+by)\b/i,
  bridge:/\b(?:arises? (?:when|from)|through (?:the|a|an|its)|relies on|accompanied by|plays? (?:a|an|the)|key role|takes? advantage of|(?:the )?principle (?:behind|of)|at the heart of|build on|account(?:s|ed)? for|can be explained|underlies?|underlying|allows? (?:a|the|us|for)|enables? (?:a|the|us)|therefore|in turn|as a result|which (?:can |then )?(?:affects?|prevents?|alters?|changes?|modifies?|makes?|provides?)|in which|whereby)\b/i,
  rationale:/\b(?:has attracted|wide range of applications|applications? (?:of|in|to)|promising|important (?:for|in)|candidate[s]? for|of (?:particular |great |considerable )?interest|attention|attractive|believed to|(?:central|important|hot) topic|potential (?:in|for|applications?)|open\w* (?:up )?(?:a|the) (?:new )?(?:avenue|possibility|path|way)|future|opportunities|progress in|commercial\w+)\b/i,
  condition:/\b(?:at (?:room temperature|low|high|ambient|cryogenic|fixed|zero|\d)|under|in (?:the )?(?:absence|presence|limit|regime|range|case|vicinity) of|for (?:a |an |the )?(?:given|specific|fixed|constant|different|various|selected|single|range|series|set)|between \d|over (?:the|a) (?:range|interval)|tested (?:under|with|on)|(?:only |especially |particularly )?when|provided that|assuming|at least|at most|within (?:the |a |an )?(?:range|sample|regime|band|domain|region|temperature|frequency|interval|\d)|in (?:a|the) (?:system|sample|device|platform|experiment|chip|study)|on (?:a|the) (?:sample|chip|device|platform)|using (?:an? |the )?(?:experimental|numerical)|for (?:all|each|both|every)|in (?:our|these) (?:experiments?|samples?|simulations?|systems?|measurements?))\b/i,
  reference:/\b(?:compared (?:to|with|against)|relative to|in comparison (?:to|with)|in contrast (?:to|with)|as (?:a |the )?(?:reference|baseline|benchmark|control)|as (?:large|small|high|low|fast|strong|accurate|efficient) as|benchmark(?:ed)? against|control (?:group|sample|condition|trial|arm|measurement)|whereas|(?:with|in the presence of) and without|(?:higher|lower|faster|larger|smaller|weaker|better|stronger|slower|different|greater|shorter|longer) than|(?:improvement|advantage) over|instead of|unlike|outperforms?|superior to|comparable to|against (?:a|the) (?:reference|standard))\b/i,
  contrast:/\b(?:while|in contrast|by contrast|on the other hand|in comparison|rather than|similarly|unlike|(?:one|other|former|latter) (?:case|curve|sample|panel|group)|with and without|(?:different|two|both|various|several) (?:values|configurations?|samples?|channels?|methods?|devices?|measurements?|temperatures?|wavelengths?|conditions?|voltages?|intensities|energies|frequencies|fields?|curves?|cases?|times?|traces?)|compared? (?:to|with)|respectively|either\b.{1,90}\bor|difference between|panels? [(]?[a-z][)]? (?:and|versus|to|vs))\b/i,
  inference:/\b(?:suggests?|attributed to|may (?:be|explain|indicate|reflect|result)|could (?:be|indicate|arise)|(?:can|could) be (?:understood|interpreted|explained)|consistent with|compatible with|indicates? (?:a|that|the|an)|implies? that|we (?:conclude|infer|speculate|attribute|interpret)|is necessary (?:for|to)|plausible explanation|is known to|as a consequence|this (?:means|implies|indicates|explains)|provides? evidence|implies? (?:a|an|the)|hence|therefore|confirms? (?:that|the))\b/i,
  outcome:/\b(?:we (?:find|found|observe[ds]?|achieve[ds]?|obtain(?:ed)?|show(?:ed)?|demonstrate[ds]?|reveal(?:ed)?|confirm(?:ed)?|establish(?:ed)?)|our (?:results?|measurements?|findings?|calculations?|simulations?|data) (?:also )?(?:show|demonstrate|confirm|reveal|indicate|suggest)|(?:results?|simulations?|experiments?|data|measurements?) (?:also )?(?:show|demonstrate|confirm|reveal|indicate|suggest)|(?:found|observed|shown|demonstrated) (?:that|to)|yield(?:s|ed)?|reach(?:es|ed)?|exceed(?:s|ed)?|(?:is|was|were|are) (?:obtained|achieved|observed|found)|improves?|outperforms?|increased? (?:by|from|to)|decreased? (?:by|from|to)|reduced? (?:by|from|to))\b/i
};
function relations(s){
  const r={};
  for(const [k,p] of Object.entries(patterns))r[k]=p.exec(s.plain);
  const t=s.plain;
  r.noun=/\b(?:coupled (?:to|with)|emitted|entangled|in the (?:field|area) of|generation and detection|role of|is a|are a|features?|properties|applications?)\b/i.test(t);
  r.bound=/\b(?:less|more|better|greater|higher|lower|fewer) than\s+(?:\d|one|two|three|a single)/i.test(t);
  r.diagram=/\b(?:denote|represent|stand for|symbols?|label(?:ed|led|s)?)\b/i.test(t);
  r.nominalDrive=/\b(?:the|an?|microwave|external|weak|strong|applied|optical|coherent|periodic) drive\b/i.test(t)&&!r.causal;
  r.previousStudy=/\b(?:previous|prior|earlier|recent|past)\s+(?:reports?|studies|experiments?|work|results?|measurements?|attempts?)\b/i.exec(t);
  r.established=/\b(?:is|was|are|were|has|have|give|allows?|demonstrat\w*)\b/i.test(t);
  r.caution=/\b(?:possible|possibly|hypothes\w*|could|can|may|might|would|likely|as if|expected|suggest\w+|should|assum\w+|do(?:es)? not|cannot|no evidence|uncertain)\b/i.test(t);
  r.cost=/\b(?:only|requires?|expensive|slow|irreducible|unavailable|degrades?|errors?|poor|detrimental|limited|restrict\w*|suffer\w*|unstable|not possible|risk|negligible|insufficient)\b/i.test(t);
  return r;
}

function adjust(role,s,x,r,score,i,n){
  const late=i>=Math.floor(n*.4),early=i<Math.ceil(n*.5);
  const own=x.own&&!x.past,context=x.source||x.past||r.prior;
  const prior=x.past&&!x.own||r.prior&&!x.own;
  const prospect=r.rationale||x.outlook&&!/\bwill (?:show|demonstrate|be shown)\b/i.test(s.plain);
  const uncertain=/\b(?:might|may|could|possible|suggests?)\b/i.test(s.plain);
  const result=r.outcome||x.result;
  const boost=(v,amt=1)=>v?amt:0;
  // The independent baseline remains available on all roles. An extra
  // candidate requires evidence for this role, never position alone.
  switch(role){
    case 'Question':
      if(r.missing||r.aim||r.obstacle&&early&&(!x.result||x.gap))
        return 5+boost(early)+boost(r.missing||r.obstacle&&x.gap,2)+boost(s.plain.includes('?'),2)-boost(x.outlook,2);
      if(early&&x.contribution&&/\b(?:question|difficulty|challenge|constraint|need to|aims? to)\b/i.test(s.plain))return Math.max(score,3);
      return score;
    case 'Method':
      if(!score&&!r.instrument)return 0;
      return Math.max(3,score)+boost(r.instrument,2)+boost(r.instrument&&own)+boost(x.procedure)
        -boost(prior||prospect||uncertain&&!own,2)-boost(!own&&!r.instrument&&!x.procedure&&r.caution);
    case 'Mechanism':{
      if(/\bgenerated by\b/i.test(s.plain)&&!r.physical&&!r.process&&/\b(?:random|probability|distribution|ensemble)\b/i.test(s.plain))return 0;
      if((r.missing||/\bwhether\b/i.test(s.plain))&&!r.causal)return 0;
      if(!r.causal&&!r.process&&(r.nominalDrive||!x.effect&&r.restriction))return 0;
      const link=r.causal||x.effect||r.process||r.bridge&&r.physical;
      const physical=r.physical||x.physical;
      const action=r.process&&!r.diagram;
      const reason=r.rationale&&!(action&&physical);
      if(!score&&!link)return 0;
      if(reason&&(!r.physical||!r.causal)&&!action)return 0;
      if(!link&&(r.noun||x.outlook||r.rationale||r.obstacle)&&!x.direct)return 0;
      const base=link?4:score;
      return base+boost(r.causal||x.effect,2)+boost(action,2)+boost(link&&physical,2)+boost(link&&r.bridge)+boost(r.causal&&x.unit)-boost(r.causal&&!physical&&r.caution)
        +boost(link&&r.aim&&!x.outlook)-boost(reason,4)-boost(x.definition&&!action)
        -boost(x.outlook&&!r.causal,2)-boost(x.procedure&&!action)-boost(x.negation&&!r.physical&&!r.process);
    }
    case 'Prior work':
      if(r.previousStudy&&!own)return Math.max(score,6)+boost(x.source);
      if(r.prior&&r.rationale&&!x.source)return 3;
      if(r.prior&&!own)return Math.max(5,score)+boost(x.source)+boost(early);
      return score+boost(score&&x.source&&prior)-boost(score&&own&&!x.source);
    case 'Gap':
      if(r.missing&&/\bnot possible\b/i.test(s.plain)&&!r.obstacle&&!x.past)return Math.max(3,score);
      if(r.missing)return 8+boost(r.obstacle)+boost(s.plain.includes('?'));
      if(r.obstacle&&!x.contribution&&!r.rationale)return Math.max(4,score)+boost(r.cost||x.gap);
      if(r.restriction&&r.cost&&!r.rationale&&!x.contribution)return Math.max(3,score);
      if(!r.cost&&!r.obstacle&&/\b(?:lacking|lack of)\b/i.test(s.plain)&&r.causal)return 0;
      return score-boost(x.contribution&&!x.gap);
    case 'Limitation':
      if(r.obstacle||r.restriction)return Math.max(score,3)+boost(r.restriction)+boost(r.restriction&&/\b(?:must|limited|restricted|only)\b/i.test(s.plain))+boost(r.cost)+boost(r.obstacle&&r.restriction)+boost(x.unit&&r.cost);
      if(r.missing)return Math.max(score,4);
      if(!r.cost&&/\b(?:lacking|lack of)\b/i.test(s.plain)&&r.causal)return 0;
      return score;
    case 'Contribution':
      return score?score+boost(r.instrument||r.outcome)+boost(!context)-boost(prior,2):0;
    case 'Baseline':
      if(x.axis)return 0;
      if(r.reference&&!r.bound)return Math.max(score,6)+boost(result)+boost(x.unit);
      if(r.bound&&!r.reference&&!x.unit)return Math.max(0,score-3);
      if(!score&&r.contrast&&!r.diagram&&(!x.outlook||context))return 3+boost(result);
      if(!score&&r.obstacle&&early&&x.domain&&!r.rationale&&!x.result&&!own)return 3;
      return score;
    case 'Scope':
      if(!score&&!r.condition)return 0;
      return Math.max(score,3)+boost(r.condition,2)+boost(own&&x.domain)+boost(x.unit&&result)
        -boost(prior||r.rationale||x.outlook,2)-boost(x.definition);
    case 'Result':
      if(!score&&!r.outcome)return 0;
      return Math.max(3,score)+boost(r.outcome,2)+boost(result&&x.measured)
        -boost((prospect||uncertain&&!own)&&!x.measured,3)-boost(prior)-boost(r.aim&&!r.outcome);
    case 'Quantitative result':
      if(x.count&&r.bound&&result&&!x.procedure)return Math.max(score,4);
      return score+boost(score&&r.outcome)-boost(score&&prior);
    case 'Observation':
      if(x.definition||r.diagram&&!x.observe&&!x.measured)return 0;
      return score+boost(score&&r.outcome)-boost(score&&r.rationale,2)-boost(score&&x.negation&&!x.ref,2);
    case 'Comparison':
      if(x.axis)return 0;
      if(r.diagram&&!r.reference&&!x.comparisonValue&&/\brespectively\b/i.test(s.plain))return 0;
      if(!score&&!r.reference&&!r.contrast)return 0;
      return Math.max(score,3)+boost(r.reference,2)+boost(r.contrast&&x.ref)+boost(r.contrast&&x.unit)
        -boost(r.bound&&!x.comparisonValue)-boost(s.quantities.length===1&&!r.reference&&!x.ref&&!r.contrast);
    case 'Interpretation':
      if(r.inference)return Math.max(4,score)+2+boost(late)+boost(x.mechanism);
      return score+boost(score&&r.causal)-boost(score&&x.definition);
    case 'Causal claim':
      if(r.caution||x.negation||r.nominalDrive)return 0;
      if(r.causal&&r.established&&/\b(?:activated|generated|excited|formed|created|converted|confined)\s+(?:via|by)\b/i.test(s.plain))return Math.max(4,score);
      if(r.causal&&/\b(?:creates|causes|triggers|drives|generates)\b/i.test(s.plain)&&!r.rationale)return Math.max(4,score);
      return score;
    default:return score;
  }
}
const priorities={
  Question:['missing','aim','obstacle'],Method:['instrument'],Mechanism:['causal','process','bridge','physical'],
  'Prior work':['previousStudy','prior'],Gap:['missing','obstacle','restriction'],Limitation:['restriction','obstacle','missing'],
  Contribution:['aim','outcome','instrument'],Baseline:['reference','contrast'],Scope:['condition'],
  Result:['outcome'],'Quantitative result':['outcome'],Observation:['outcome'],
  Comparison:['reference','contrast'],Interpretation:['inference','causal'],'Causal claim':['causal']
};
const reasons={
  aim:'Objective or question',missing:'Stated uncertainty',obstacle:'Constraint or trade-off',
  restriction:'Restriction or prerequisite',previousStudy:'Earlier research',prior:'Earlier research',instrument:'Procedure or apparatus',
  causal:'Proposed link between events',process:'Physical action or change',bridge:'Link between steps',
  physical:'Physical process named',condition:'Regime or condition',reference:'Reference for a comparison',
  contrast:'Two cases or settings',inference:'Interpretation of evidence',outcome:'Report of a result'
};
// Map normalized character offsets back to the original UTF-16 range. Skip
// inline commands, formulae and comments even if they contain the same cue.
function toSource(s,masked,m){
  if(!m||!masked||typeof m.index!=='number')return null;
  const end=m.index+m[0].length;
  const v=masked.slice(s.start,s.end);
  let offset=0,start=-1;
  for(const token of v.matchAll(/\S+/gu)){
    const tail=offset+token[0].length;
    if(m.index>=offset&&m.index<tail)start=token.index+m.index-offset;
    if(start>=0&&end<=tail){
      const last=token.index+end-offset;
      const raw=s.text.slice(start,last);
      if(raw.replace(/\s+/g,' ')!==m[0])return null;
      return {start:s.start+start,end:s.start+last};
    }
    offset=tail+1;
  }
  return null;
}
function explain(role,s,r,masked,fallback){
  const name=priorities[role]?.find(k=>r[k]);
  const cue=name&&r[name]||fallback.match;
  const focus=toSource(s,masked,cue);
  const reason=name?reasons[name]:fallback.reason;
  return {sentence:s.id,reason,focus:focus?'cue':'sentence',start:focus?.start??s.start,end:focus?.end??s.end};
}
module.exports={relations,adjust,explain};
