'use strict';

// Inspection cues are only navigation aids. No observed value, score or
// classification is derived from a word's presence in either statement.
const token=/[\p{L}\p{N}]+(?:[-‐‑–−/][\p{L}\p{N}]+)*/gu;
const stop=new Set('a able above achieved after also an and appear approach are as at based be because been before being below between both by can cm cm2 corresponding could data db dbm demonstrated depending did different do does due each easily equal ev evaluated even exhibit exhibited exhibits expressed fabricated fig figs figure figures for found from fs further ghz got had has have here high higher how however hz i if ii important in indicate indicates individual into investigated is it its k kg khz kw large lower ma main mainly maximums may measured measurement measurements mev mhz min mm more moreover most ms much mv mw n namely new nm ns observe observed obtain obtained of on only or other our out over paper particularly percent percentage pm possible present produced proposed provide provides ps reached reported represented respectively result resulting results reveal revealed reveals s science seen several show showed shown shows significantly since some specifically study such system table technology tested than that the their then there therefore these this those through thus thz to total two typical under up use used using v value values very via w was we well were when where which while will with work would μm μs μw'.split(' '));
const physical=/^(?:(?:photo|magneto|thermo|electro)?(?:conductivit(?:y|ies)|responsivit(?:y|ies)|absorpt(?:ion|ance)|luminescence|resistan(?:ce|t)|resistivit(?:y|ies)|emission|detectivit(?:y|ies)|reflection|response|responses)|noise|system|bandgap|bandwidth|gap|speed|field|area|resolution|band|deviation|delay|constant|sensitivity|absorbance|signal|strength|detectivity|diameter|height|wavelength|frequency|contrast|purity|temperature|transmission|intensity|slope|probability|fidelity|coherence|power|visibility|duration|time|coupling|gain|current|density|index|voltage|depth|efficienc(?:y|ies)|life[-‐]?time|distance|range|energy|length|size|width|linewidth|thickness|phase|angle|loss|accuracy|ratio|error|factor|bias|threshold|precision|output|rate|limit|efficacy|yield|reflectivity|magnetization|detection|mobility|noise-equivalent|quality|wavenumber|strain|stability|transmittance|shift|capacitance)s?$/i;
const kind=[
  ['statistic',/^(?:average[ds]?|mean|median|typical(?:ly)?|maximum|maximal|minimum|minimal|max|min|peak|rms|standard|worst|best|total|partial|component|absolute|relative|nominal|overall|cumulative|largest|smallest|highest|lowest|fastest|initial|final|ideal|intrinsic|external|internal|unconditional|conditional|normalized|effective)$/i],
  ['comparison',/^(?:zero|without|versus|compared|baseline|reference|ground|control|background|bare|pristine|before|after|within|below|above|under|larger|smaller|lower|higher|over|exceed\w*|at[-‐]least|doubled|increase\w*|decrease\w*|ris(?:e[sn]?|ing)|improv\w*|reduc\w*|enhanc\w*|suppress\w*|declin\w*|unable|never|not|no|less|per|against)$/i],
  ['condition',/^(?:ambient|room|cryogenic|continuous(?:-wave)?|pulsed|pulse|dark|bright|applied|fixed|bias(?:ed)?|unbiased|activated|saturated|anneal\w*|uncoated|coated|(?:un|non)?doped|doping|normal|parallel|perpendicular|transverse|longitudinal|vertical|horizontal|circular|linear|direct|alternating|ac|dc|free|vacuum|air|pump|mode|wavelength|(?:blue|orange|red|green|infrared|visible)(?:[-‐‑]emitting)?|aqueous|resonan(?:ce|t)|single[-‐]?\w*|double[-‐]?\w*|multi[-‐]?\w*|thermal|static|dynamic|channel|cycle|trial|input|drive|output|illumination)$/i],
  ['method',/^(?:simulat\w*|experiment\w*|theor\w*|numerical\w*|model\w*|predict\w*|estimate\w*|target\w*|potential(?:ly)?|calculat\w*|expected|projected|design(?:ed)?|optimized|measured|observed|tested|Ramsey|Rabi|CPMG|Hahn|echo|differential|directly|indirect(?:ly)?|according)$/i],
  ['quantity',physical],
  ['object',/^(?:sample|group|cell|device|system|array|resonator|sensor|resistor|detector|junction|surface|cavity|capacitor|antenna|gate|specimen|layer|substrate|substrates|film|wire|material|region|qubit|atom|photon|core|crystal|photodiode|waveguide|coupler|particle|laser|fiber|fibre|circuit|transistor|chip|port|coil|rod|tube|dot|cylinder|sphere|electrode|mode|pump|electron|hole|channel|component|platform|structure)s?$/i]
];
const label=/^(?:[A-ZΑ-Ω][A-ZΑ-Ω0-9]{1,13}|(?:[\p{L}]+[-‐‑–−]?\d+|\d+[\p{L}])[\p{L}\p{N}‐‑–−/-]*|[\p{Lu}][\p{L}]+[A-Z][\p{L}]*)$/u;
const units=/^(?:\d+|[fpnuμmkgt]?(?:hz|s|v|a|w|m|ev|k|pa|j|t)|dbm?|[A-Za-zμ]+\/[A-Za-zμ]+|cm-?\d*|nm|k|ma|mm|um|min|sec|kg|percent)$/i;
const span=x=>({start:x.start,end:x.end});
const normalize=s=>s.toLowerCase().replace(/[‐‑–−]/g,'-').replace(/([a-z]{4})s$/,'$1');
const within=(s,q)=>s.start<=q.start&&q.start<q.end&&q.end<=s.end;
const limit=8;
function words(s,q){
  const arr=[];
  for(const m of s.text.matchAll(token)){
    const value=m[0],start=s.start+m.index,end=start+value.length;
    if(start<q.end&&end>q.start)continue;
    const key=normalize(value);
    const type=/^[A-Z]$/.test(value)&&arr.at(-1)?.type==='object'?'identifier':units.test(value)?null:kind.find(([_,re])=>re.test(value))?.[0]||
      (label.test(value)?'identifier':stop.has(key)||key.length<3?null:'term');
    const gap=start>=q.end?start-q.end:q.start-end;
    arr.push({start,end,type,key,gap});
  }
  return arr;
}
function cues(list,other){
  const peer=new Set(other.filter(x=>x.type).map(x=>x.key));
  const salience={statistic:6.8,comparison:3.9,condition:5.8,identifier:5.6,quantity:7.3,method:4.4,object:4.2,term:2.7};
  const ranked=[];
  for(const [i,x] of list.entries()){
    if(!x.type)continue;
    const shared=peer.has(x.key);
    const adjacent=list[i+1]?.type==='quantity'||list[i+1]?.type==='object'||list[i-1]?.type==='object';
    let score=salience[x.type]+3.3*Math.exp(-x.gap/52)+(shared?1.2:0);
    if(x.type==='term'&&adjacent)score+=2.4;
    if(x.type==='term'&&shared)score+=.7;
    if(x.type==='identifier'&&list[i-1]?.type==='object')score+=2.4;
    if(x.type==='condition'&&!shared)score+=1;
    if(x.type==='comparison'&&x.key==='per')score+=1.8;
    ranked.push({...span(x),kind:x.type,shared,score,key:x.key});
  }
  ranked.sort((a,b)=>b.score-a.score||a.start-b.start);
  const chosen=[],used=new Set();
  for(const x of ranked){
    if(used.has(x.key))continue;
    if(chosen.length===limit)break;
    used.add(x.key);
    chosen.push({...span(x),kind:x.kind,shared:x.shared});
  }
  return chosen.sort((a,b)=>a.start-b.start);
}
function inspectPair(a,q,b,r){
  if(!a||!b||!q||!r||!within(a,q)||!within(b,r))return null;
  const left=words(a,q),right=words(b,r);
  return {abstract:cues(left,right),body:cues(right,left)};
}
module.exports={inspectPair,words,limit};
