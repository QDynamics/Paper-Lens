'use strict';

const {checkFigures,trend}=require('./figures');
const {reading}=require('./reading');
const {trace}=require('./trace');
const {checkValues}=require('./claims');
const {quantities,sequence,compare,countWord,numberWords,display,withUnit,compatible}=require('./quantities');

const location=(r,label)=>({start:r.start,end:r.end,label});
const matchRange=(s,m)=>({start:s.start+m.index,end:s.start+m.index+m[0].length});
const stop=new Set(('the also that this these those only each both from with into over between their our its have has had been were was would should could can may are for and how which under than other using use used show shows shown find found given but because about when where whether study work paper here demonstrate present observations data values compared relative below above results result with after before then first second all when more less than several experiments experiment experimental measured measurement measurements observed simulation simulations simulated approach proposed obtained performed report reports case cases point points estimated test tests new method methods figure table').split(' '));
const stem=w=>w.toLowerCase().replace(/ies$/,'y').replace(/(ss|sh|ch|x|z)es$/,'$1')
  .replace(/(?<![siu])s$/,'').replace(/(?:ing|ed)$/,'');
function terms(text){
  return [...new Set((text.toLowerCase().match(/[a-z]{3,}/g)||[]).filter(w=>!stop.has(w)).map(stem).filter(w=>w.length>=3))];
}
const shared=(a,b)=>a.filter(w=>b.includes(w));
const ruleSet=[
  ['Question',/\?|\b(?:whether|must (?:distinguish|resolve|detect|separate|determine)|aim(?:s)? to|need(?:s)? to|question|how (?:can|does|to|the)|challenge|problem|goal|difficult|remains? (?:unknown|unclear|open))\b/i],
  ['Prior work',/\b(?:previous(?:ly)?|earlier|prior|existing|conventional|established|so far|standard|traditionally|recent (?:work|studies)|has been|have been)\b/i],
  ['Gap',/\b(?:unclear|unresolved|open question|unknown|not yet|cannot|fails? to|can not|remain(?:s)? (?:a |an )?(?:challenge|open|unexplained|elusive|difficult)|insufficient|unable to|lacks?|limited by|ambiguity|difficult to|do(?:es)? not (?:distinguish|resolve|establish|separate|identify|explain|account))\b/i],
  ['Method',/\b(?:us(?:e|ed|ing)|measur(?:e|ed|ing)|estimat(?:e|ed|ing)|model(?:led|ed)?|fit(?:ted|ting)?|calibrat\w*|simulat\w*|develop\w*|introduc\w*|calculat\w*|deriv\w*|comput\w*|protocol|sampled|apply|applied|extract\w*|compar(?:e|ed|ing)|record(?:ed|ing)?|monitor(?:ed|ing)?)\b/i],
  ['Mechanism',/\b(?:because|caus\w+|due to|arise[sn]? from|originat\w+|by (?:coupl|separat|remov|suppress|isolat|switch|filter|rotat|modulat|reject|cancel)\w+|suppress\w*|cancel\w*|couples?|decouples?|separates?|filters?|constrains?|tracks?|driven by|leads? to|accounts? for|in turn|mechanism|enhances?|improves? sensitivity|sensitive to)\b/i],
  ['Baseline',/\b(?:baseline|compared (?:with|to)|relative to|reference|control|against|versus|without|than|instead of|benchmark|conventional|prior method)\b/i],
  ['Contribution',/\b(?:we (?:present|introduce|propose|show|find|derive|report|establish|resolve|develop|demonstrate|measure|estimate|design|identify|provide)|in this (?:paper|work|study)|here we|this work|our (?:results|method|contribution|approach)|to (?:overcome|resolve|address|separate|distinguish))\b/i],
  ['Result',/\b(?:find|found|observe[ds]?|obtain(?:s|ed)?|result[s]?|show(?:s|ed)?|achieve[sd]?|yield(?:s|ed)?|improve[sd]?|increase[sd]?|reduce[sd]?|fall[sn]?|drop[sp]?|decrease[sd]?|below|above|exceed(?:s|ed)?|reach(?:es|ed)?|retains?)\b/i],
  ['Scope',/\b(?:under|when|if|within|only|unless|assuming|provided|restricted to|limited to|simulat\w+|in the limit|for (?:a |the |fixed |all |each |\d+ )|at (?:a |the |fixed |most |least )|range|up to|without|test (?:case|sample)s?)\b/i],
  ['Limitation',/\b(?:cannot|limitation|limited|could also|may also|alternative|uncertain|not (?:established|determined|measured|ruled out|excluded)|only if|however|requires?|subject to|insufficient)\b/i],
  ['Interpretation',/\b(?:consistent with|suggests?|suggested|implies|indicates?|evidence for|attribut\w+|might|could explain|may reflect|likely|interpre\w+)\b/i],
  ['Causal claim',/\b(?:causes?|caused|confirms?|establishes?|proves?|due to|responsible for|rules? out|demonstrates? that|results? from)\b/i]
];
function roles(s){
  const out=ruleSet.filter(([,re])=>re.test(s.text)).map(([name])=>name);
  if(s.citations.length&&!out.includes('Prior work'))out.push('Prior work');
  if(s.quantities.length){
    out.push('Quantity');
    if(out.includes('Result')||s.quantities.some(q=>q.unit)&&!out.includes('Method'))out.push('Quantitative result');
  }
  if(s.refs.some(r=>/figure|table/.test(r.kind))||s.kind==='caption'){
    out.push(trend(s.text)?'Observation':'Figure context');
    if(s.quantities.length||/than|compared/i.test(s.text))out.push('Comparison');
  }
  return [...new Set(out)];
}
const has=(s,role)=>s.roles.includes(role);

function checkContext(doc,emit){
  const pointers=/^(?:(?:to (?:address|overcome|avoid|resolve|remove|explain|test|solve|circumvent|tackle)|because of|in spite of|given|despite|owing to|due to|in view of|under|from|for|with|by)\s+)?(?:this|these|such|that|those)\s+(?:ambiguity|degeneracy|limitation|issue|problem|constraint|observation|difficulty|discrepancy|result|effect|effects|approach|mechanism|challenge|finding|assumption|drawback|trade-off|gap|conditions|obstacle|measurements?|difference|conclusion|strategy|bound|paradox|questions?|reason|restrictions?|pattern)s?\b/i;
  for(const sec of doc.sections){
    const ps=sec.paragraphs.map(i=>doc.paragraphs[i]).filter(p=>p.kind!=='caption');
    const lines=ps.flatMap(p=>p.sentences.map(i=>doc.sentences[i]));
    if(!lines.length)continue;
    const intro=sec.kind==='introduction';
    for(const [i,s] of lines.entries()){
      const pointer=pointers.exec(s.plain);
      const prior=lines.slice(Math.max(0,i-5),i);
      const needsGap=pointer&&/ambiguity|problem|degeneracy|limitation|difficulty|discrepancy|gap|drawback|obstacle|challenge|trade-off/i.test(pointer[0]);
      const nextGap=needsGap?lines.slice(i+1,i+7).find(x=>has(x,'Gap')||has(x,'Question')):null;
      if(pointer&&(i===0&&(!sec.parent&&sec.parent!==0||intro)||needsGap&&nextGap&&!prior.some(x=>has(x,'Gap')||has(x,'Limitation')||has(x,'Question')))){
        const raw=/\b(?:this|these|such|that|those)\s+[\w-]+/i.exec(s.text);
        emit(s,{rule:'antecedent',channel:'argument',status:'review',title:'Name the premise before referring to it',
          why:'“'+pointer[0]+'” depends on an earlier statement that is unclear in this section.',
          anchor:raw?matchRange(s,raw):s,evidence:nextGap?[location(nextGap,'Possible later premise')]:[],
          action:'Name the two effects, assumption or limitation here, or link to the earlier definition.'});
      }
      if(i===0&&intro&&/^(?:therefore|consequently|it follows that|as a result|hence)\b/i.test(s.plain))
        emit(s,{rule:'missing-premise',status:'review',channel:'argument',title:'Recover the premise',why:'The opening inference points to an earlier step outside this section.',
          action:'Restate the relevant observation or give its equation or section number.'});
      if(!intro)continue;
      const repeated=prior.find(x=>x.keys.length>=4&&s.keys.length>=4&&shared(x.keys,s.keys).length/Math.max(x.keys.length,s.keys.length)>=.85&&
        !s.citations.length&&!s.quantities.length&&!s.conditions.length&&!s.refs.length&&x.paragraph!==s.paragraph);
      if(repeated)emit(s,{rule:'repeat-claim',channel:'argument',status:'review',title:'What does the second statement add?',
        why:'Two passages repeat the main terms without an obvious new condition or quantity.',evidence:[location(repeated,'Earlier statement')],
        action:'Keep necessary terminology. Identify a new implication, measurement or limit if the paragraph advances the argument.'});
    }
    if(intro){
      const gap=lines.find(s=>has(s,'Gap')||has(s,'Question'));
      const idea=lines.find(s=>has(s,'Contribution')&&s!==gap);
      if(gap&&idea&&lines.length>=3){
        const near=lines.slice(Math.max(0,lines.indexOf(idea)-1),lines.indexOf(idea)+2).filter(s=>s!==gap);
        if(gap.keys.length>=2&&!near.some(s=>shared(gap.keys,s.keys).length||pointers.test(s.plain)||/\bto (?:solve|address|resolve|avoid|overcome)\b/i.test(s.plain))){
          emit(idea,{rule:'gap-link',channel:'argument',status:'review',title:'Connect the contribution to the open question',
            why:'The terms used to describe the gap do not recur around this proposed contribution. An equivalent formulation may still be valid.',
            evidence:[location(gap,'Possible research gap')],action:'Explain which observable, assumption or method distinguishes the alternatives.'});
        }
      }else if(!gap&&idea&&lines.length>=4){
        emit(idea,{rule:'gap-context',channel:'argument',status:'review',title:'Make the research question recoverable',
          why:'There is a proposed contribution but the question or limitation is difficult to locate.',
          action:'Name the unresolved comparison if the surrounding context does not establish it.'});
      }
    }
  }
}

const numeral='(?:\\d+|'+numberWords.join('|')+')';
const universal=/\b(?:all|every|each|always|universally|any|throughout)\b/i;
const groupsNoun='(?:cases?|samples?|trials?|runs?|devices?|points?|baths?|settings?|systems?|configurations?|conditions?|datasets?|experiments?|sites?|temperatures?|sensors?|fields?|values?|states?|qubits?|protocols?|replicates?|instances?|realizations?|measurements?|resonators?|detectors?)';
const scopeMatch=new RegExp('\\b(not all|all|each|every|both|no|none|'+numeral+')(?:\\s+(?:(?:out )?of\\s+)?(?:the\\s+)?('+numeral+'))?\\s+(?:(?:the|tested|simulated|measured|experimental|independent|test|our|distinct)\\s+){0,3}'+groupsNoun+'\\b','i');
const denominator=new RegExp('\\b(?:the |our )?('+numeral+')\\s+(?:(?:different|distinct|simulated|tested|experimental|measured|independent|test)\\s+)?'+groupsNoun+'\\b','i');
function threshold(s){
  for(const q of s.quantities){
    const prefix=s.text.slice(0,q.start-s.start);
    const m=/(?:\b(?:below|less than|smaller than|under|above|exceed(?:s|ed)?|more than|larger than|greater than|at most|at least|no more than|no less than)|<=|>=|<|>|≤|≥|\\leq?|\\geq?)[\s$~]*$/i.exec(prefix);
    if(!m||/\bnot\s*$/i.test(prefix.slice(0,m.index)))continue;
    const lower=/below|less than|smaller than|under|at most|no more than|<|≤|\\le/i.test(m[0])&&!/no less/i.test(m[0]);
    const inclusive=/at (?:most|least)|no (?:more|less)|=|[≤≥]|\\[lg]e/i.test(m[0]);
    return {q,lower,inclusive,pass:x=>{
      const cmp=compare(x,q);
      return cmp===null||cmp===0&&(q.error||x.error)?null:cmp===0?inclusive:cmp===(lower?-1:1);
    }};
  }
  return null;
}
function checkScope(s,candidates,emit){
  const match=scopeMatch.exec(s.text), limit=threshold(s);
  if(!limit||(!match&&!universal.test(s.text)))return false;
  const quant=match||universal.exec(s.text);
  const notAll=match&&/^not all$/i.test(match[1]);
  const all=universal.test(quant[0])&&!/^\d/.test(quant[0])&&countWord(quant[1])===null;
  const expected=match&&(/^both$/i.test(match[1])?2:/^(?:none|no)$/i.test(match[1])?0:countWord(match[1]));
  const groups=[];
  for(const r of candidates){
    const descriptor=new RegExp('^(?:'+groupsNoun+'|below|above|had|were|all|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|percent|microsecond|second|radian|mhz|khz|ghz|lagged)$','i');
    if(!shared(s.keys,r.keys).some(w=>!descriptor.test(w)))continue;
    for(const list of sequence(r.text,r.start)){
      if(list.length<2||!list.every(x=>compatible(x,limit.q))||/\b(?:from|between)\s*$/i.test(r.text.slice(0,list[0].start-r.start)))continue;
      const n=countWord(denominator.exec(r.text)?.[1]);
      groups.push({list,r,n});
    }
  }
  const simple={rule:'scope-count',channel:'evidence',scope:'Abstract ↔ body',anchor:matchRange(s,quant)};
  const advise='Check the denominator, metric and threshold. State the number of qualifying cases and the tested range.';
  if(groups.length!==1){
    emit(s,{...simple,status:'insufficient',title:'Verify the scope of the bound',
      why:!groups.length?'There is no matching list of measurements with compatible units.':'Several lists could support this bound. The tested set is ambiguous.',
      action:advise,evidence:candidates.slice(0,2).map(x=>location(x,'Possible body evidence'))});
    return true;
  }
  const {list,r,n}=groups[0], denom=countWord(match?.[2])??n;
  const verdicts=list.map(limit.pass),passed=verdicts.filter(Boolean).length;
  const evidence=[location(r,'Reported values'),location(limit.q,'Claimed limit')];
  const outside=list.filter((q,i)=>verdicts[i]===false);
  for(const [i,bad] of outside.slice(0,4).entries())evidence.push(location(bad,'Outside the bound'+(outside.length>1?' '+(i+1):'')));
  if((denom&&denom!==list.length)||(n&&n!==list.length)||verdicts.includes(null)||(!denom&&!/\b(?:all|each|respectively|complete)\b/i.test(r.text))){
    emit(s,{...simple,status:'insufficient',title:'Check completeness and uncertainty',evidence,
      why:'The listed observations may not exhaust the stated sample or straddle the threshold.',action:advise});return true;
  }
  const asserted=all?list.length:expected;
  if(asserted==null)return false;
  const consistent=notAll?passed<list.length:asserted===passed;
  emit(s,{...simple,status:consistent?'supported':'conflict',title:consistent?'Count agrees with the listed data':'The bound covers a different number of cases',
    why:passed+' of '+list.length+' reported values meet the bound at '+display(limit.q)+'. The sentence claims '+(notAll?'fewer than '+list.length:asserted)+'.',
    evidence,action:advise});
  return true;
}
function checkAbstract(doc,emit){
  const quantityCache=new Map();
  const abstract=doc.sentences.filter(s=>s.kind==='abstract');
  if(!abstract.length)return;
  const body=doc.sentences.filter(s=>!['abstract','introduction'].includes(s.kind));
  if(!body.length){
    emit(abstract[0],{rule:'abstract-alone',channel:'evidence',status:'insufficient',title:'No supporting body to compare',
      scope:'Abstract only',why:'The available text contains no methods, results or other supporting section.',
      action:'Include the relevant body paragraphs, table or figure caption for a cross-check.'});
    return;
  }
  const sim=/\b(?:simulation[s]?|simulated|numerical(?:ly)?|synthetic|monte carlo|in silico)\b/i;
  const experimental=/\b(?:experimentally|in (?:our |the |an )?experiments?|on (?:a |the )?(?:physical device|hardware|chip)|experimental (?:evidence|verification|validation|data|results?|measurements?|demonstration))\b/i;
  const restrict=/\b(?:only (?:for|when|under|at|if|in)|limited to|restricted to|provided that|fails? (?:for|above|below|when|outside)|holds? (?:only|provided)|valid only|not (?:for|at|beyond)|outside (?:this|the) range)\b/i;
  for(const s of abstract){
    if(!s.quantities.length&&!has(s,'Result')&&!experimental.test(s.text)&&!universal.test(s.text))continue;
    const ranked=body.map(x=>({x,k:shared(s.keys,x.keys).length})).filter(x=>x.k)
      .sort((a,b)=>b.k-a.k||Number(b.x.quantities.length>0)-Number(a.x.quantities.length>0));
    const candidates=ranked.filter(x=>x.k>=Math.min(2,ranked[0].k)).slice(0,10).map(x=>x.x);
    s.links=candidates.slice(0,3).map(x=>x.id);
    const scoped=checkScope(s,candidates,emit);
    const alt=candidates.find(x=>sim.test(x.text)&&!experimental.test(x.text));
    const assertsExperiment=experimental.test(s.text)&&!/\b(?:no|without|not|neither|never|could not|cannot)\b[^.!?;]{0,85}(?:experiment|hardware|physical device|chip)/i.test(s.text);
    if(assertsExperiment&&!sim.test(s.text)&&alt&&!candidates.some(x=>experimental.test(x.text)&&!/\b(?:no|without|not)\b/i.test(x.text))){
      const denial=doc.paragraphs[alt.paragraph].sentences.map(i=>doc.sentences[i]).find(x=>Math.abs(x.id-alt.id)<=1&&
        /\b(?:only (?:numerical|simulat\w+)|no (?:physical |laboratory |experimental )?(?:experiments?|measurements?|hardware)|(?:simulations?|numerical\w*) only|did not perform (?:any |a )?(?:laboratory |physical )?(?:measurements?|experiments?)|not (?:performed|tested|measured) experimentally)\b/i.test(x.text));
      const exclusive=!!denial;
      emit(s,{rule:'evidence-type',channel:'evidence',status:exclusive?'conflict':'insufficient',title:'Distinguish experiment from simulation',
        anchor:matchRange(s,experimental.exec(s.text)),evidence:[location(alt,'Numerical evidence'),...(exclusive&&denial!==alt?[location(denial,'Experiment excluded')]:[])],scope:'Abstract ↔ body',
        why:'The linked passage describes simulation. '+(exclusive?'It explicitly limits the evidence.':'A corresponding hardware result has not been identified.'),
        action:'Locate the measurement and controls or specify how the result was obtained.'});
    }
    const narrow=candidates.find(x=>restrict.test(x.text)&&shared(s.keys,x.keys).length>=2);
    const expressed=narrow&&/\b(?:limit|regime|range|approximation|case)\b/i.test(s.text)&&
      terms(narrow.text.slice(restrict.exec(narrow.text).index)).filter(w=>s.keys.includes(w)).length>=2;
    if(!scoped&&narrow&&!s.conditions.length&&!expressed&&!restrict.test(s.text)){
      const scope=universal.exec(s.text);
      emit(s,{rule:'scope-omission',channel:'evidence',status:scope?'conflict':'review',title:'Check the missing condition',anchor:scope?matchRange(s,scope):s,
        why:'The closest body statement includes an explicit restriction. The abstract may extend the claim beyond it.',
        scope:'Abstract ↔ body',evidence:[location(narrow,'Restricted result')],action:'Check whether the condition changes the conclusion. Preserve it if it does.'});
    }
    const previous=x=>doc.sentences[x.id-1]?.paragraph===x.paragraph?doc.sentences[x.id-1]:null;
    if(!scoped)checkValues(s,ranked.slice(0,24).map(x=>x.x),emit,{terms,threshold,namedEntities,previous},quantityCache);
  }
}

function namedEntities(s){
  const set=[];
  const re=/\b(sample|system|device|channel|group|method|protocol|trace|arm|sensor|qubit|state|model|detector|series|beam|array|run|condition|case|configuration|resonator|cavity|probe|mode|pulse|algorithm|chip|material|setup|scheme|curve|source|film)s?\s+([A-Za-z0-9][A-Za-z0-9_-]{0,12})\b/gi;
  for(const m of s.text.matchAll(re)){
    if(/^(?:is|was|had|has|with|the|for|and|under|in|at|of|to|can|by|on|that|showed|are|were|remains|from|than|exhibits?)$/i.test(m[2]))continue;
    set.push({...matchRange(s,m),key:m[1].toLowerCase()+' '+m[2].toLowerCase(),name:m[0]});
  }
  return set;
}
function bindings(s){
  const items=namedEntities(s);
  const values=s.quantities;
  if(items.length!==values.length||!items.length||items.length>4)return [];
  if(items.length>1&&!/respectively/i.test(s.text)){
    const positions=items.map(e=>e.start).concat(values.map(q=>q.start)).sort((a,b)=>a-b);
    if(positions.some((v,i)=>items.some(e=>e.start===v)!==(i%2===Number(positions[0]===values[0].start))))return [];
  }
  const units=[...new Set(values.map(q=>q.unit).filter(Boolean))];
  return items.map((e,i)=>({...e,q:units.length===1?withUnit(values[i],units[0]):values[i],s}));
}
function checkComparisons(doc,emit){
  for(const p of doc.paragraphs){
    const registry=new Map();
    for(const id of p.sentences){
      const s=doc.sentences[id];
      const markers=/\b(longer|larger|greater|higher|stronger|more|faster|slower|shorter|smaller|lower|weaker|less|fewer|shortest|outlasted|exceeds?|exceeded)\b/i.exec(s.text);
      const items=namedEntities(s);
      for(const pair of bindings(s))registry.set(pair.key,pair);
      if(!markers||items.length!==2||items[0].key===items[1].key)continue;
      if(!/\b(?:than|compared (?:to|with)|exceed(?:s|ed)?|outlasted)\b/i.test(s.text))continue;
      if(items[0].start>s.start+markers.index||items[1].start<s.start+markers.index)continue;
      const [a,b]=items.map(x=>registry.get(x.key));
      if(!a||!b)continue;
      const cmp=compare(a.q,b.q);
      let sign=/^(?:longer|larger|greater|higher|stronger|more|faster|exceed\w*|outlasted)$/i.test(markers[0])?1:-1;
      if(a.q.dim==='time'&&/faster|slower/i.test(markers[0]))sign*=-1;
      const scope='Named measurements';
      const couldDiffer=(!compatible(a.q,b.q)||(/\b(?:not|never|no)\b/i.test(s.text))||
        (a.s!==b.s&&a.s.keys.length>1&&b.s.keys.length>1&&shared(a.s.keys,b.s.keys).length<1)||
        (a.q.dim==='time'&&/\b(?:temperature|temperature shift|fidelity|error|power|voltage)\b/i.test(s.text)&&!/time|lifetime|delay|coherence|duration/i.test(s.text)));
      const status=couldDiffer||cmp==null?'insufficient':cmp===sign?'supported':'conflict';
      emit(s,{rule:'object-order',channel:'evidence',status,scope,
        title:status==='conflict'?'Comparison direction is reversed':status==='supported'?'Comparison matches the values':'Verify the compared quantities',
        anchor:matchRange(s,markers),evidence:[location(a.q,a.name),location(b.q,b.name)],
        why:a.name+' is paired with '+display(a.q)+' and '+b.name+' with '+display(b.q)+'.'+(status==='insufficient'?' Units, overlapping errors or context preclude a reliable order.':''),
        action:'Check the object names and which measured quantity is larger under the same conditions.'});
    }
  }
}
function checkInference(doc,emit){
  for(const s of doc.sentences){
    const verb=/\b(?:proves?|proven|proving|confirms?|confirmed|establish(?:es|ed)?|demonstrates?|rules? out|causes?|caused by|is due to|is responsible for|unequivocally|conclusively)\b/i.exec(s.text);
    if(!verb||/\b(?:not|cannot|would|may|could|whether|never|to test|do not|does not|no evidence)\b/i.test(s.text.slice(Math.max(0,verb.index-40),verb.index)))continue;
    const near=doc.sentences.slice(Math.max(0,s.id-3),s.id+4).filter(x=>x.section===s.section&&x.kind!=='caption');
    const alternative=near.find(x=>/\b(?:(?:could|may|might) (?:also |equally )?(?:account|explain|result|arise|cause|produce|reflect|contribute|mimic)|(?:cannot|did not|could not|unable to) (?:be )?(?:rule out|exclude|isolate|distinguish|ruled out|excluded)|(?:no|without an?) (?:independent |direct )?(?:record|measurement|control|monitor|evidence)|confound\w*|alternative explanation|not ruled out|correlation alone|observational only|not controlled)\b/i.test(x.text));
    if(!alternative)continue;
    const control=near.find(x=>/\b(?:we (?:excluded|ruled out|controlled for|isolated)|independent control (?:rules out|excludes))\b/i.test(x.text));
    if(control)continue;
    emit(s,{rule:'inference-strength',channel:'evidence',status:'insufficient',title:'The inference needs a discriminating test',scope:'Local causal claim',
      anchor:matchRange(s,verb),evidence:[location(alternative,'Open alternative or control')],
      why:'“'+verb[0]+'” asserts a stronger inference than the nearby unresolved alternative supports.',
      action:'Identify the intervention or independent record that separates the mechanisms, or qualify the inference.'});
  }
}

const questions={
  abstract:[['Question','What problem or comparison is being addressed?'],['Method','What did the authors do?'],['Mechanism','Why should the method work?'],['Baseline','What provides the reference?'],['Result','What is the main finding?'],['Quantitative result','Which number describes the outcome?'],['Scope','Where does the conclusion apply?']],
  introduction:[['Prior work','What was established previously?'],['Gap','What could previous methods not resolve?'],['Limitation','Which assumption or constraint matters?'],['Mechanism','What physical effect separates the alternatives?'],['Contribution','What does the present work add?']],
  body:[['Observation','What is visible in the reported data?'],['Comparison','Which quantities or controls are compared?'],['Interpretation','Which explanations fit the observation?'],['Causal claim','Is a mechanism established or hypothesized?']]
};

function science(doc,data=[]){
  const findings=[],map=[];
  function emit(s,r){
    const pos=r.anchor||s;
    const anchor=location(pos,'Review text');
    const links=(r.evidence||[]).map(v=>v.external!=null?{external:v.external,label:v.label,point:v.point}:location(v,v.label));
    findings.push({scope:'Section context',...r,id:findings.length,sentence:s.id,paragraph:s.paragraph,section:s.section,anchor,evidence:links});
  }
  for(const s of doc.sentences){
    s.quantities=quantities(s.text,s.start);
    s.keys=terms(s.plain);
    s.roles=roles(s);
  }
  checkContext(doc,emit);
  checkAbstract(doc,emit);
  checkComparisons(doc,emit);
  checkInference(doc,emit);
  checkFigures(doc,data,emit);
  for(const sec of doc.sections){
    const lines=sec.paragraphs.flatMap(p=>doc.paragraphs[p].sentences.map(i=>doc.sentences[i]));
    const kind=questions[sec.kind]?sec.kind:'body';
    if(kind==='body'&&sec.kind!=='figure'&&!lines.some(s=>s.kind==='caption'||s.refs.some(r=>r.kind==='figure'||r.kind==='table')))continue;
    map.push({section:sec.id,kind,questions:reading(lines,questions[kind],doc.masked)});
  }
  const order={conflict:0,review:1,insufficient:2,supported:3};
  // Keep separately verified clauses of one contrast together, at the
  // highest priority among them. Preserve source order inside that group.
  const groups=new Map(),priority=r=>groups.get(r.pairedClauses)||[order[r.status],r.anchor.start];
  for(const r of findings)if(r.pairedClauses!=null){
    const [rank,start]=priority(r);
    groups.set(r.pairedClauses,[Math.min(rank,order[r.status]),Math.min(start,r.anchor.start)]);
  }
  findings.sort((a,b)=>{
    const [u,x]=priority(a),[v,y]=priority(b);
    return u-v||x-y||a.anchor.start-b.anchor.start;
  });
  return {findings,map,trace:trace(doc)};
}
module.exports={science,roles,terms,threshold,namedEntities,bindings,questions};
