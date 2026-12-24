'use strict';

const {resolved}=require('./figures');

// Navigation only. A figure reference is a place to look. It does not
// establish that a result follows, that the graph has been read, or authorship.
const grade=[
  ['observation',/\b(?:(?:we|one|you) (?:can |also |clearly |readily )?(?:observe[d]?|see|notice|find|found) (?:that|a|an|the|no|how|both|for|in)|(?:observe|notice|note) (?:that|the|how)|(?:can be|is|are|as|clearly|readily|qualitatively|quantitatively) (?:seen|observed|evident|visible|apparent|noticed)|it (?:is|becomes) clear that|(?:plots?|graphs?|curves?|data|results?|spectra|panels?|simulations?|measurements?|traces?) (?:also |clearly )?(?:show[s]?|reveal[s]?|demonstrate[s]?) that|(?:show|demonstrate|reveal|illustrate|verify|indicate|confirm)s? that)\b/i],
  ['inference',/\b(?:(?:results?|data|measurements?|differences?|observations?|simulations?|findings?|calculations?|all|this|which) (?:also |strongly )?(?:suggest[s]?|imply|implies|indicate[s]?|confirm[s]?|explain[s]?|support[s]?|mean[s]?)|(?:is|are|as) (?:also |strongly )?(?:confirmed|supported|suggested|indicated|verified|evidenced|explained|reflected|borne out) (?:by|in|when|on|after)|we (?:therefore |can )?(?:infer|conclude|attribute|interpret)|(?:can be|is|are) (?:attributed|ascribed|traced) to|consistent with|(?:can be |is |are )?(?:likely |possibly |probably )?(?:due to|results? from|arises? from|explained by)|provides? (?:clear |further )?evidence|suggest(?:s|ing)? that|indicat(?:es?|ing) that)\b/i],
  ['comparison',/\b(?:(?:in |good |excellent |close |reasonable |remarkable )agreement|(?:agree|match)(?:s|es|d)? (?:very |quite |almost |rather )?(?:well|closely|perfectly|the|our|with|as|within)|fit(?:s|ted)? (?:very )?well|deviat(?:e[ds]?|ing) from|(?:is|are|behave|behaves|remain[s]?|appear[s]?|perform[s]?|look[s]?|become[s]?) (?:(?:very|quite|nearly|virtually|almost|essentially|visually|statistically|qualitatively|completely|exactly|practically|both|rather) ){0,2}(?:the same|different|similar(?:ly)?|equal|equivalent|identical|indistinguishable|comparable|larger|higher|greater|lower|smaller|better|worse|distinct|closer)|(?:higher|lower|smaller|larger|better|faster|slower|shorter|steeper|worse|greater|closer|more|less) (?:by|than|compared|relative)|(?:more|less) \w+ than|as \w+ as|(?:outperform|exceed|underestimate|overestimate|surpass|differ|coincide|overlap|equal|beat)(?:s|ed)? (?:the|each|with|from|that|in|by|on|even|all|across|both|under|at|our|one|a|any|for|more|significantly|well|\d)|(?:times|fold|orders? of magnitude) (?:as|higher|greater|larger|lower|smaller|faster|better))\b/i],
  ['trend',/\b(?:(?:bend|tilt|converge|diverge|cross|intersect|split|merge|separate|shift)s? (?:near|above|below|at|around|into|toward[s]?|to|away from|slightly|sharply|by)|rises?|rising|rose|fell|falls?|falling|declines?|drops?|dropped|grew|grows?|shrinks?|widens?|narrows?|plateaus?|saturates?|levels? off|peaks? (?:at|near|above|below|around)|vanishes?|oscillates?|decreases|increases|decays?|converges?|tends? to|starts? to (?:increase|decrease|grow)|becomes? (?:more|less|visible|significant|small|large)|(?:decrease|increase|reduce|improve|change|enhance)[ds]? (?:as|with|by|at|from|for|further|gradually|rapidly|sharply|significantly|slightly|monotonically|when)|(?:increas|decreas|reduc|improv|enhanc)ed to (?:about |nearly )?\d|(?:stay|remain)[s]? (?:nearly |almost |essentially |roughly )?(?:constant|unchanged|stable|flat)|(?:linear|exponential|power[- ]law|monotonic|nonlinear|sharp|strong|steep|weak|systematic|gradual) (?:dependence|variation|trend|growth|decay|increase|decrease|improvement|drop|rise|transition))\b/i],
  ['feature',/\b(?:(?:substantial|moderate|much|little|clear|significant|large|marked|further) (?:increase|decrease|change|improvement|variation|shift|asymmetry|difference|gain|correlation|discrepancy)|(?:able to|managed to) (?:identify|observe|detect|pick|recover|find|resolve|reconstruct)|(?:relatively|nearly|approximately|almost|surprisingly) (?:flat|constant|linear|unchanged|independent|isotropic|symmetric|uniform)|(?:is|are|remains?|becomes?|seems?) (?:(?:relatively|nearly|roughly|clearly|always|essentially|largely|almost|approximately|not|no|insensitive|only|both|fully) ){0,2}(?:non[- ]?zero|zero|flat|linear|non[- ]linear|constant|monotoni\w+|symmetric|uniform|unchanged|periodic|absent|pronounced|prominent|significant|insensitive|independent|proportional|connected|parallel|stable|visible|suppressed|enhanced|maintained|dominant|negligible|robust|stronger|weaker|larger|important)|(?:no|negligible|little) (?:significant |further |obvious |clear |measurable )?(?:change|effect|difference|evidence|correlation|increase|signal|gain|dependence|deviation)|(?:show[s]?|display[s]?|exhibit[s]?|has|have|observe[ds]?) (?:a |an |two |the )?(?:clear|strong|distinct|large|small|sharp|pronounced|weak|marked|similar|different|positive|negative|narrow|broad) (?:peaks?|minim\w*|maxim\w*|features?|tendenc\w*|trends?|deviation[s]?|effects?|dips?|fluctuations?|responses?|dependencies|dependence|correlations?|resonance[s]?|asymmetr\w+|shift[s]?|enhancement|reduction)|are correlated|(?:behave|behaves) as expected|(?:matches?|fits?|reproduces?) (?:closely |accurately )?(?:the (?:data|trend|measurements?|experimental|numerical|predictions?|simulation)|our data))\b/i],
  ['quantity',/\b(?:(?:approximately|roughly|about|up to|below|above|exceeds?|reaches?|reached|achieved|achieves?|yields?|drops? to|rises? to|decreases? to|increases? to|found to be|measured to be|estimated to be|as high as|as low as) (?:a value of )?\.?\d|(?:values?|rates?|gain|signal|amplitude|amplification|speedup|efficiency|accuracy|temperature|measurement|estimate|density|sensitivity|ratio|frequency|energy|resolution|width|peak|maximum|minimum|current|uncertainty|error|probability|fidelity|power|improvement|correlation) (?:is|are|of|was|were|at|to be) (?:only |now |about |around |roughly |approximately )?(?:\.?\d|between|below|above)|(?:range|ranges|vary|varies) from \w+.{0,46}? to )/i]
];
const outline=/\b(?:illustrat\w*|schematic|sketch\w*|diagram[s]?|apparatus|configuration|layout|algorithm|workflow|setup|design|architecture|experimental scheme|geometry|defined in|as shown|propose[sd]?|set(?:up|ting)?|we (?:use|choose|fix|assume|consider|define|impose|simulate|vary)|were (?:chosen|fixed|used)|is (?:chosen|fixed|defined|used))\b/i;
const provenance=/\b(?:as shown|as illustrated|as depicted|as suggested|as presented|as can be seen|as seen|cf\.?|see|from|in|according to) (?:the )?(?:figs?\.?|figures?|panels?)\b/i;
const connective=/\b(?:this|these|here|both|however|in contrast|whereas|indeed|therefore|thus|consequently|the (?:plots?|curves?|pattern|figure|slope|points?|data|graph|results?|panels?|distributions?)|panels?|curves?|plots?|simulation results?|compared (?:to|with)|as expected|we see|it is evident)\b/i;
const other=/\b(?:tables?|appendix|equation|supplementary material|algorithm) (?:[A-Z]\b|\(?\d)/i;
const setup=/\b(?:is|are|was|were|be|have been) (?:also )?(?:plotted|recorded|drawn|labeled|labelled|shown|depicted|displayed|presented|summarized) (?:in|for|by|on|as)|\b(?:as a function of|we (?:compare|plot|present|report|display|show|measure|record|list)|colour[s]? (?:represent|denote)|is proportional to the (?:area|size))\b/i;
const review={
  observation:'Find the visible feature and name the measured quantity and panel.',
  inference:'Separate the observation from its explanation. Check what rules out alternatives.',
  comparison:'Identify the baseline, common conditions and uncertainty on both sides.',
  trend:'Check the direction, interval and axis scale against the source.',
  feature:'Locate this feature and check its dependence on the plotted conditions.',
  quantity:'Check the value, units, uncertainty and the point where it was read.'
};
const span=r=>({start:r.start,end:r.end});
function focus(s,m,doc){
  // Project whitespace-compacted language back to the masked UTF-16 source.
  const t=doc.masked.slice(s.start,s.end);
  let off=0,start=null;
  for(const w of t.matchAll(/\S+/gu)){
    const stop=off+w[0].length;
    if(m.index>=off&&m.index<stop)start=s.start+w.index+m.index-off;
    const last=m.index+m[0].trimEnd().length;
    if(start!==null&&last<=stop){
      const end=s.start+w.index+last-off;
      if(doc.visible.slice(start,end).replace(/\s+/g,' ')===m[0].trimEnd())return {start,end};
      break;
    }
    off=stop+1;
  }
  return null;
}
function classify(doc,s,delta,intro){
  const t=s.plain;
  if(!t||s.n<3||delta&&other.test(t))return null;
  const matches=grade.map(([role,pat])=>[role,pat.exec(t)]).filter(([,m])=>m);
  if(!matches.length)return null;
  const [role,match]=matches[0];
  const take=outline.test(t)||setup.test(t);
  const frame=intro.plain;
  const background=/\b(?:defined|denoted|labeled|labelled|described|represented|modeled|modelled) (?:by|as|using|in)|\b(?:diagram|geometry|schematic|apparatus|experimental setup|setup|illustration of|layout of|design of|an example of (?:a|the))\b/i.test(frame);
  const protocol=/\b(?:our |the |this )?(?:simulation|experiment|procedure|algorithm|method|model|design|configuration|apparatus|setup) (?:is|was|remains) (?:quite |very |almost )?(?:the same|similar|different|identical|comparable) (?:to|as|from)\b/i;
  if(protocol.test(t)&&!/\b(?:result|performance|accuracy|output|spectrum|error|response|trend)s?\b/i.test(t))return null;
  const direct=delta===0;
  const observed=role==='observation'||role==='inference';
  const explicit=connective.test(t)||observed||role==='feature'&&/\b(?:spectrum|resonances?|minim\w+|maxim\w+|peaks?|distributions?|signal[s]?|curves?|points?|modes?|response|lines?|states?|regions?)\b/i.test(t);
  if(delta<0&&!/\b(?:this|these|also|such|as (?:shown|seen|illustrated)|confirm\w*|evident|exemplif\w*)\b/i.test(intro.plain))return null;
  if(!direct&&background&&!/\b(?:as seen|as observed|the figure|panel|graph|curve|plot|displayed|these data)\b/i.test(t))return null;
  if(!direct&&role==='inference'&&/^(?:we (?:used?|choo?se|exclude[d]?|assume[d]?|select(?:ed)?)|due to|owing to|because of)\b/i.test(t))return null;
  if(!observed&&/\b(?:legend|colour|colou?r bar|encoding|font size|symbols?|markers?|shading|dashed lines?|red circles?)\b/i.test(t)&&/\b(?:denote[s]?|represent[s]?|correspond[s]? to|stand[s]? for|code[s]? for|labels?|mark[s]?)\b/i.test(t))return null;
  if(!direct&&delta>2&&!explicit&&role!=='feature')return null;
  if(!direct&&/\b(?:equation|appendix|theorem|lemma|algorithm)\b/i.test(t)&&!explicit)return null;
  if(!observed&&/\b(?:we (?:assume|expect|hypothesi[sz]e)|would require|we will|we shall|we plan|our goal|assumed to|(?:is|are|was|were) (?:expected|predicted|assumed)|may be able to)\b/i.test(t))return null;
  if(role==='quantity'&&(take||!direct&&!explicit&&delta!==1))return null;
  if(!observed&&take&&role!=='feature'&&matches.length===1&&!provenance.test(t)&&!/\b(?:relatively|nearly|approximately|almost) (?:flat|constant|linear|unchanged)\b/i.test(t)&&!/\b(?:than|at|above|below|well|the same)\b/i.test(match[0]))return null;
  if(!direct&&!observed&&take&&role!=='feature'&&!explicit)return null;
  if(!direct&&role==='quantity'&&/\b(?:is|are|curve) (?:drawn|plotted|displayed|corresponds?)\b/i.test(t))return null;
  // Give near, declarative readings priority. Never present this order as a
  // probability. Two slots leave room for an observation and its interpretation.
  const weight=5+(observed?2:0)+(matches.length>1?1:0)+(direct?1:0)+(explicit?1:0)
      -Math.min(3,Math.abs(delta))-(take&&!observed?2:0)-(delta<0?1:0);
  if(weight<3)return null;
  return {...span(s),sentence:s.id,focus:focus(s,match,doc),role,review:review[role],weight};
}
function readings(doc){
  const output=[];
  const keys=new Set(doc.figures.filter(f=>f.kind==='figure').flatMap(f=>[f.key,...f.labels]));
  for(const p of doc.paragraphs){
    if(['caption','references','proof'].includes(p.kind))continue;
    const entries=p.sentences.map(id=>{
      const s=doc.sentences[id],refs=s.refs.filter(r=>r.kind==='figure'||keys.has(r.key));
      return {s,refs,other:other.test(s.plain)||s.refs.some(r=>r.kind==='table')};
    });
    if(!entries.some(v=>v.refs.length))continue;
    const options=new Map(),mentions=[];
    for(const [j,a] of entries.entries()){
      if(!a.refs.length)continue;
      const links=a.refs.map(ref=>{
        const {f,panel,ambiguous}=resolved(doc,ref);
        const link={...span(ref),sentence:a.s.id,key:ref.key,number:ref.number||f?.number||'',panel:panel||ref.panel||'',
          figure:f?.kind==='figure'?f.id:null,ambiguous:!!ambiguous};
        if(f&&f.kind==='figure'){
          const matching=f.captions.filter(c=>!link.panel||!c.panel||c.panel===link.panel);
          const exact=matching.filter(c=>c.panel&&c.panel===link.panel);
          const caps=exact.length?exact:matching;
          if(caps.length===1)link.caption=span(caps[0]);
        }
        return link;
      });
      mentions.push(...links);
      for(let d=-1;d<=4;d++){
        const item=entries[j+d];
        if(!item)continue;
        if(d!==0&&(item.refs.length||item.other)){
          if(d>0&&(item.refs.length||item.s.refs.some(r=>r.kind==='table')||/\b(?:table|appendix|supplementary material)\b/i.test(item.s.plain)))break;
          continue;
        }
        const candidate=classify(doc,item.s,d,a.s);
        if(!candidate)continue;
        const prev=options.get(item.s.id);
        if(prev&&prev.weight>=candidate.weight)continue;
        options.set(item.s.id,{...candidate,distance:d,references:links});
      }
    }
    const ranked=[...options.values()].sort((a,b)=>b.weight-a.weight||a.sentence-b.sentence);
    // Preserve the earliest credible observation even when a later sentence
    // mentions the figure more explicitly, then add the best remaining cue.
    const early=[...options.values()].filter(x=>x.distance>=0&&x.weight>=4)
      .sort((a,b)=>a.sentence-b.sentence)[0];
    const top=[...new Set([early,...ranked].filter(Boolean))]
      .slice(0,2).sort((a,b)=>a.sentence-b.sentence).map(({weight,...a})=>a);
    if(top.length)output.push({paragraph:p.id,section:p.section,mentions,choices:top});
  }
  return output;
}
module.exports={readings};
