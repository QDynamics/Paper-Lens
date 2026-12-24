'use strict';

// Match observations before checking their magnitudes. A convenient matching
// number in the wrong group must never outrank the right experiment.
const {compare,display,compatible,close}=require('./quantities');
const {controlMention}=require('./paired');
const {qualify,possibleSetting}=require('./claim-context');
const measure=/\b(?:coherence time|decay time|relaxation time|storage time|dephasing time|interrogation time|retention time|integration time|repetition period|decoherence time|correlation time|time constant|pulse width|line\s?width|life\s?time|visibility|probability|fidelity|efficiency|purity|precision|resolution|sensitivity|amplitude|contrast|temperature|power|phase|angle|delay|duration|spacing|detuning|frequency|voltage|current|resistance|conductance|magnetization|population|transmission|loss|gain|rate|speed|noise|error|accuracy|flux|bias|energy|density|distance|length|bandwidth|yield|count|ratio|latency|variance|intensity|coupling|width|area|field|gap)s?\b/gi;
const statistic=/\b(mean|median|average|maximum|minimum|peak|rms|standard deviation|variance|best|worst)\b/i;
const simulation=/\b(simulat\w+|numerical(?:ly)?|synthetic|monte carlo|in silico)\b/i;
const experiment=/\b(experiment\w*|measur(?:ed|ement|ements)|observed|on hardware)\b/i;
const target=/\b(target(?:ed)?|require[ds]?|designed|desired|nominal|goal|aimed|aim|should|could|would|might|expect(?:ed)?|estimated from theory|possible|forecast|projected|future|can be (?:further )?improved|approaching)\b/i;
const regime=/\b(?:hahn[- ]echo|spin[- ]echo|free[- ]induction|ramsey|rabi|cpmg|training|inference|inferencing|post[- ]?selected|pre[- ]?selected|cryogenic|room temperature|unconditional|conditional|single[- ]shot|in principle|ideally|theoretical(?:ly)?|on hardware|on.{0,15}\b(?:GPU|CPU|hardware))\b/gi;
const denial=/\b(?:not|neither|never|isn.t|wasn.t|didn.t|cannot|doesn.t|failed to)\b/i;
const approximated=/\b(?:about|roughly|around|near|nearly|approximately|almost|circa)\b|[≃≈∼~]|\\(?:sim|approx)\b/i;
const stage=/\b(initial|original|previous|baseline|final|after treatment|before treatment|untreated|treated|pre[- ]?test|post[- ]?test)\b/i;
const qualifiers=/\b(?:no|without|with|zero|finite|weak|strong|low|high|applied|external|nonzero|fixed|constant|variable|residual|transverse|parallel|perpendicular|longitudinal)\s+(?:(?:external|applied|axial|magnetic|electric|bias|laser|static|dc|ac|drive|thermal|environmental|control|post|pre)\s+){0,3}(?:fields?|drives?|noise|coupling|filtering|feedback|selection|cooling|conditioning|bias|illumination|dissipation|detuning|pumping)\b/gi;
const specificity=/\b(?:[a-zA-Z]+[- ]band|[A-Za-z0-9]+\/[A-Za-z0-9]+|[a-zA-Z]+[- ]based|post[- ]?selection|post[- ]?processing)\b/g;
function scopeGaps(a,b){
  const gaps=[];
  const text=x=>x.s.text.toLowerCase().replace(/[‐‑–-]/g,' ').replace(/\s+/g,' ');
  const t=text(a),u=text(b);
  const x=stage.exec(a.clause)?.[1]?.toLowerCase(),y=stage.exec(b.clause)?.[1]?.toLowerCase();
  if(x!==y)gaps.push('different or unspecified measurement stages');
  const candidate=/^(?:it|its|their|these|those)\s+|\b(?:this|that|such|these)\s+(?:device|system|source|medium|material|geometry|chip|setup|configuration|platform|method|model|case|sample|molecule|compound)s?\b/i.test(b.s.text);
  const identity=/\b(?:device|system|source|medium|material|geometry|chip|setup|configuration|platform|sample|molecule|compound|resonator|oscillator|sensor)\b/gi;
  const previous=(b.previous?.text.toLowerCase().match(identity)||[]);
  if(candidate&&!(previous.length===1&&t.match(identity)?.includes(previous[0])))
    gaps.push('the identity of the device or sample requires context');
  for(const [left,right] of [[t,u],[u,t]]){
    const missing=(left.match(qualifiers)||[]).find(c=>!right.includes(c));
    if(missing){gaps.push('verify the condition “'+missing+'”');break;}
  }
  const missing=(a.s.text.match(specificity)||[]).find(c=>!u.includes(c.toLowerCase().replaceAll('-',' ')));
  if(missing)gaps.push('verify the qualification “'+missing+'”');
  if(/\b(?:with|without|under|for|on|at|after|before)\s+(?:no |a |an |the )?(?:additional |extra |any )?(?:data |state |event )?post[- ]?selection\b/i.test(t)&&
      !/\bpost[- ]?selection\b/i.test(u))gaps.push('selection of events is unspecified');
  if(/(?:\d+[\s:.,]+){2,}\d+\s+[A-Za-z]{1,4}\d/.test(t)&&!/\d+\s*:\s*\d+/.test(u))gaps.push('a mixture ratio may be missing');
  return gaps;
}
const restricted=/\b(?:weak|strong|low|high|finite|zero|large|small|fixed|variable|resonant|detuned|room|cryogenic|short|long)\s+(?:(?:probe|control|pulse|bath|laser)\s+)?(?:drive|driving|noise|fields?|coupling|temperature|power|pulses?|delays?|frequenc(?:y|ies))\b/gi;
const rise=/\b(?:increased?|increases|rose|rises?|grew|grows?|improved?|increasing|increases?)\b/i;
const fall=/\b(?:decreased?|decreases|fell|falls?|decreasing|declined?|reduced?|dropped|drops?)\b/i;
const other=/\b(?:prior|previous|previously|reference|literature|published|reported elsewhere|earlier|typical)\b/i;
const alternative=/\b(?:versus|vs\.?|compared with|compared to|respectively|between|range from|ranges? from|spans?)\b/i;
const boundary=/[,;]|\b(?:but|while|whereas|and|although|however|or|with)\b/gi;
const lexical=s=>s.toLowerCase().replace(/s$/,'').replace(/\s+/g,' ');
const named=(s,f)=>f.namedEntities(s).filter(x=>/\s(?:[A-Z0-9][\w-]{0,9}|[a-z]\d+)$/.test(x.name));
const firstMatch=(a,b)=>a.find(x=>b.includes(x));
const position=(r,label)=>({start:r.start,end:r.end,label});
const intersection=(a,b)=>a.filter(x=>b.includes(x));
function isCondition(s,q){
  const before=s.text.slice(0,q.start-s.start),after=s.text.slice(q.end-s.start);
  if(/\b(?:at (?:least|most)|no (?:less|more) than)\s*[$~]*$/i.test(before))return false;
  if(/\b(?:at|under|after|within|during|for|using|with|when|below|above)\s+(?:(?:a|an|the|fixed|applied|external)\s+){0,3}(?:[\w-]+\s+(?:of|is|was|=)\s*)?[$~]*$/i.test(before)){
    if(/\b(?:below|above|under)\s*[$~]*$/i.test(before)&&!/^[$~\s]*[,;]/.test(after))return false;
    if(/\b(?:peaks?|peaked|measured|recorded|fixed|estimated|reached|observed|reported|set)\s+at\s*[$~]*$/i.test(before)&&s.quantities.length===1)return false;
    return true;
  }
  return /^\s*(?:qubits?|devices?|samples?|trials?|epochs?|spins?|sensors?|instances?|replicates?|repetitions?)\b/i.test(after);
}
function observations(s,api){
  const settings=s.quantities.filter(q=>isCondition(s,q));
  const qs=s.quantities.filter(q=>!settings.includes(q));
  if(!qs.length)return [];
  const entities=named(s,api),cuts=[...s.text.matchAll(boundary)];
  const labels=[...s.text.matchAll(measure)];
  const setWords=[...new Set([...(s.text.match(restricted)||[]),...(s.text.match(regime)||[])].map(t=>lexical(t.replaceAll('-',' ')).replace(/^(ideally|in principle)$/,'ideal')))];
  const ctl=controlMention(s.text);
  const bounds=api.threshold(s);
  const facts=[];
  for(let i=0;i<qs.length;i++){
    const q=qs[i],at=q.start-s.start,end=q.end-s.start;
    const last=i?qs[i-1].end-s.start:0,next=i+1<qs.length?qs[i+1].start-s.start:s.text.length;
    const left=i?cuts.filter(x=>x.index>=last&&x.index<at).at(-1):null;
    const right=i+1<qs.length?cuts.find(x=>x.index<next&&x.index>=end):null;
    const lo=left?left.index+left[0].length:last,hi=right?.index??next;
    const clause=s.text.slice(lo,hi),beg=s.text.slice(lo,at);
    const before=labels.filter(x=>x.index>=lo&&x.index<at);
    const m=before.at(-1)||labels.find(x=>x.index>=end&&x.index<hi);
    const noun=m&&lexical(m[0]).replace(/^line width$/,'linewidth').replace(/^life time$/,'lifetime');
    const modifiers=m?api.terms(s.text.slice(lo,m.index).split(/[,;]|\b(?:the|our|for|with|of|at|in|on|to|its|a|an)\b/i).at(-1))
      .filter(x=>!statistic.test(x)&&!rise.test(x)&&!fall.test(x)&&!target.test(x)).slice(-3):[];
    const ids=entities.filter(x=>x.start-s.start>=lo&&x.end-s.start<=hi).map(p=>p.key);
    const op=statistic.exec(clause)?.[1].toLowerCase().replace('average','mean');
    const sim=simulation.test(clause),lab=experiment.test(clause);
    const method=sim===lab?null:lab?'experiment':'simulation';
    const down=fall.test(beg),up=rise.test(beg);
    const direction=up===down?null:up?1:-1;
    const delta=/\bby\s*[$~]*$/i.test(beg)?'by':/\bto\s*[$~]*$/i.test(beg)?'to':'';
    const keywords=api.terms(clause);
    const uncertain=denial.test(clause)||target.test(clause)||alternative.test(clause)||/\?/.test(s.text)||
      /(?:\d\s*[–—-]\s*$)/.test(beg)||/^\s*[–—-]\s*\d/.test(s.text.slice(end))||
      ids.length>1||qs.length>1&&((i&&!left)||(i+1<qs.length&&!right));
    facts.push({s,q,noun,ids,modifiers,keywords,op,method,settings,ctl,setWords,clause,uncertain,previous:api.previous?.(s),
      comparison:other.test(clause),approx:approximated.test(clause),direction,delta,bound:bounds?.q===q?bounds:null});
  }
  return facts;
}
function relevance(a,b){
  const common=intersection(a.keywords,b.keywords);
  const sameNoun=!!(a.noun&&a.noun===b.noun);
  const sharedGroup=firstMatch(a.ids,b.ids);
  if(!sameNoun&&common.length<2)return null;
  const reasons=[];
  let score=sameNoun?8:0;
  if((a.noun||b.noun)&&!sameNoun)reasons.push('different or missing observables');
  if(!sameNoun&&(common.length<3||!a.q.unit||!b.q.unit||!compatible(a.q,b.q)))reasons.push('no unique measurement name');
  if(!a.q.unit&&!b.q.unit&&Number.isInteger(a.q.value)&&Number.isInteger(b.q.value)&&
    (!sameNoun||!/\b(?:count|yield|ratio|gain|fidelity|probability|efficiency|contrast|visibility|amplitude|factor)s?\b/i.test(a.noun)))
    reasons.push('the digits may be labels or counts');
  if(a.q.dim.startsWith('unknown')||b.q.dim.startsWith('unknown'))reasons.push('unverified unit or expression');
  if(a.modifiers.length&&b.modifiers.length&&a.modifiers.at(-1)!==b.modifiers.at(-1)&&
    !a.modifiers.includes(b.modifiers.at(-1))&&!b.modifiers.includes(a.modifiers.at(-1)))reasons.push('different qualifiers on the measured quantity');
  if(a.ids.length||b.ids.length){
    if(!sharedGroup)reasons.push('different or unspecified samples');
    else score+=6;
  }
  if(a.settings.length){
    if(!a.settings.every(x=>b.settings.some(y=>compare(x,y)===0)))reasons.push('different or missing operating points');
    else score+=6;
  }else if(b.settings.length)reasons.push('the body ties this value to a particular operating point');
  if(a.ctl||b.ctl){
    if(!a.ctl||!b.ctl||a.ctl.name!==b.ctl.name||a.ctl.value!==b.ctl.value)reasons.push('unmatched control conditions');
    else score+=4;
  }
  if(a.setWords.length||b.setWords.length){
    if(a.setWords.length!==b.setWords.length||!a.setWords.every(x=>b.setWords.includes(x)))reasons.push('different regimes');
    else score+=4;
  }
  if(a.op!==b.op)reasons.push('different or unspecified summary statistics');
  if(a.method&&b.method&&a.method!==b.method)reasons.push('different evidence types');
  else if(a.method&&a.method===b.method)score+=3;
  if(a.comparison!==b.comparison)reasons.push('prior work and current work may differ');
  if(a.uncertain||b.uncertain)reasons.push('qualification, negation, range or multiple readings');
  if(a.delta!==b.delta&&(a.delta==='by'||b.delta==='by'))reasons.push('a change and an endpoint have different meanings');
  if(a.direction&&!b.direction)reasons.push('an endpoint alone does not establish direction');
  if(b.bound)reasons.push('the body gives a bound');
  reasons.push(...scopeGaps(a,b));
  return {candidate:b,score:score+Math.min(3,common.length),reasons};
}
function arithmetic(a,b){
  if([a.q,b.q].some(q=>q.dim.startsWith('unknown'))||!compatible(a.q,b.q))return 'not comparable';
  if(a.bound){
    const state=a.bound.pass(b.q);
    return state==null?'overlapping uncertainty':state?'within bound':'outside bound';
  }
  const c=compare(a.q,b.q);
  return c==null?'overlapping uncertainty':c===0?'matching central values':'different central values';
}
function evaluate(a,b){
  if(!compatible(a.q,b.q)){
    if(!a.q.unit||!b.q.unit||[a.q.dim,b.q.dim].some(d=>d.startsWith('unknown')))return ['insufficient','A unit is missing or unsupported.'];
    if(!a.noun||a.noun!==b.noun||a.s.quantities.length!==1||b.s.quantities.length!==1||
      a.clause.length>140||b.clause.length>140||!intersection(a.keywords,b.keywords).some(w=>w!==a.noun))
      return ['insufficient','The dimensions differ. Identify which quantity each unit qualifies.'];
    return ['conflict','The two reported units have incompatible dimensions.'];
  }
  if(a.direction&&b.direction&&a.direction!==b.direction)return ['conflict','The direction of the reported change is reversed.'];
  if(a.bound){
    const ok=a.bound.pass(b.q);
    return ok==null?['insufficient','The uncertainty overlaps the stated bound.']:ok?['supported','The value satisfies the stated bound.']:['conflict','The value fails the stated bound.'];
  }
  const cmp=compare(a.q,b.q);
  if(cmp==null)return ['insufficient','The measurement intervals overlap.'];
  if(a.q.error&&!close(a.q.error*a.q.factor,(b.q.error||0)*b.q.factor))
    return ['insufficient','The reported uncertainties differ or their definitions are incomplete.'];
  if(!cmp)return ['supported','The central values agree after conversion.'];
  if(!a.q.unit||a.approx||b.approx)return ['insufficient','Check rounding, approximation and any implicit units.'];
  if(!a.noun||a.noun!==b.noun)return ['insufficient','The measured quantity is not uniquely identified.'];
  return ['conflict','The central values differ outside the stated error bounds.'];
}
function checkValues(s,candidates,emit,api,cache){
  if(!s.quantities.length)return;
  const read=x=>{
    if(!cache.has(x.id))cache.set(x.id,observations(x,api));
    return cache.get(x.id);
  };
  const others=candidates.flatMap(read);
  for(const a of read(s)){
    if(!a.noun&&!s.roles.includes('Quantitative result'))continue;
    const options=others.map(b=>relevance(a,b)).filter(Boolean).sort((x,y)=>x.reasons.length-y.reasons.length||y.score-x.score);
    const base={channel:'evidence',scope:'Abstract ↔ body',anchor:a.q,action:'Confirm the observable, sample, operating point, statistic, uncertainty and units.'};
    if(!options.length){
      const rating=possibleSetting(a,candidates);
      const extra=rating?[position(rating.q,'Body quantity'),position(rating.cue,'Check context · estimate')]:[];
      emit(s,{...base,rule:'abstract-unresolved',status:'insufficient',title:'Find the quantitative support',
        evidence:[...extra,...candidates.slice(0,2).map(x=>position(x,'Candidate passage'))],
        why:'No corresponding observation could be matched to '+display(a.q)+'.'+(rating?' The indicated rating or estimate may be a specification. Confirm the measured value.':'')});
      continue;
    }
    const top=options[0],b=top.candidate;
    let [status,why]=evaluate(a,b);
    const ambiguous=options.filter(c=>!c.reasons.length&&c!==top&&
      (compare(c.candidate.q,b.q)!==0||c.candidate.direction!==b.direction||c.candidate.q.error!==b.q.error));
    if(top.reasons.length){status='insufficient';why='Check '+top.reasons.join(', ')+'.';}
    else if(ambiguous.length){status='insufficient';why='Other plausible body statements give different observations.';}
    const bound=a.bound;
    const desc=(bound?(bound.lower?(bound.inclusive?'≤ ':'< '):(bound.inclusive?'≥ ':'> ')):'')+display(a.q);
    const evidence=[position(b.q,'Body quantity'),position(b.s,'Body statement')];
    const context=qualify(a,b);
    let scopeReview;
    if(context){
      scopeReview={before:status,reasons:context.reasons};
      status='insufficient';
      why=context.why;
      evidence.push(...context.links);
    }
    if(b.previous&&(/^(?:it|its|their|these|those)\s+/i.test(b.s.text)||context?.reasons.includes('referent')))
      evidence.push(position(b.previous,'Preceding context'));
    if(top.reasons.length)for(const e of options.slice(1,3))evidence.push(position(e.candidate.s,'Other candidate'));
    else for(const e of ambiguous.slice(0,2))evidence.push(position(e.candidate.s,'Alternative reading'));
    for(const q of b.settings.slice(0,2))evidence.push(position(q,'Operating point'));
    const observation=context?.notation?'The selected spans are “'+a.q.raw+'” and “'+b.q.raw+'”. ':
      'The abstract gives '+desc+'. The linked passage reports '+display(b.q)+'. ';
    emit(s,{...base,rule:'abstract-value',status,evidence,...(scopeReview?{scopeReview}:{}),
      arithmetic:context?.notation?'quantity identity unresolved':arithmetic(a,b),
      scope:'Abstract ↔ body · selected observation only',
      title:status==='supported'?'The linked number agrees':status==='conflict'?'Check a numerical discrepancy':'Verify the main number and condition',
      why:observation+why,
      action:'Verify the object, conditions, statistic and units in context. Agreement on one value does not verify the full claim.'});
  }
}
module.exports={observations,relevance,evaluate,checkValues};
