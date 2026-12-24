'use strict';

// Keep reported values and unit-bearing source ranges. Only convert units
// with a known scale and matching dimension. No inference of missing units.
const units=new Map();
function unit(dim,factor,names){
  for(const key of names)units.set(key,[dim,factor]);
}
unit('time',1,['s','second','seconds','sec']);
unit('time',1e-3,['ms','millisecond','milliseconds']);
unit('time',1e-6,['us','µs','μs','microsecond','microseconds']);
unit('time',1e-9,['ns','nanosecond','nanoseconds']);
unit('time',1e-12,['ps','picosecond','picoseconds']);
unit('time',1e-15,['fs','femtosecond','femtoseconds']);
unit('time',60,['min','minute','minutes']);
unit('time',3600,['h','hour','hours']);
unit('frequency',1,['Hz','hertz']);
unit('frequency',1e3,['kHz','kilohertz']);
unit('frequency',1e6,['MHz','megahertz']);
unit('frequency',1e9,['GHz','gigahertz']);
unit('frequency',1e12,['THz','terahertz']);
unit('field',1,['T','tesla']);
unit('field',1e-3,['mT','millitesla']);
unit('field',1e-6,['µT','μT','uT','microtesla']);
unit('field',1e-9,['nT','nanotesla']);
unit('field',1e-12,['pT','picotesla']);
unit('field',1e-15,['fT','femtotesla']);
for(const [prefix,scale] of [['',1],['m',1e-3],['µ',1e-6],['μ',1e-6],['u',1e-6],['n',1e-9],['p',1e-12],['f',1e-15]]){
  unit('field spectral amplitude',scale,[prefix+'T/√Hz',prefix+'T/Hz½']);
  unit('length spectral amplitude',scale,[prefix+'m/√Hz']);
}
unit('energy',1,['eV']);
unit('energy',1e3,['keV']);
unit('energy',1e6,['MeV']);
unit('energy',1e9,['GeV']);
unit('energy',1e-3,['meV']);
unit('energy',1e-6,['µeV','μeV','ueV']);
unit('energy',1e-9,['neV']);
unit('temperature',1,['K','kelvin']);
unit('temperature',1e-3,['mK','millikelvin']);
unit('temperature',1e-6,['µK','μK','uK','microkelvin']);
unit('celsius',1,['°C']);
unit('phase',1,['rad','radians','radian']);
unit('phase',1e-3,['mrad']);
unit('phase',Math.PI/180,['°','degrees']);
unit('length',1,['m','metres','meters','meter','metre']);
unit('length',1e3,['km','kilometres','kilometers']);
unit('length',1e-2,['cm','centimetres','centimeters']);
unit('length',1e-3,['mm','millimetres','millimeters']);
unit('length',1e-6,['µm','μm','um','micrometres','micrometers']);
unit('length',1e-9,['nm','nanometres','nanometers']);
for(const [name,scale] of [['m',1],['mm',1e-3],['µm',1e-6],['μm',1e-6],['um',1e-6],['nm',1e-9],['cm',1e-2]]){
  unit('area',scale**2,[name+'²',name+'2']);
  unit('volume',scale**3,[name+'³',name+'3']);
}
unit('power',1,['W','watt','watts']);
unit('power',1e-3,['mW','milliwatts']);
unit('power',1e-6,['μW','µW','uW','microwatts']);
unit('power',1e-9,['nW','nanowatts']);
unit('voltage',1,['V','volt','volts']);
unit('voltage',1e-3,['mV','millivolts']);
unit('current',1,['A','ampere','amperes']);
unit('current',1e-3,['mA','milliamperes']);
unit('percent',1,['%','percent','per cent']);
unit('percentage point',1,['percentage point','percentage points']);
unit('decibel',1,['dB','decibels']);
unit('counts',1,['counts','count']);
unit('dimensionless',1,['','1','a.u.','arb. units']);
const tags=[...units.keys()].filter(s=>s&&s!=='1').sort((a,b)=>b.length-a.length).map(s=>s.replaceAll('.','\\.')).join('|');
const numeric='[+−-]?(?:(?:\\d{1,3}(?:,\\d{3})+|\\d+)(?:\\.\\d+)?|\\.\\d+)(?:[eE][+-]?\\d+)?';
const pattern=new RegExp('(?<![\\p{L}\\p{N}_.:])('+numeric+')(?:\\s*(?:%\\s*(?=±)|%\\s*(?=\\\\pm))?(?:±|\\\\pm|\\+\\/-)\\s*('+numeric+')|\\((\\d+)\\))?(?:[\\s$~{}]*(?:\\\\[,;!]|\\\\(?:mathrm|text|si)\\s*\\{)?\\s*\\\\?('+tags+')(?![\\p{L}\\p{N}]))?','gu');
const number=x=>Number(String(x).replace('−','-').replaceAll(',',''));
const texUnits={femto:'f',pico:'p',nano:'n',micro:'µ',milli:'m',centi:'c',kilo:'k',mega:'M',giga:'G',tera:'T',
  second:'s',metre:'m',meter:'m',hertz:'Hz',tesla:'T',kelvin:'K',degree:'°',radian:'rad',watt:'W',
  volt:'V',ampere:'A',electronvolt:'eV',percent:'%',milliwatt:'mW',microsecond:'µs',degreeCelsius:'°C'};
function unitName(raw){
  return raw.trim().replace(/\\(?:mathrm|text|si|unit)\s*\{([^{}]+)\}/g,'$1')
    .replace(/\\([a-zA-Z]+|%)/g,(_m,key)=>texUnits[key]||key).replaceAll('μ','µ');
}
function describeUnit(label){
  const name=unitName(String(label||''));
  const [dim,factor]=units.get(name)||['unknown '+name,1];
  return {unit:name,dim,factor};
}
function quantities(text,offset=0){
  const vals=[];
  // Parse common siunitx notation as one source span. Skip unsupported
  // expressions as a whole, so a macro's exponent cannot become a reading.
  const flat=text.replace(/\\(?:SI|qty)\b\s*(?:\[[^\]]*\]\s*)?\{([^{}]{1,140})\}\s*\{([^{}]{1,140})\}/g,(raw,expr,label,at)=>{
    const t=expr.replace(/\s/g,'').replace(/\\pm|\+\/-/g,'±').replaceAll('−','-');
    const value=/^([+-]?(?:\d+(?:\.\d+)?|\.\d+))(?:\((\d+)\))?(?:[eE]([+-]?\d+))?(?:±(\d+(?:\.\d+)?(?:[eE][+-]?\d+)?))?$/.exec(t);
    if(value){
      const scale=10**Number(value[3]||0);
      const v=Number(value[1])*scale;
      const error=value[2]?Number(value[2])*scale*10**(-(value[1].split('.')[1]||'').length):Number(value[4]||0);
      if(Number.isFinite(v)&&Number.isFinite(error))
        vals.push({start:offset+at,end:offset+at+raw.length,raw,value:v,error,...describeUnit(label)});
    }
    return ' '.repeat(raw.length);
  });
  let consumed=0;
  for(const m of flat.matchAll(pattern)){
    if(m.index<consumed)continue;
    const prefix=text.slice(Math.max(0,m.index-85),m.index);
    const suffix=text.slice(m.index+m[0].length,m.index+m[0].length+55);
    const label=m[4]||(m[0].includes('%')?'%':'');
    if(/(?:\b(?:fig(?:ure)?s?|tables?|eqs?|equations?|refs?|sec(?:tion)?s?|panels?|appendix|supplementary notes?|theorem|lemma)\.?[~\s(]*(?:\d+[a-z]?\s*(?:,|and|or|to|[-–])\s*)*|\\(?:[a-z]*(?:ref|cite)[a-z]*|label)\*?\{[^}]*|\[)\s*$/i.test(prefix))continue;
    if(/^\d+[TH]$/.test(m[0])&&/^\s+(?:phase|structure|polymorph|lattice|crystal|monolayer)\b/i.test(suffix))continue;
    if(!label){
      if(/^[\p{L}_]/u.test(suffix)||/^(?:1[89]|20)\d{2}$/.test(m[1]))continue;
      if(/(?:[a-zA-Z]\s*|[,\s:]|^)\($/.test(prefix)&&/^\)(?!\s*(?:×|\\times)\s*10)/.test(suffix))continue;
      if(/(?:[/^_]\{?|[-–])$/.test(prefix)&&!m[2]&&!m[3])continue;
      if(/^\d+$/.test(m[0])&&/\b[A-Z]\s+$/.test(prefix))continue;
      if(/(?:\]|\))$/.test(prefix)&&/^[−+-]/.test(suffix))continue;
      if(/^(?:\/(?:[a-zA-Z]|\d)|[-‐‑–][a-zA-Z])/.test(suffix))continue;
    }
    let value=number(m[1]),error=m[2]?Math.abs(number(m[2])):0;
    if(m[3]){
      const [base,pow='0']=m[1].split(/[eE]/);
      error=number(m[3])*10**(Number(pow)-(base.split('.')[1]||'').length);
    }
    if(!Number.isFinite(value)||!Number.isFinite(error))continue;
    const power=!label&&/^\s*\)?\s*(?:×|\\times)\s*10\s*(?:\^\s*(?:\{([+−-]?\d+)\}|([+−-]?\d+))|([+−-]\d+))/.exec(flat.slice(m.index+m[0].length));
    if(power){
      const scale=10**number(power[1]||power[2]||power[3]);
      const pos=m.index+m[0].length+power[0].length;
      const tail=new RegExp('^\\s*(?:\\\\[,!;]\\s*)?(?:\\\\(?:mathrm|text)\\{)?('+tags+')(?![\\p{L}\\p{N}])','u').exec(flat.slice(pos,pos+40));
      const end=pos+(tail?tail[0].length:0);
      consumed=end;
      if(!Number.isFinite(value*scale)||!Number.isFinite(error*scale))continue;
      const begin=power[0].includes(')')&&prefix.endsWith('(')?m.index-1:m.index;
      vals.push({start:offset+begin,end:offset+end,raw:text.slice(begin,end),value:value*scale,error:error*scale,...describeUnit(tail?.[1])});
      continue;
    }
    // Preserve unknown products and quotients as unverified units. Never
    // truncate e.g. a speed to a length and allow direct comparison.
    const compound=label&&/^(?:\/[^\s.,;]+|\^[-+−\d{}]+|[−-]\d+|[⁻¹²³]+)/.exec(suffix);
    const raw=m[0]+(compound?compound[0]:'');
    if(compound)consumed=m.index+raw.length;
    vals.push({start:offset+m.index,end:offset+m.index+raw.length,raw,value,error,...describeUnit(compound?label+compound[0]:label)});
  }
  return vals.sort((a,b)=>a.start-b.start);
}
function withUnit(q,label){
  return q.unit||!label?q:{...q,...describeUnit(label)};
}
function compatible(a,b){
  return a.dim===b.dim&&(!a.dim.startsWith('unknown')||a.unit===b.unit);
}
function close(a,b){
  return a===b||Math.abs(a-b)<=1e-7*Math.max(Math.abs(a),Math.abs(b));
}
function compare(a,b){
  if(!compatible(a,b))return null;
  const x=a.value*a.factor,y=b.value*b.factor;
  const bound=(a.error||0)*a.factor+(b.error||0)*b.factor;
  if(close(x,y))return 0;
  return Math.abs(x-y)<=bound||close(Math.abs(x-y),bound)?null:Math.sign(x-y);
}
function show(value){
  return Number.isFinite(value)?String(Number(value.toPrecision(7))):'–';
}
function display(q){
  return show(q.value)+(q.error?' ± '+show(q.error):'')+(q.unit?' '+q.unit:'');
}
const numberWords='zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty'.split(' ');
function countWord(s){
  if(s==null)return null;
  if(/^\d+$/.test(s))return Number(s);
  const i=numberWords.indexOf(s.toLowerCase());
  return i<0?null:i;
}
function sequence(text,offset=0){
  // Lists separated only by commas, whitespace and conjunctions can inherit
  // a single trailing unit. Never carry a unit through a new clause.
  const groups=[];
  for(const q of quantities(text,offset)){
    const last=groups.at(-1)?.at(-1);
    const gap=last?text.slice(last.end-offset,q.start-offset):'';
    if(!last||!/^(?:\s*[,;]\s*(?:and\s+|or\s+)?|\s+(?:and|or|to|through)\s+)$/i.test(gap))groups.push([]);
    groups.at(-1).push(q);
  }
  return groups.map(list=>{
    const labels=new Set(list.filter(x=>x.unit).map(x=>x.unit));
    return labels.size===1?list.map(q=>withUnit(q,[...labels][0])):list;
  });
}
module.exports={quantities,withUnit,compare,display,compatible,close,show,countWord,numberWords,describeUnit,sequence};
