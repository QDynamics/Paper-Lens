'use strict';

const {similarity}=require('./note-pattern');
const reference=require('./note-reference.json');
const scope=require('./note-scope');
const {compact}=require('./structure');

// Extract only what the prospective experiment covered. In particular the
// first 120 introduction words can span TWO ordinary balanced windows.
const roles=['abstract','introduction'];
function noteInputs(d,blocks){
  const inputs=[];
  for(const role of roles){
    const sec=d.sections.find(s=>s.kind===role&&
      (role==='abstract'?/\babstract\b/i:/\bintroduction\b/i).test(s.title));
    if(!sec)continue;
    const base={role,section:sec.id};
    const reject=state=>inputs.push({...base,state});
    const first=d.paragraphs[sec.paragraphs[0]];
    if(!first||first.kind!==role){reject('interrupted');continue;}
    if(sec.n<120||role==='abstract'&&sec.n>260){reject('length');continue;}
    const a=d.sentences[first.sentences[0]].first;
    const n=role==='abstract'?sec.n:120;
    const touched=blocks.filter(b=>b.section===sec.id&&b.first<a+n&&b.first+b.n>a);
    if(!touched.length||touched[0].first!==a||touched.some(b=>b.kind!==role||b.unmatched)||
       touched.at(-1).first+touched.at(-1).n<a+n||touched.some((b,i)=>i>0&&touched[i-1].first+touched[i-1].n!==b.first)){
      reject('interrupted');continue;
    }
    if(role==='abstract'&&(touched.length!==1||touched[0].n!==n||touched[0].ref!=='abstract')){
      reject(touched[0].eligible?'interrupted':'language');continue;
    }
    const start=role==='abstract'?touched[0].start:d.tokens[a].start;
    const end=role==='abstract'?touched[0].end:d.tokens[a+n-1].end;
    const text=compact(d.masked.slice(start,end));
    const letters=text.match(/\p{L}/gu)||[];
    if(!letters.length||(text.match(/[a-z]/gi)||[]).length/letters.length<.85){reject('language');continue;}
    if(text.length>24000){reject('length');continue;}
    inputs.push({...base,state:'ready',text,start,end,words:n,window:touched[0].id,windows:touched.map(x=>x.id)});
  }
  return inputs;
}
const classNames={
  _:'other word',definite:'the',indefinite:'a or an',pointing:'this, these or those',
  reference:'it, its or itself',authors:'first person',other:'other pronoun',
  linking:'form of be',auxiliary:'auxiliary',modal:'modal',negation:'negative',
  addition:'coordinator',contrast:'contrast',dependent:'clause link',relative:'relative or question word',
  of:'of',to:'to',location:'location',relation:'relation',ordering:'order',quantity:'quantifier',
  expletive:'here or there',result:'consequence'
};
function explainTerm({key,rate,center,part}){
  const [kind,a,b]=key.split('/');
  const label=kind==='t'?'“'+a+'”':kind==='p'?classNames[a]+' → '+classNames[b]:'Group · '+classNames[a];
  return {key,label,perHundred:rate,typical:center,contribution:part};
}
function noteComparison(inputs,options={},position=r=>({start:r.start,end:r.end})){
  if(!options.noteComparison||options.rawOnly||options.domain==='general')return null;
  const budget=options.budget==='p01'?'p01':'p05';
  const panel={method:'note-draft-similarity',study:reference.study,budget,
    provenance:'One writing session using research notes and figures. No independent authorship inference.',
    boundary:'First complete 120–260 word abstract and first 120 words of the Introduction. Excluded from the main score and all coverage.',
    transfer:reference.transfer,transferPaperFirst:scope.transfer,items:[]};
  const controls=scope.budgets[budget];
  for(const item of inputs||[]){
    const {role,section,state}=item;
    if(!roles.includes(role))continue;
    if(state!=='ready'){panel.items.push({role,section,state});continue;}
    const ref=reference.profiles[role];
    const info=ref[budget];
    let value;
    try{value=similarity(item.text,role,reference.weights,true);}
    catch(e){if(e.message!=='No usable words')throw e;panel.items.push({role,section,state:'language'});continue;}
    const {raw,terms}=value;
    const rank=ref.earlier.filter(x=>x<raw).length;
    // Both present and absent grammatical features can matter. Offsets belong
    // to the complete passage only. Never assign a source to one word.
    const effects=terms.sort((a,b)=>Math.abs(b.part)-Math.abs(a.part)).slice(0,6).map(explainTerm);
    panel.items.push({role,section,state:raw>info.cut?'above':'at-or-below',...position(item),
      window:item.window,windows:item.windows,words:item.words,raw,threshold:info.cut,n:ref.earlier.length,
      rank:100*rank/ref.earlier.length,historical:info,effects,
      ...(role==='abstract'?{lengthMatched:{early:controls.early.abstract,
        later:controls.later.abstract,extra:controls.extra.abstract}}:{}),
      otherContribution:raw-effects.reduce((s,e)=>s+e.contribution,0)});
  }
  if(roles.every(r=>panel.items.some(x=>x.role===r&&x.historical))){
    // Keep repeated looks at two roles distinct from the single-role budget.
    panel.jointControls=Object.fromEntries(Object.entries(controls).map(([name,{either,both}])=>[name,{either,both}]));
  }
  return panel;
}
module.exports={noteInputs,noteComparison};
