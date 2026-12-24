'use strict';
const {relations,adjust,explain}=require('./reading-links');
// A reader's index, independent of origin scores and evidence verdicts.
// Each suggestion keeps its sentence ID and a recoverable reason. A question
// can remain unanswered. Section position only breaks weak ties.
const cues={
  question:/\?|\b(?:need(?:s)? to|whether|question|difficult\w*|problem|hard to|challeng\w*|long-standing|not (?:yet |well )?(?:known|established|evaluated|understood|available)|remains? (?:unknown|open|unclear)|unresolved|yet to be|must (?:be|identify|explain|distinguish)|require[sd]?|aim(?:s)? (?:of|to)|important (?:issue|task)|limited by|motivat\w*|intractable|bottleneck)\b/i,
  past:/\b(?:previous\w*|past (?:work|stud\w+)|earlier|recent(?:ly)?|prior|already|traditionally|historically|current(?:ly)?|commonly|widely|well[- ](?:known|established)|long been|so far|standard|conventional|in the literature|studies have|has been|have been|was proposed|reported by|et al)\b/i,
  gap:/\b(?:unresolved|yet to|so far only|still (?:a|an|remain\w*)|elusive|limited|limitation\w*|challeng\w*|lacks?|lack of|ambiguity|not (?:yet |currently |well |readily )?(?:known|available|evaluated|understood|possible|been|clear)|unknown|unexplained|open (?:issue|problem|question)|remains? (?:unclear|difficult|a problem|to be)|intractable|hard to|difficult\w*|few (?:reports|studies)|insufficient|cannot|unable|costly|unavailable|must be (?:resolved|addressed)|does not (?:allow|resolve|distinguish|explain)|indistinguishable|paucity)\b/i,
  limitation:/\b(?:only|limited|limiting|limitations?|requires?|restricted|assum\w*|insufficient|bound(?:ed)?|slower|constraint\w*|challenge\w*|challenging|intractable|cannot|fail\w*|unsuitable|indistinguishable|unavailable|valid (?:if|when|for)|in the (?:case|limit) of|depends? on|based on the (?:constancy|assumption)|sensitive to|inaccessible|prevent\w*)\b/i,
  method:/\b(?:we|the authors|our (?:study|procedure|approach|method))\b.{0,50}\b(?:adopt\w*|appl\w+|calculat\w+|estimat\w+|record\w*|collect\w*|fit\w*|correlat\w*|combin\w+|employ\w*|prepar\w*|desig\w+|test\w*|us(?:e|ed|ing)|compare\w*|measur\w+|assess\w*|develop\w*|perform\w*|implement\w*|introduc\w*|model\w*|construct\w*|deriv\w+|simulat\w+)\b|\b(?:using|via|by means of|was used|were used|was performed|were asked|based on|protocol|technique|apparatus|procedure|method|analysis of|combin\w+|implement\w+|experiment\w* verif\w+)\b/i,
  mechanism:/\b(?:because|caused by|causes?|originates? from|due to|resulting (?:in|from)|as a result of|arise[sn]? from|accounts? for|leads? to|couples?|interfere\w*|entangle[sd]?|emit[st]?|suppresses?|cancels?|filters?|decoupl\w*|overlap\w*|induces?|enhances?|constrain\w*|enables?|mediates?|through (?:the )?(?:coupl\w*|interaction|interference)|converts?|tracks?|proportion\w+|mechanism\w*|separates?|interact\w*|tuned? to|driv(?:e|en) by|depend\w* on)\b/i,
  baseline:/\b(?:compar(?:e|ed|ing|able|ison)|baseline|relative to|reference|control[s]?|against|versus|vs\.?|compared with|than|improvement over|incremental (?:to|over)|in contrast to|with and without|over (?:the )?(?:standard|conventional|previous))\b/i,
  result:/\b(?:show(?:s|n|ed)?|find|found|observ(?:e|ed|es|ation)|achiev\w+|reach\w*|demonstrat\w+|report(?:ed|s)?|result(?:s|ed)?|yield(?:s|ed)?|obtain(?:s|ed)?|present\w*|confirm\w*|exceed\w*|establish\w*|record(?:ed|s)?|reduc\w*|increase\w*|decrease\w*|improv\w*|outperform\w*|predict\w+|estimated|measured|verify|verified|higher|lower|faster|detected|calculated|reveal\w*)\b/i,
  scope:/\b(?:in the (?:case|limit|absence|presence) of|in (?:a |the )?(?:weak|strong|low|high|short|long|finite|large|small)[- ]|valid for|restricted to|under|provided|assuming|only when|for (?:all|each|fixed|both|[0-9]+)|at (?:fixed|least|most|a temperature|a frequency|a rate|\d)|up to|over (?:a |the )?range|within|tested (?:on|at|under)|on (?:a |the )?(?:device|chip|platform)|when|unless|in simulations?|numerical|experimental(?:ly)?|if)\b/i,
  contribution:/\b(?:here[,]? we|in (?:this|the present) (?:paper|work|study)|this (?:paper|work|study) (?:will |aims? to )?|our (?:contribution|work|method|approach|main result)|we (?:present|introduce|propose|show|find|derive|report|establish|resolve|develop|demonstrate|design|provide|implement|address|overcome|investigate|use)|the aim of this)\b/i,
  observe:/\b(?:shown|shows?|presents?|plots?|displays?|illustrates?|observ\w+|measured|obtained|found|one can see|increas\w*|decreas\w*|rise[sn]?|falls?|declin\w*|remain\w*|is visible|is plotted|approaches|saturates?|tends to|equal to|maximum|minimum|peaks?|ranked|values?)\b/i,
  compare:/\b(?:compared|relative to|comparison|lower|higher|smaller|greater|larger|less|more|stronger|weaker|exceed\w*|than|versus|vs\.?|advantage over|difference|respectively|in contrast|whereas|order of magnitude|ratio|highest|lowest|reduces? by|from \d.{0,24} to \d)\b/i,
  explain:/\b(?:interpre\w+|indicat\w*|impl(?:y|ies|ied)|explains?|suggest\w*|consistent with|likely|probably|attribut\w*|evidence for|might|may (?:reflect|indicate|arise|also|be)|could (?:be|reflect|explain|arise|also)|acts? as|thus|therefore|hence|as a result|can be understood)\b/i,
  cause:/\b(?:causes?|caused by|is due to|is responsible for|leads? to|results? (?:from|in)|enables?|establish\w+|proves?|confirms?|demonstrates? that|rules? out)\b/i
};
// Scientific writing often puts the mechanism or limiting condition in
// a passive construction. Keep these cues distinct from authorship tests.
const relation={
  study:/\b(?:we (?:study|address|seek|investigate|explore|examine|analy[sz]e)|our goal|aim to|objective of|motivated by|to understand|to determine|aim at|to identify)\b/i,
  constraint:/\b(?:not sensitive|not possible|not have enough|do not have|not sufficiently|unable to|not readily|remains? (?:a |an )?(?:challenge|question)|still in question|has (?:prevented|hindered)|prevents?|hinders?|scarce|lack\w*|fails? to|beyond the reach|necessary condition|requires?|inaccessible|difficulty|shortcoming\w*)\b/i,
  beyond:/\b(?:not sensitive|do not have enough|not sufficiently|not at all|not possible|unsolved|prevents?|scarce|lack\w*|beyond the reach|still in question|unexplored|need to be|inefficient|at the expense of)\b/i,
  domain:/\b(?:in|on|at|using|with|for|under|within)\b[^.;]{1,65}\b(?:arrays?|platforms?|chips?|qubits?|spin chains?|lattices?|atoms?|circuits?|cavit(?:y|ies)|detectors?|waveguides?|states?|systems?|samples?|materials?|regimes?|devices?|solutions?|contacts?|resonators?|nanostructures?|photons?|films?|oscillators?|gases|temperatures?|fields?|wavelengths?|protocols?|computers?|magnets?|pulses?|frequencies|ensembles?|assumptions?)\b/i,
  relative:/\b(?:similar|dissimilar|difference|distinct|closest|incompatible|identical|same|respectively|larger|smaller|higher|lower|stronger|weaker|faster|slower|largest|smallest|closest|biggest|unlike|whereas|in contrast|competing|different|instead of|in place of|advantage over|alternative|exceeds?|surpasses?|outperform\w*|more than|less than|two cases|the other|both .{1,30} and|on (?:either|both) sides)\b/i,
  previous:/\b(?:earlier|previous|prior|conventional|existing|standard|currently available|in common use|traditional)\b.{0,65}\b(?:techniques?|experiments?|studies|protocols?|methods?|limits?|work|systems?|approaches?|devices?)\b/i,
  effect:/\b(?:gives? rise to|brought about by|can be traced to|ascribed to|owing to|because (?:of )?|determines?|governs?|stems? from|is set by|is driven by|converts?|leads? to|facilitates?|prevents?|due to|depends? (?:strongly |weakly )?(?:up)?on|(?:is|are|was|were|be|been)\s+(?:\w+ly\s+)?(?:driven|suppressed|limited|determined|induced|controlled|affected|broadened|shifted|split|enhanced|mediated|reduced|constrained|amplified|set|generated|caused|removed|dominated|explained|stabilized|triggered)\s+by|in turn|arising from)\b/i,
  mechanism:/\b(?:induc\w*|coupl\w*|modulat\w*|transduc\w*|emit\w*|emission|relaxation|decoherence|resonance|interfer\w*|scattering|relies? on|exploit\w*|allows? (?:us |for |the )|opens? (?:up )?a|mixes?|transfers?|counteracts?|generates?|attenuates?|protects?|in turn|process in which|emerges?|switching|acts? (?:as|on)|converted to)\b/i,
  interpret:/\b(?:is (?:consistent|compatible) with|plausible|corresponds? to|understood as|apparently|is expected|here we assume|we infer|we conclude|on this basis|indirect|would imply|would mean|hypothes\w*|supports? (?:our|the|an?)|fits? (?:a|the)|provides?|enabling|can (?:cause|lead|indicate|explain|result)|so that|as a consequence|ascribed|suggest\w*|depends? (?:upon|on)|account for)\b/i
};
function indicators(s){
  const x={};
  for(const [key,pattern] of Object.entries(cues))x[key]=pattern.test(s.plain);
  for(const [key,pattern] of Object.entries(relation))x[key==='mechanism'?'physical':key]=pattern.test(s.plain);
  x.own=/\b(?:we|our|the authors|here|this (?:study|work|paper))\b/i.test(s.plain);
  x.source=!!s.citations.length||/\[(?:\s|,|–|-)*\]|\((?:\s|,|–|-)*\)/.test(s.plain);
  x.ref=s.refs.some(r=>['table','figure'].includes(r.kind))||s.kind==='caption';
  x.num=!!s.quantities.length;
  x.unit=s.quantities.some(q=>q.unit);
  x.procedure=/\b(?:performed|included|enrolled|particip\w*|consecutive|retrospective\w*|set to|acquired|collected|from \d+ (?:trials|patients|devices)|were excluded|were (?:asked|tested|studied))\b/i.test(s.plain);
  x.count=/\b(?:one|two|three|four|five|six|seven|eight|nine|ten|hundred|thousand|\d+)\b.{0,19}\b(?:samples?|devices?|sessions?|trials?|years?|people|photons?|qubits?|states?|modes?|subjects?|patients?|volunteers?|groups?)\b/i.test(s.plain);
  x.comparisonValue=/\b(?:from|between)\s+\d.{0,30}\b(?:to|and)\b[^.]{0,10}\d/i.test(s.text);
  x.negation=/\b(?:not|could|might|may|would|can|cannot|never|whether|possibly|presumably|suggest\w*|suspect\w*|likely|perhaps|tentative\w*|unclear|consistent with|hypothesi\w*)\b/i.test(s.plain);
  x.outlook=/\b(?:can (?:lead|inspire|facilitate|aid|enable)|potential|promis\w+|future|will|would|might|could (?:be|lead))\b/i.test(s.plain);
  const prose=s.plain;
  // Association and a common coordinate axis are weaker than a causal
  // assertion and a comparison between two scientific objects.
  x.direct=/\b(?:causes|caused by|cause of|responsible for|gives? rise to|drives?|proves?|leads? to|results? (?:from|in)|induces?|due to|owing to|because of|determines|thereby|triggers?|rules? out|is attributed to|(?:is|are|was|were|been)\s+(?:\w+ly\s+)?(?:driven|induced|controlled|affected|broadened|shifted|split|enhanced|mediated|reduced|constrained|amplified|caused|dominated|stabilized|triggered|suppressed)\s+by)\b/i.test(prose);
  x.definition=/\b(?:is defined as|are defined as|is described by|is given by|denote[s]? by|is characterized by|we define|is called)\b/i.test(prose);
  x.axis=/\b(?:plot\w*|shows?|depict\w*|axis|axes)\b.{0,90}\b(?:versus|vs\.?)\b/i.test(prose)&&!/\b(?:higher|lower|larger|smaller|differ\w*|compared)\b/i.test(prose);
  if(/\b(?:both|same|different)\b/i.test(prose)&&!/\b(?:distinct|two|other|between|than|from|compared|similar|as (?:for|that|in|the)|unlike|instead of|whereas)\b/i.test(prose))x.relative=false;
  if(/\bcontrol\b/i.test(prose)&&!/\b(?:control (?:group|sample|condition|experiment|trace|arm|measurement|data|case)|as (?:a |the )?control|control[s]? (?:and|or|were|subjects?)|baseline|against|compared|than|relative to)\b/i.test(prose))x.baseline=false;
  if(/\ball[- ]cause\b/i.test(prose)&&!x.direct)x.mechanism=x.cause=false;
  if(/\b(?:diagnos\w*|clinical|medical|imaging|surveys?)\b/i.test(prose)&&!x.direct&&!x.effect&&!/\b(?:coupl\w*|mediates?|arises?|effect of|because|activation|feedback|signaling)\b/i.test(prose))x.mechanism=x.physical=false;
  if(/\ballows? us to (?:determine|classify|compute|calculate|derive|study|measure|estimate)\b/i.test(prose)&&!x.mechanism&&!x.effect)x.physical=false;
  x.measured=x.num&&s.quantities.some(q=>!/\b[A-Za-z]\s*$/.test(s.text.slice(Math.max(0,q.start-s.start-5),q.start-s.start))||q.unit);
  if(/\b(?:patients?|participants?|subjects?|volunteers?)\b/i.test(prose)&&!x.unit&&!/\b(?:died|difference|improved|survived|increased|decreased|recovered|positive|negative|achieved)\b/i.test(prose))x.measured=false;
  return x;
}
function weight(role,s,x,i,n){
  const early=i<Math.ceil(n*.45),late=i>=Math.floor(n*.4);
  switch(role){
    case 'Question':return x.question||x.gap||x.beyond||x.study||s.plain.includes('?')?3+early+x.gap+x.beyond+2*Number(s.plain.includes('?'))-Number(x.outlook):0;
    case 'Method':return x.method||x.procedure?3+x.own+x.procedure+Number(x.method&&x.procedure)-Number(x.past)-Number(x.outlook):0;
    case 'Mechanism':return x.mechanism||x.physical||x.effect||s.roles.includes('Mechanism')?3+x.mechanism+2*x.effect+Number(/\b(?:because|by |due to|leads? to|results? in)\b/i.test(s.plain))+Number(x.own&&!x.past)-Number(x.outlook):0;
    case 'Baseline':return x.baseline||x.previous||x.relative&&!x.outlook||x.beyond&&early?3+x.compare+x.previous+Number(x.relative&&x.result)+2*Number(/\b(?:compared|than|versus|against|relative to|benchmark)\b/i.test(s.plain))-Number(x.outlook):0;
    case 'Scope':return x.scope||x.count||x.domain||s.conditions.length?3+x.scope+x.count+Number(x.unit&&late)+Number(s.conditions.length>0)+x.domain+Number(x.domain&&(x.own||x.result))-Number(x.outlook):0;
    case 'Quantitative result':return x.measured&&(!x.procedure||x.result&&!x.method)&&(x.result||x.unit||x.compare||x.count)?3+x.unit+x.result+late+x.compare-Number(x.outlook):0;
    case 'Result':return x.result||x.unit&&late||x.own&&x.method?3+late+x.own+x.result+x.unit+x.compare-2*Number(x.outlook)-Number(x.procedure)-Number(x.past&&!x.own):0;
    case 'Prior work':return x.past||x.source?3+x.past+x.source+early-Number(x.own):0;
    case 'Gap':return x.gap||x.beyond||s.plain.includes('?')?3+x.gap+x.limitation+x.constraint+Number(s.plain.includes('?')):0;
    case 'Limitation':return x.limitation||x.gap||x.constraint?3+x.limitation+x.gap+x.constraint:0;
    case 'Contribution':return x.contribution?3+late+x.own+x.method+Number(x.result):0;
    case 'Observation':return x.observe||x.ref||x.measured&&!x.definition?3+x.ref+x.observe+x.unit+x.num-Number(x.explain&&!x.num):0;
    case 'Comparison':return !x.axis&&(x.compare||x.relative||x.comparisonValue)?3+x.num+x.ref+x.unit+Number(x.comparisonValue)+x.relative:0;
    case 'Interpretation':return x.explain||x.interpret||x.effect?3+x.mechanism+late+x.explain+x.effect:0;
    case 'Causal claim':return x.direct&&!x.negation?3+x.mechanism+x.effect:0;
    default:return 0;
  }
}
const basis={
  Question:['question','gap','beyond','study'],Method:['method'],Mechanism:['effect','mechanism','physical'],
  Baseline:['baseline','previous','relative','beyond'],Scope:['scope','domain'],Result:['result','method'],
  'Quantitative result':['result','compare'],'Prior work':['past','previous'],Gap:['gap','beyond'],
  Limitation:['limitation','constraint','gap'],Contribution:['contribution'],Observation:['observe'],
  Comparison:['compare','relative'],Interpretation:['explain','effect','interpret'],'Causal claim':['effect','cause']
};
function basisFor(role,s){
  for(const key of basis[role]||[]){
    const re=key==='physical'?relation.mechanism:cues[key]||relation[key];
    const hit=re?.exec(s.plain);
    if(hit)return {match:hit,reason:'Wording for '+role.toLowerCase()};
  }
  if(role==='Prior work'&&s.citations.length)return {reason:'Citation'};
  if(role==='Scope'&&s.conditions.length)return {reason:'Explicit qualifier'};
  if(role==='Observation'&&s.refs.length)return {reason:'Figure or table reference'};
  if(s.quantities.length&&['Quantitative result','Result','Scope','Observation','Comparison'].includes(role))return {reason:'Reported quantity'};
  return {reason:'Sentence structure and wording'};
}
function reading(lines,questions,masked){
  const candidates=lines.map((s,i)=>({s,i,x:indicators(s),r:relations(s)}));
  return questions.map(([role,prompt])=>{
    const sorted=candidates.map(({s,i,x,r})=>{
      const base=weight(role,s,x,i,lines.length);
      return {s,r,match:adjust(role,s,x,r,base,i,lines.length)};
    })
      .filter(v=>v.match>=3).sort((a,b)=>b.match-a.match||a.s.id-b.s.id);
    const clues=sorted.slice(0,3).map(({s,r})=>explain(role,s,r,masked,basisFor(role,s)));
    const basis=clues.map(c=>c.reason+(c.focus==='cue'?' · “'+masked.slice(c.start,c.end).replace(/\s+/g,' ').slice(0,66)+'”':''));
    return {role,prompt,ids:sorted.map(v=>v.s.id),basis,clues};
  });
}
module.exports={reading};
