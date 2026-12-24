'use strict';

const {quantities,sequence,compare,display,show,withUnit,compatible,close}=require('./quantities');
const {fromSeries,fromTable,keyMatches}=require('./datasets');
const {comparison,legendMatches,dataLink,controlMention,differentObservable}=require('./paired');
const {sampled}=require('./extrema');
const {identify}=require('./legend');

const direction=/\b(increas(?:e[sd]?|ing)|ris(?:e[sn]?|ing)|rose|grew|grows?|gained?|climbs?|improves?|higher|larger|decreas(?:e[sd]?|ing)|fall(?:s|ing)?|fell|declin(?:e[sd]?|ing)|drops?|dropped|lower|smaller|deca(?:y[sed]*|ying)|diminish(?:es|ed)?)\b/i;
const up=/^(?:increas|ris|rose|grew|grow|gain|climb|improv|higher|larger)/i;
function trend(t,series){
  t=t.replace(/\\(?:[a-zA-Z]*ref|[a-zA-Z]*cite[a-zA-Z]*|label)\*?(?:\[[^\]]*\])*\s*\{[^}]*\}/gi,s=>' '.repeat(s.length));
  const found=Array.from(t.matchAll(new RegExp(direction.source,'gi')),x=>({index:x.index,word:x[0],sign:up.test(x[0])?1:-1}));
  if(!found.length)return null;
  const candidates=found.map((m,i)=>{
    const before=t.slice(i?found[i-1].index+found[i-1].word.length:0,m.index);
    const clause=before.split(/[,;]|\b(?:when|as|while|with|whereas)\b/i).at(-1);
    const x=series?.xLabel&&wordsIn(series.xLabel,clause).length;
    const y=series?.label&&wordsIn(series.label,clause).length;
    const axis=x&&!y||!y&&/\b(?:as|when|while)\s+(?:the |an? )?(?:[\w-]+\s+){0,2}(?:delay|time|duration|temperature|spacing|voltage|field|power|frequency|x)\s*$/i.test(before);
    return {...m,axis:!!axis,obs:!!(y&&!x)};
  });
  const vertical=candidates.filter(m=>!m.axis);
  const chosen=vertical.find(x=>x.obs)||vertical[0];
  const horizontal=candidates.find(m=>m.axis);
  if(!chosen)return {...candidates[0],axisOnly:true};
  return {...chosen,backward:horizontal?.sign===-1,ambiguous:vertical.length>1&&
    !horizontal&&!/\b(?:as|when|while|with)\b/i.test(t.slice(vertical[0].index,vertical[1].index))};
}
const limits=(start,end,label)=>({start,end,label});
const endpoints=ys=>[ys[0],ys.at(-1)];
const claimWords=s=>s.toLowerCase().replace(/\\\w+\{[^}]*\}/g,' ').match(/[a-z]{3,}/g)||[];
const wordsIn=(label,t)=>claimWords(label).filter(k=>!['the','and','for','figure','panel','our','with','from','that','this','series','data','points'].includes(k)).filter(k=>t.toLowerCase().includes(k));
function locate(s,match){
  return match?limits(s.start+match.index,s.start+match.index+match.word.length,match.word):limits(s.start,s.end,'Claim');
}
function segmentCaptions(doc,f){
  const pieces=[];
  for(const cap of f.captions){
    const text=doc.visible.slice(cap.start,cap.end);
    const panels=Array.from(text.matchAll(/(?:\b[Pp]anel\s+|\()([a-zA-Z])(?:\)|[.:]\s)/g));
    if(cap.panel||!panels.length){
      pieces.push({...cap,text});continue;
    }
    for(const [i,m] of panels.entries()){
      const a=m.index+m[0].length,b=panels[i+1]?.index??text.length;
      pieces.push({panel:m[1].toLowerCase(),start:cap.start+a,end:cap.start+b,text:text.slice(a,b)});
    }
  }
  return pieces;
}

function captionSeries(cap){
  const t=cap.text;
  if(/\b(?:schematic|cartoon|conceptual (?:sketch|diagram))\b/i.test(t))return null;
  const groups=sequence(t,cap.start);
  const lists=groups.filter(x=>x.length>=2);
  let xs=[],ys=[];
  if(lists.length===2&&lists[0].length===lists[1].length){
    // Reversible forms, e.g. y at x = [..] is [..], and y = [..] at x = [..].
    const between=t.slice(lists[0].at(-1).end-cap.start,lists[1][0].start-cap.start);
    const yFirst=/\b(?:at|for|when|as|versus|against)\b/i.test(between);
    [xs,ys]=yFirst?[lists[1],lists[0]]:lists;
    if(!/respectively|\b(?:from|to|as|at|is|are|was|were|versus|for)\b/i.test(t))return null;
  }else if(lists.length===1){
    ys=lists[0];
    const prefix=t.slice(0,ys[0].start-cap.start);
    if(/\b(?:at|for|versus|against|over|with)\s+(?:the\s+)?(?:[\w-]+\s+){0,2}(?:delay|time|frequency|spacing|field|temperature|voltage|power|step|duration|bias)s?\s*(?:of|=|:)?\s*$/i.test(prefix))return null;
    if(/(?:delay|time|frequency|spacing|field|temperature|voltage|power)s?\s+(?:of\s+)?$/i.test(t.slice(0,ys[0].start-cap.start))&&
      !/\b(?:from|falls?|rises?|increases?|decreases?|measurements?|values?)\b/i.test(t))return null;
    if(!/\b(?:from|to|respectively|sequence|values?|measured|ranges?|increase\w*|decrease\w*|falls?|rises?|was|were|is|are|at)\b|[:=]/i.test(t))return null;
  }else if(!lists.length&&groups.length===2&&/\b(?:starts?|begins?|initial(?:ly)?|first)\b.+\b(?:ends?|final(?:ly)?|last)\b/is.test(t)){
    ys=groups.flat();
    if(ys[0].unit!==ys[1].unit&&(!ys[0].unit||!ys[1].unit))ys=ys.map(q=>withUnit(q,ys[0].unit||ys[1].unit));
  }else return null;
  if(ys.some(q=>!compatible(q,ys[0])))return null;
  if(xs.length&&xs.some(q=>!compatible(q,xs[0])))return null;
  const subject=/^\s*(?:(?:drive|field|pump)\s+(?:on|off)\.\s*)?(?:(?:the|measured|normalized|mean|average|fitted)\s+)*([\w-]+(?:\s+[\w-]+){0,3}?)\s+(?:at|values?|increases?|rises?|decreases?|falls?|declines?|drops?|starts?|is|are|was|were|as a function)\b/i.exec(t);
  return {xs,ys,start:cap.start,end:cap.end,series:'Caption',panel:cap.panel,label:subject?.[1]||'',condition:t};
}

function condition(t){
  const state=controlMention(t);
  return state?state.name+' '+state.value:'';
}
function selectSeries(candidates,t){
  if(!candidates.length)return null;
  const named=[...new Set(legendMatches(candidates,t).map(m=>m.item))];
  if(named.length>1)return null;
  if(named.length===1)return named[0];
  const legend=/\b(red|blue|green|yellow|orange|grey|gray|black|purple|magenta|cyan|solid|dotted|dashed|dash-dotted|warm|cold|hot|control|reference)\s+(?:curve|line|trace|series|points|symbols|markers)\b/i.exec(t);
  const namedCurve=/\b(?:curve|trace|series)\s+([A-Z0-9])\b/.exec(t);
  if(legend||namedCurve)return null;
  if(candidates.length===1)return candidates[0];
  const state=condition(t);
  if(!state)return null;
  const matched=candidates.filter(r=>condition(r.condition+' '+r.series)===state);
  return matched.length===1?matched[0]:null;
}

function resolved(doc,ref){
  const candidates=doc.figures.filter(f=>ref.number?(f.kind===ref.kind&&f.number===ref.number):f.key===ref.key||f.labels.includes(ref.key));
  if(candidates.length!==1)return {ambiguous:candidates.length>1};
  const f=candidates[0];
  const panel=f.labelPanels.find(p=>p.key===ref.key)?.panel||ref.panel;
  return {f,panel};
}
function slope(series){
  let {xs,ys}=series;
  if(xs.length!==ys.length&&xs.length)return {unclear:'The x and y lists have different lengths.'};
  if(xs.length){
    const dx=compare(xs.at(-1),xs[0]);
    if(!dx||xs.slice(1).some((x,i)=>compare(x,xs[i])!==dx))return {unclear:'The reported x values are not strictly ordered.'};
    if(dx<0){xs=xs.slice().reverse();ys=ys.slice().reverse();}
  }
  if(ys.some(q=>!compatible(q,ys[0])))return {unclear:'Values need compatible y units.'};
  const net=compare(ys.at(-1),ys[0]);
  const steps=ys.slice(1).map((y,i)=>compare(y,ys[i]));
  return {xs,ys,net,steps,mixed:steps.includes(1)&&steps.includes(-1),uncertain:steps.includes(null)};
}

// A net direction and the step ending at one explicitly named sample.
// Never interpret an unspecified dip as a value at an arbitrary minimum.
function stepClaim(s,series,m,terms){
  if(!m||series.external==null)return null;
  const tail=s.text.slice(m.index+m.word.length);
  const local=/^\s*(?:overall|in total|on balance)\s*,?\s*(?:but|although it|yet)\s+(?:it\s+)?(dip(?:s|ped)?|drops?|falls?|fell|decreases?|increases?|rises?|rose|climbs?)\s+at\s+/i.exec(tail);
  if(!local)return null;
  const {xs,ys}=series,word=local[1];
  const anchor=locate(s,{word,index:m.index+m.word.length+local.index+local[0].lastIndexOf(word)});
  const uncertain=why=>({status:'insufficient',title:'Check the local step',why,anchor});
  const vals=terms.flat();
  if(vals.length!==1||!xs.length||!compatible(vals[0],xs[0])||vals[0].error||
     /\b(?:never|not|nearly|around|only|between|after|before|below|above|if|might|could|may|relative|than|strictly|monotoni\w*)\b/i.test(s.text))
    return uncertain('Name the x coordinate of one measured step and separate it from other conditions.');
  const x=vals[0];
  const pre=s.text.slice(m.index+m.word.length+local[0].length,x.start-s.start);
  if(!/^\s*(?:(?:the\s+)?[\w-]+\s*(?:=|of)\s*)?[$~]*$/iu.test(pre))return uncertain('Name a measured x for the local step.');
  if(direction.test(s.text.slice(x.end-s.start))||/\b(?:before|but|except|after|only|then|unless)\b/i.test(s.text.slice(x.end-s.start)))
    return uncertain('Check the remaining claim separately from the local step.');
  const candidates=xs.flatMap((q,i)=>compare(q,x)===0?[i]:[]);
  if(candidates.length!==1||candidates[0]===0)return uncertain('A unique measured x and its preceding sample are required. No interpolation was used.');
  const j=candidates[0],i=j-1,last=ys.length-1;
  const net=compare(ys[last],ys[0]),change=compare(ys[j],ys[i]);
  const summary='From '+display(xs[0])+' to '+display(xs[last])+', the values go from '+display(ys[0])+' to '+display(ys[last])+'. ';
  const step='The step from '+display(xs[i])+' to '+display(xs[j])+' goes from '+display(ys[i])+' to '+display(ys[j])+'.';
  if(net==null||change==null||!net&&(ys[last].error||ys[0].error)||!change&&(ys[i].error||ys[j].error))
    return {...uncertain('Uncertainty intervals overlap. '+summary+step),points:[i,j]};
  if(net!==m.sign)return {status:'conflict',title:'The overall direction disagrees',why:summary+step,anchor:locate(s,m),points:[0,last]};
  if(change!==(up.test(word)?1:-1))return {status:'conflict',title:'The indicated step disagrees',why:summary+step,anchor,points:[i,j]};
  return {status:'supported',title:'Endpoints and sampled step agree',why:summary+step,anchor,points:[i,j]};
}
function checkClaim(s,series,m){
  const t=s.text;
  const r=slope(series);
  const partial=why=>({status:'insufficient',title:'Check the comparison range',why});
  const conflict=(title,why,anchor)=>({status:'conflict',title,why,anchor});
  if(r.unclear)return partial(r.unclear);
  if(/\?/.test(t))return partial('The sentence asks a question. No asserted trend was checked.');
  let {xs,ys}=r;
  if(m?.axisOnly)return partial('Only an x-axis direction was found. Specify how the measured quantity changes.');
  const state=condition(t),control=condition((series.condition||'')+' '+(series.series||''));
  if(state&&control&&state.split(' ')[0]!==control.split(' ')[0])return partial('The sentence and data describe different controls.');
  if(state&&control&&state!==control)return conflict('Check the control condition','The sentence describes '+state+' and the selected evidence describes '+control+'.');
  if(state&&!control)return partial('The selected evidence does not specify the on/off condition in the sentence.');
  for(const axis of ['x','y']){
    const token='(?:'+axis+'[- ]axis|'+(axis==='x'?'horizontal':'vertical')+' axis)';
    const spec='(linear|log(?:10|arithmic)?|ln)';
    const match=new RegExp('\\b(?:'+spec+'(?:[- ]scale)? '+token+'|'+token+' (?:is |uses? (?:a )?)?'+spec+')\\b','i').exec(t);
    if(!match)continue;
    const claim=(match[1]||match[2]).toLowerCase(),scale=series[axis+'Scale'];
    if(!scale)return partial('The '+axis+'-axis scale is missing from the linked data.');
    if((claim==='linear')!==(scale==='linear')||['ln','log10'].includes(claim)&&['ln','log10'].includes(scale)&&claim!==scale)
      return conflict('Axis scales disagree','The sentence says '+claim+' for the '+axis+' axis. The data specify '+scale+'.',locate(s,{index:match.index,word:match[0]}));
  }
  if(series.label&&claimWords(series.label).length&&wordsIn(series.label,t).length===0&&
    ((!series.identified&&!/\b(?:it|value|signal|curve|trace|quantity|series)\b/i.test(t))||
       differentObservable(t.slice(0,m?.index).split(/,/).at(-1),series)))
    return partial('The y label “'+series.label+'” is not clearly linked to the measured quantity in the sentence.');
  if(/\b(?:never|neither|no|not|fails? to|doesn.t|didn.t)\b/i.test(t.slice(Math.max(0,(m?.index||0)-38),m?.index)))return partial('A negated trend needs a direct check of the claim.');
  const terms=sequence(t,s.start);
  const local=stepClaim(s,series,m,terms);
  if(local)return local;
  if(m?.ambiguous)return partial('Several trends or curves appear in this sentence. Check the series and interval for each.');
  const extreme=sampled(s,series,terms,m);
  if(extreme)return extreme;
  const ranges=terms.filter(g=>g.length===2);
  const afterVerb=g=>m&&/^\s*(?:steadily\s+|monotonically\s+)?from\s*[$~]*$/i.test(
    t.slice(m.index+m.word.length,g[0].start-s.start));
  const xRange=ranges.find(g=>!afterVerb(g)&&xs.length&&g[0].unit&&compatible(g[0],xs[0])&&!compatible(g[0],ys[0]));
  let backward=false;
  if(xRange){
    const a=xs.findIndex(q=>compare(q,xRange[0])===0), b=xs.findIndex(q=>compare(q,xRange[1])===0);
    if(a<0||b<0||a===b)return partial('The requested x endpoints are missing or identical. Verify the axis unit and interval.');
    backward=b<a;
    ys=ys.slice(Math.min(a,b),Math.max(a,b)+1);
    xs=xs.slice(Math.min(a,b),Math.max(a,b)+1);
  }else if(xs.length&&m&&(m.backward||/\bas\b.+(?:decreas|fall|drop|declin)/i.test(t.slice(m.index+m.word.length))))backward=true;
  if(backward){xs=xs.slice().reverse();ys=ys.slice().reverse();}
  const [first,last]=endpoints(ys);
  const net=compare(last,first);
  const summary=display(first)+' → '+display(last)+(xs.length?' for '+display(xs[0])+' → '+display(xs.at(-1)):' in the stated order')+'.';
  const steps=ys.slice(1).map((y,i)=>compare(y,ys[i]));
  const yRange=ranges.find(g=>g!==xRange&&/\bfrom\s*$/i.test(t.slice(0,g[0].start-s.start).replace(/[$~]/g,'').trimEnd()));
  if(yRange){
    for(const [i,target] of endpoints(ys).entries()){
      const obs=yRange[i];
      if(!compatible(obs,target)){
        if(!obs.unit||!target.unit)return partial('One endpoint lacks the unit needed for comparison. '+summary);
        return conflict('Check the plotted unit',display(obs)+' and '+display(target)+' have different dimensions.',obs);
      }
      const delta=compare(obs,target);
      if(delta===null)return partial('The endpoint falls inside an uncertainty interval. '+summary);
      if(delta!==0)return conflict('Check the reported endpoints','The sentence gives '+display(obs)+' at the '+(i?'end':'start')+'. Evidence gives '+display(target)+'. '+summary,obs);
    }
  }
  if(!m&&!yRange&&xs.length){
    const vals=terms.flat();
    const xValue=vals.find(q=>/\b(?:at|for|when)\s+(?:[\w-]+\s*(?:=|of)\s*)?[$~]*$/i.test(t.slice(0,q.start-s.start))&&compatible(q,xs[0]));
    const yValue=vals.find(q=>q!==xValue&&compatible(q,ys[0]));
    if(xValue&&yValue&&vals.length===2){
      const i=xs.findIndex(x=>compare(x,xValue)===0);
      if(i<0)return partial('The data have no observation at '+display(xValue)+'. No interpolation was used.');
      const cmp=compare(ys[i],yValue);
      const detail='At '+display(xValue)+' the source gives '+display(ys[i])+'. The sentence gives '+display(yValue)+'.';
      if(cmp==null||/\b(?:below|above|less than|more than|at least|at most)\b/i.test(t))return {...partial('The interval or bound requires a separate check. '+detail),point:i};
      if(cmp)return {...conflict('Point value disagrees',detail,yValue),point:i};
      return {status:'supported',title:'Point value agrees',why:detail,anchor:yValue,point:i};
    }
  }
  if(!m&&!yRange)return partial('The reference is linked but no testable direction or endpoint pair was found.');
  if(m){
    if(net===null||steps.includes(null))return partial('Reported error intervals overlap. An ordered difference is unresolved. '+summary);
    if(steps.includes(1)&&steps.includes(-1)){
      if(/\b(?:strictly|monotoni\w*|steadily|at every|throughout)\b/i.test(t)){
        const i=steps.findIndex(x=>x===-m.sign);
        const detail=xs.length?'From '+display(xs[i])+' to '+display(xs[i+1])+', the values go from '+display(ys[i])+' to '+display(ys[i+1])+'. ':'';
        return {...conflict('A step reverses direction',detail+'The selected series changes direction. '+summary),
          points:series.external!=null?[series.ys.indexOf(ys[i]),series.ys.indexOf(ys[i+1])]:undefined};
      }
      if(!/\b(?:overall|net|from)\b/i.test(t))return partial('The points change direction. Specify the interval or say whether the claim concerns only the endpoints. '+summary);
    }
    if(m.sign!==net)return conflict('Trend and evidence disagree','The claim says “'+m.word+'”. The linked values give '+summary);
    if(steps.includes(0)&&/\bstrictly\b/i.test(t))return conflict('An interval is flat','At least two successive points are equal. '+summary);
    const change=terms.flat().find(q=>/\bby\s*[$~]*$/i.test(t.slice(0,q.start-s.start)));
    if(change){
      let expected;
      if(change.dim==='percent'){
        if(first.value<=0)return partial('A relative change requires a positive reference here. Check the baseline.');
        expected=100*Math.abs(last.value*last.factor/(first.value*first.factor)-1);
      }else if(change.dim==='percentage point'&&first.dim==='percent')expected=Math.abs(last.value-first.value);
      else if(compatible(change,first))expected=Math.abs(last.value*last.factor-first.value*first.factor)/change.factor;
      else return partial('The change and the axis use incompatible units.');
      const decimals=String(change.value).split('.')[1]?.length||0;
      if(Math.abs(expected-Math.abs(change.value))>.5*10**(-decimals)+1e-9){
        if(first.error||last.error)return partial('Check propagation of the stated endpoint errors. '+summary);
        return conflict('Check the baseline and change','From those endpoints the change is '+show(expected)+' '+change.unit+'. '+summary,change);
      }
    }
  }
  return {status:'supported',title:'Reported comparison agrees',why:'The checked values agree with the stated comparison. '+summary};
}

function clauses(s,rows){
  if(rows.length<2)return [s];
  const joins=Array.from(s.text.matchAll(/\s*,?\s+\b(?:whereas|while)\s+/gi));
  if(joins.length!==1)return [s];
  const {index,0:sep}=joins[0];
  const parts=[[0,index],[index+sep.length,s.text.length]].map(([a,b])=>({...s,text:s.text.slice(a,b),
    start:s.start+a,end:s.start+b}));
  if(!parts.every(c=>direction.test(c.text)))return [s];
  const ids=parts.map(c=>{
    const found=legendMatches(rows,c.text),check=identify(c.text,rows,found);
    if(check)return check.item;
    return found.length===1?found[0].item:null;
  });
  return ids.every(Boolean)&&ids[0]!==ids[1]?parts:[s];
}
function checkCaptionKeys(doc,data,index,emit){
  if(!data.length)return;
  const captions=doc.sentences.filter(s=>s.kind==='caption');
  for(const f of doc.figures){
    if(f.kind!=='figure'||doc.figures.some(g=>g!==f&&g.kind===f.kind&&(g.key===f.key||g.number===f.number)))continue;
    const rows=data.filter(row=>keyMatches(row.figure,f,f));
    if(!rows.length)continue;
    for(const cap of index.get(f.id)){
      const panel=cap.panel||'';
      const candidates=rows.filter(q=>q.panel===panel);
      if(!candidates.length)continue;
      for(const s of captions){
        const start=Math.max(s.start,cap.start),end=Math.min(s.end,cap.end);
        if(end<=start)continue;
        const t=doc.visible.slice(start,end);
        const hits=legendMatches(candidates,t);
        if(new Set(hits.map(x=>x.item)).size!==1)continue;
        const choice=identify(t,candidates,hits);
        if(!choice?.issue||!choice.item)continue;
        const {why,part,status}=choice.issue;
        emit(s,{rule:'caption-legend',channel:'evidence',status,figure:f.key,panel,scope:'Imported data',
          title:status==='conflict'?'Caption and legend disagree':'Check the caption legend',
          anchor:locate({start},part),evidence:[dataLink(fromSeries(choice.item))],why,
          action:'Check the exported figure and the caption against this panel’s series key.'});
      }
    }
  }
}
function checkFigures(doc,data,emit){
  const index=new Map(doc.figures.map(f=>[f.id,segmentCaptions(doc,f)]));
  checkCaptionKeys(doc,data,index,emit);
  for(const original of doc.sentences){
    if(original.kind==='caption')continue;
    const relevant=original.refs.filter(r=>r.kind==='figure'||r.kind==='table'||doc.figures.some(f=>f.labels.includes(r.key)));
    if(!relevant.length)continue;
    for(const ref of relevant){
      const {f,panel=ref.panel,ambiguous}=resolved(doc,ref);
      const id=(f?.key||ref.key)+(panel?' ('+panel+')':'');
      const caps=f?index.get(f.id):[];
      const options=panel?caps.filter(c=>c.panel===panel):caps;
      const cap=options.length===1?options[0]:null;
      const target=data.filter(x=>keyMatches(x.figure,ref,f));
      const matching=target.filter(x=>panel?x.panel===panel:!x.panel);
      for(const s of relevant.length===1?clauses(original,matching):[original]){
        const m=trend(s.text);
        const links=cap?[limits(cap.start,cap.end,'Caption '+id)]:f?[limits(f.start,Math.min(f.end,f.start+120),'Reference '+id)]:[];
        const key=matching.length?identify(s.text,matching,legendMatches(matching,s.text)):null;
        const imported=key?key.item:selectSeries(matching,s.text);
        const fromTab=f&&fromTable(doc,f);
        const source=imported?'Imported data':fromTab?'LaTeX table':cap?'Caption only':'Reference only';
        const base={channel:'evidence',scope:source,figure:f?.key||ref.key,panel,anchor:locate(s,m),evidence:links};
        if(s!==original)base.pairedClauses=original.id;
        const missing=(why,action)=>emit(s,{...base,rule:'figure-link',status:'insufficient',anchor:ref,
          title:'Check '+id,why,action:action||'Link the exact panel, series and comparison interval.'});
        if(ambiguous){missing('More than one item uses this label or number.');continue;}
        if(relevant.length!==1){missing('Several figures share this sentence. The individual comparisons were not assigned.');continue;}
        if(!f&&!target.length){missing('No matching figure, table or data series accompanies this text.','Check the reference key or add data with the same label.');continue;}
        const significance=()=>{
          const sig=/\b(?:statistically significan\w*|significantly|significant (?:increase|decrease|change|difference))\b/i.exec(s.text);
          if(sig&&!/\b(?:no|not|never)\s*$/i.test(s.text.slice(0,sig.index)))
            emit(s,{...base,rule:'figure-significance',anchor:locate(s,{index:sig.index,word:sig[0]}),status:'insufficient',title:'Check the statistical comparison',
              why:'A visual difference or separation of error bars does not establish statistical significance.',
              action:'Identify the test, sample size, uncertainty definition and any multiple-comparison correction.'});
        };
        const paired=comparison(s,matching);
        if(paired){
          const {links:points,...detail}=paired;
          if(matching.length)base.scope='Imported data';
          links.push(...points);
          emit(s,{...base,rule:'figure-comparison',...detail,action:'Verify both legend entries, the sampling interval and the reference for any relative change.'});
          significance();
          continue;
        }
        if(key?.issue){
          const {part,status,why}=key.issue;
          if(imported)links.push(dataLink(fromSeries(imported)));
          emit(s,{...base,scope:'Imported data',rule:imported?'figure-comparison':'figure-link',anchor:locate(s,part),
            title:status==='conflict'?'Legend and data disagree':'Confirm the legend entry',status,why,
            action:'Match the panel, vertical axis and legend to the data supplied for this curve.'});
          continue;
        }
        if(!cap&&!imported&&!fromTab&&options.length!==1){
          missing(panel?'No unique caption or data series was found for panel '+panel+'.':'A unique panel could not be selected.');continue;
        }
        if(target.length&&!imported){
          missing('The imported panel or legend does not identify one series for this claim.');continue;
        }
        const captions=cap&&captionSeries(cap);
        const series=imported?fromSeries(imported):(fromTab||captions);
        if(imported&&key?.parts?.some(p=>p.key!=='yAxis'))series.identified=true;
        if(!series){
          missing('This caption has no unambiguous numerical sequence. An image alone does not verify the claim.','Check the plotted values or attach a table with x, y and units.');continue;
        }
        if(!imported&&fromTab)links.push(limits(series.start,series.end,'Numerical table'));
        else if(!imported&&captions)links.push(limits(captions.ys[0].start,captions.ys.at(-1).end,'Reported values'));
        const targetTrend=trend(s.text,series);
        base.anchor=locate(s,targetTrend);
        const result=checkClaim(s,series,targetTrend);
        if(imported)for(const i of result.points||[result.point])links.push(dataLink(series,i));
        if(!result.anchor)delete result.anchor;
        emit(s,{...base,rule:'figure-comparison',...result,action:result.status==='supported'?
          'Verify the legend, sampling conditions and errors before drawing a mechanism conclusion.':
          'Check '+id+', the control, units, endpoints and uncertainty. Correct the source or narrow the claim.'});
        significance();
        if(imported&&captions){
          const sameN=captions.ys.length===series.ys.length;
          const compatibleX=captions.xs.length===series.xs.length&&captions.xs.every((x,i)=>compare(x,series.xs[i])===0);
          const differences=sameN&&compatibleX?captions.ys.map((y,i)=>compare(y,series.ys[i])):[];
          if(differences.some(v=>v===1||v===-1)){
            const i=differences.findIndex(v=>v===1||v===-1);
            emit(s,{...base,rule:'caption-data',anchor:captions.ys[i],evidence:[...links.filter(v=>v.external==null),dataLink(series,i)],title:'Caption and data differ',status:'conflict',
              why:'At '+display(series.xs[i])+', the caption gives '+display(captions.ys[i])+' and the imported series gives '+display(series.ys[i])+'.',
              action:'Check the dataset revision, rounding and the plotted panel.'});
          }else if(!sameN||!compatibleX||differences.includes(null)){
            emit(s,{...base,rule:'caption-data',anchor:cap,status:'insufficient',title:'Caption alignment remains open',
              why:'The caption values and data lack an unambiguous one-to-one match at the same x coordinates.',
              action:'Confirm the units, uncertainties and subset of points in the caption.'});
          }
        }
      }
    }
  }
}

module.exports={checkFigures,segmentCaptions,captionSeries,checkClaim,trend,resolved};
