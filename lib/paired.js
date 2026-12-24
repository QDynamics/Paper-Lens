'use strict';

const {quantities,compare,compatible,display,show}=require('./quantities');
const {fromSeries}=require('./datasets');
const {identify}=require('./legend');
const escapeRe=s=>s.replace(/[$.*+?^{}()|[\]\\]/g,'\\$&');
const same=(a,b)=>a.trim().replace(/\s+/g,' ').toLowerCase()===b.trim().replace(/\s+/g,' ').toLowerCase();
const rel=/\b(higher|greater|larger|lower|smaller)\s+than\b|\b(above|below|exceeds?|exceeded|surpasses?|surpassed)\b/gi;
const negated=/\b(?:not|never|neither|no|fails? to|except|without|doesn.t|didn.t|may|might|could|would|if|expected to)\b/i;
const operation=/\b(?:averag\w*|mean|median|maxim\w*|minim\w*|slope|peak\w*|integral|sometimes|usually|typically|between|outside|roughly|nearly|approximately|about)\b/i;
const allPoints=/\b(?:at|for|across|over)\s+(?:all|every|each|both)\b/i;
const position=/\b(?:at|when|for)\s+(?:(?:a |the )?[\w-]+\s*(?:=|of|is)\s*)?[$~]*$/i;
const observable=/\b(?:voltage|current|power|intensity|visibility|population|amplitude|contrast|frequency|temperature|time|delay|phase|detuning|probability|purity|fidelity|efficiency|coherence|lifetime|rate|transmission|resistance|energy|loss|error|gain|noise|bias|flux|density|speed|distance)\b/gi;
function differentObservable(text,series){
  if(!series.label)return false;
  const names=s=>(s.toLowerCase().match(observable)||[]);
  const inClaim=names(text),label=names(series.label);
  return !!(inClaim.length&&label.length&&!inClaim.some(w=>label.includes(w)));
}
function controlMention(text){
  const m=/\b(?:(drive|pump|field)[ -](?:is )?(on|off|enabled|disabled)|without (?:the )?(?:auxiliary )?(drive|pump|field)|(undriven|driven))\b/i.exec(text);
  if(!m)return null;
  return {name:(m[1]||m[3]||'drive').toLowerCase(),value:/^(?:on|enabled|driven)$/i.test(m[2]||m[4])?'on':'off',word:m[0],index:m.index};
}
function at(s,index,word){
  return {start:s.start+index,end:s.start+index+word.length};
}
function legendMatches(candidates,t){
  // A one-letter legend is case-sensitive. Exclude references, panels and commands.
  const claim=t.replace(/\\[a-zA-Z]*ref\*?\s*\{[^}]*\}|\b(?:fig(?:ure)?|table)s?\.?[~\s]*\d+(?:\s*\(?[a-z]\)?)?(?!\w)|\bpanel\s+\(?[a-z]\)?/gi,x=>' '.repeat(x.length));
  const matches=[];
  for(const item of candidates){
    if(!item.series)continue;
    const short=item.series.length===1;
    const regex=new RegExp('(?<![\\p{L}\\p{N}_])'+escapeRe(item.series)+'(?![\\p{L}\\p{N}_])',short?'gu':'giu');
    for(const m of claim.matchAll(regex)){
      if(short&&!/\b(?:curve|trace|series|line|channel|group|sample|device|set|case|protocol|control)\s+$/i.test(claim.slice(0,m.index))&&
        !/^\s+(?:curve|trace|line|series)\b/i.test(claim.slice(m.index+1)))continue;
      matches.push({item,start:m.index,end:m.index+m[0].length});
      if(matches.length>2)return matches;
    }
  }
  return matches.sort((a,b)=>a.start-b.start);
}
function dataLink(series,point){
  return {external:series.external,label:point==null?series.summary:
    (series.series||series.label||'Values')+' · '+display(series.xs[point])+' → '+display(series.ys[point]),point};
}
function comparison(s,candidates){
  const t=s.text,found=Array.from(t.matchAll(rel));
  if(!found.length)return null;
  const m=found[0],word=m[1]||m[2];
  const anchor=at(s,m.index,word);
  let pair=legendMatches(candidates,t);
  const status=(kind,title,why,links=[],target=anchor)=>({status:kind,title,why,anchor:target,links});
  const partial=(why,links)=>status('insufficient','Check the two series',why,links);
  // Resolve explicit sides and symbols on their own side of the comparison.
  // A contradiction with the legend cannot be settled by a numerical match.
  if(found.length===1){
    const split=m.index+m[0].length;
    const halves=[[0,t.slice(0,m.index)],[split,t.slice(split)]];
    const entries=[];
    for(const [start,half] of halves){
      const names=legendMatches(candidates,half),choice=identify(half,candidates,names);
      if(choice?.issue){
        const {part,why}=choice.issue;
        return status('insufficient','Confirm the two legend entries',why,choice.item?[dataLink(fromSeries(choice.item))]:[],
          at(s,start+part.index,part.word));
      }
      if(choice?.item){
        const p=choice.parts[0];
        entries.push({item:choice.item,start:start+p.index,end:start+p.index+p.word.length});
      }else if(names.length===1)entries.push({...names[0],start:start+names[0].start,end:start+names[0].end});
    }
    if(entries.length===2)pair=entries;
  }
  if(found.length!==1||pair.length!==2||pair[0].item===pair[1].item||
    pair[0].end>m.index||pair[1].start<m.index+m[0].length)
    return partial('A comparison needs two distinct, named series in the same panel. Match their order to the sentence.');
  const [a,b]=pair.map(p=>fromSeries(p.item));
  const links=[dataLink(a),dataLink(b)];
  if(negated.test(t)||operation.test(t)||/\b(?:but|whereas|while|except)\b|[;?]/i.test(t))
    return partial('Check the qualification, statistic or additional claim separately.',links);
  if(!same(a.label,b.label)||!same(a.xLabel,b.xLabel)||!compatible(a.xs[0],b.xs[0])||!compatible(a.ys[0],b.ys[0]))
    return partial('The axes have different labels or dimensions. Confirm the observable, units and independent variable.',links);
  if(!same(a.condition,b.condition)&&![a,b].every(r=>r.condition&&t.toLowerCase().includes(r.condition.toLowerCase())))
    return partial('Different stated conditions require an explicit comparison of those controls.',links);
  const subject=t.slice(0,m.index).split(/,|\b(?:shows?|indicates?|that)\b/i).at(-1)
    .replace(/^(?:at|when|for)\s+(?:a |the )?[\w-]+\s*(?:=|of|is)\s*[\d.]+\s*\S+\s+/i,'');
  if(differentObservable(subject,a))
    return partial('The quantity being compared does not match the y label “'+a.label+'”. Confirm which axis or variable the comparison concerns.',links);
  const values=quantities(t,s.start);
  const prefix=q=>t.slice(0,q.start-s.start);
  const points=values.filter(q=>position.test(prefix(q))&&compatible(q,a.xs[0]));
  const all=allPoints.test(t);
  if((!all&&points.length!==1)||(all&&points.length)||points[0]?.error)
    return partial('Give one measured x value or specify all sampled points. No interpolation or averaging is assumed.',links);
  const amounts=values.filter(q=>!points.includes(q));
  const change=amounts[0];
  if(change&&(amounts.length>1||all||change.error||change.value<0||!(/\bby\s*[$~]*$/i.test(prefix(change))||
    change.end<=anchor.start&&/^[\s$~]*$/.test(t.slice(change.end-s.start,m.index)))))
    return partial('The additional numerical statement needs a separate check.',links);
  const pairs=[];
  if(all){
    if(a.xs.length!==b.xs.length||a.xs.some((x,i)=>compare(x,b.xs[i])!==0))
      return partial('The sampling grids differ. Match the x coordinates or name a shared point.',links);
    if(/\bboth\b/i.test(t)&&a.xs.length!==2)return partial('The claim describes two points but the evidence contains a different number.',links);
    for(let i=0;i<a.xs.length;i++)pairs.push([i,i]);
  }else{
    const x=points[0];
    const select=series=>series.xs.flatMap((v,k)=>compare(v,x)===0?[k]:[]);
    const p=select(a),q=select(b);
    if(p.length!==1||q.length!==1)return partial('Both series need exactly one observation at '+display(x)+'. No interpolation was used.',links);
    pairs.push([p[0],q[0]]);
  }

  const higher=/^(?:higher|larger|greater|above|exceed|surpass)/i.test(word);
  const requested=controlMention(t);
  if(requested&&same(a.condition,b.condition)){
    const actual=controlMention(a.condition);
    if(!actual||actual.name!==requested.name)return partial('The linked series lack the requested control condition.',links);
    if(actual.value!==requested.value){
      return status('conflict','Check the comparison condition','The text specifies '+requested.word+' but both series specify '+actual.word+'.',
        [dataLink(a,pairs[0][0]),dataLink(b,pairs[0][1])],at(s,requested.index,requested.word));
    }
  }
  let result=null,open=null;
  for(const [i,j] of pairs){
    const l=a.ys[i],r=b.ys[j];
    const order=compare(l,r);
    const pointLinks=[dataLink(a,i),dataLink(b,j)];
    const detail='At '+display(a.xs[i])+', '+a.series+' gives '+display(l)+' and '+b.series+' gives '+display(r)+'.';
    if(order==null||!order&&(l.error||r.error)){
      open??=partial('The stated measurement intervals overlap. '+detail,pointLinks);
      continue;
    }
    if(order!==(higher?1:-1))return status('conflict','The plotted order disagrees',detail,pointLinks);
    if(change){
      let diff;
      const lv=l.value*l.factor,rv=r.value*r.factor;
      if(change.dim==='percent'&&rv>0)diff=100*Math.abs(lv-rv)/rv;
      else if(change.dim==='percentage point'&&l.dim==='percent')diff=Math.abs(lv-rv);
      else if(change.dim!=='percent'&&compatible(change,l))diff=Math.abs(lv-rv)/change.factor;
      else return partial('Check the unit of the difference and whether the denominator is positive. '+detail,pointLinks);
      const digits=change.raw.match(/\.(\d+)/)?.[1].length||0;
      if(!Number.isFinite(diff)||l.error||r.error)return partial('Review how uncertainty propagates into the reported difference. '+detail,pointLinks);
      if(Math.abs(diff-change.value)>.5*10**(-digits)+1e-9)
        return status('conflict','The stated difference disagrees',detail+' Relative to '+b.series+', the difference is '+show(diff)+' '+change.unit+'.',pointLinks,change);
    }
    result??=status('supported','Series order agrees',(all?'Checked '+pairs.length+' matched samples. ':'')+detail,pointLinks);
  }
  return open||result;
}
module.exports={comparison,legendMatches,dataLink,controlMention,differentObservable};
