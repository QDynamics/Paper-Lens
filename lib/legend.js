'use strict';

// These keys describe the source plot, never values inferred from pixels.
const options={
  yAxis:['left','right'],
  color:['black','blue','red','green','yellow','orange','purple','magenta','cyan','gray','white','brown','pink','teal','violet','navy'],
  lineStyle:['solid','dashed','dotted','dash-dotted'],
  marker:['circle','square','triangle','diamond','star','cross','plus','none']
};
const fields=Object.keys(options);
const names={yAxis:'vertical axis',color:'color',lineStyle:'line style',marker:'marker'};
function normalize(k,v){
  const s=v.trim().toLowerCase().replace(/^grey$/,'gray').replace(/^dash[ -]dot(?:ted)?$/,'dash-dotted');
  if(!s||options[k].includes(s))return s;
  throw Error('Use '+options[k].join(', ')+' or an empty field for '+k+'.');
}
const shape='(?:circles?|squares?|triangles?|diamonds?|stars?|cross(?:es)?|plus(?:es| signs?)?)';
const ink='(?:'+[...options.color,'grey'].join('|')+')';
const line='(?:dash[ -]dot(?:ted)?|dashed|dotted|solid)';
const object='(?:lines?|traces?|curves?|series|symbols?|points?|markers?|dots?)';
const beforeShape=new RegExp('\\b('+ink+'|'+line+')(?=(?:[ -]+(?:'+ink+'|'+line+'|open|filled|hollow|small|large))?[ -]+(?:'+shape+'|'+object+')\\b)','gi');
const afterShape=new RegExp('\\b(?:'+shape+'|'+object+')\\s+(?:(?:are|is|shown|drawn|plotted|marked|colored)\\s+){0,2}(?:in\\s+)?('+ink+'|'+line+')\\b','gi');
const markers=/\b(circles|squares|triangles|diamonds|stars|crosses|plus signs?|pluses|(?:circle|square|triangle|diamond|star|cross|plus)(?=[ -](?:markers?|symbols?|points?)))\b/gi;
const side=/\b(left|right)(?:[ -]hand)?[ -](?:(?:linear|log(?:arithmic|10)?)\s+)?(?:(?:y|vertical)[ -]?)?(?:axis|ordinate)\b/gi;
const opposite=/\b(?:y[- ]axis|vertical axis|ordinate)\s+(?:on|at)\s+(?:the\s+)?(left|right)\b/gi;
function keys(text){
  const parts=[];
  const seen=new Set();
  const remember=(key,value,index,word)=>{
    const id=key+'@'+index;
    if(seen.has(id))return;
    seen.add(id);
    parts.push({key,value,index,word});
  };
  const mark=(word,index)=>{
    const key=options.lineStyle.includes(word.toLowerCase())||/^dash/i.test(word)?'lineStyle':'color';
    remember(key,normalize(key,word),index,word);
  };
  for(const re of [side,opposite])for(const m of text.matchAll(re))remember('yAxis',m[1].toLowerCase(),m.index,m[0]);
  for(const m of text.matchAll(beforeShape))mark(m[1],m.index);
  for(const m of text.matchAll(afterShape))mark(m[1],m.index+m[0].length-m[1].length);
  for(const m of text.matchAll(markers)){
    // Geometric descriptions and common phrases are not marker claims.
    if(/\b(?:least|unit|nested|filled area|phase space|overlapping|two|three|four)\s*$/i.test(text.slice(0,m.index))||
        /^(?:[ -](?:of|in the plane|on the lattice|law|fit|method)\b)/i.test(text.slice(m.index+m[0].length)))continue;
    const word=m[0].toLowerCase();
    if(word==='crosses'&&!/\b(?:red|blue|purple|green|yellow|black|open|filled|the|with|as|and)\s+$/i.test(text.slice(0,m.index)))continue;
    const value=word.startsWith('cross')?'cross':word.startsWith('plus')?'plus':word.replace(/s$/,'');
    remember('marker',value,m.index,m[0]);
  }
  return parts.sort((a,b)=>a.index-b.index);
}
function attribute(row,k){
  if(row[k])return row[k];
  // A legacy name that exactly identifies a single legend feature.
  const label=(row.series||'').toLowerCase().replace(/^grey$/,'gray');
  if((k==='color'||k==='lineStyle')&&options[k].includes(label))return label;
  return '';
}
function identify(t,candidates,hits){
  const parts=keys(t);
  if(!parts.length)return null;
  const named=[...new Set(hits.map(x=>x.item))];
  const reject=(why,part=parts[0],item=null,status='insufficient')=>({issue:{why,part,status},item});
  if(named.length>1||parts.length>8||parts.some((p,i)=>parts.slice(0,i).some(q=>q.key===p.key&&p.value!==q.value)))
    return reject('Several legend entries or vertical axes are mentioned. Match each observation to one series.');
  if(parts.some(p=>/\b(?:not|rather than|instead of|unlike|except|neither|without|no)\s+(?:(?:the|a|an|on|in)\s+){0,3}$/i.test(t.slice(0,p.index))))
    return reject('The legend description is qualified or negated. Check its intended series.');
  if(named.length){
    const row=named[0];
    for(const p of parts){
      const v=attribute(row,p.key);
      if(!v)return reject('The data for “'+row.series+'” omit the '+names[p.key]+' needed to verify “'+p.word+'”.',p,row);
      if(v!==p.value)return reject('For “'+row.series+'”, the data specify '+names[p.key]+' “'+v+'”. The text says “'+p.word+'”.',p,row,'conflict');
    }
    return {item:row,parts};
  }
  // A missing field can conceal another match. Do not select by elimination
  // if the only apparent match depends on treating missing as different.
  const possible=candidates.filter(row=>parts.every(p=>!attribute(row,p.key)||attribute(row,p.key)===p.value));
  if(possible.length!==1)return reject(possible.length?
    'Several series fit these legend or axis details, or a field is missing. Name the curve.':
    'No single series matches every legend and axis detail. Confirm the panel, side, color and symbol.');
  const item=possible[0];
  const absent=parts.find(p=>!attribute(item,p.key));
  if(absent)return reject('The imported data omit the '+names[absent.key]+' needed to identify “'+absent.word+'”.',absent);
  return {item,parts};
}
module.exports={fields,normalize,identify,keys};
