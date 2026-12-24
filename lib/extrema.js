'use strict';

const {compatible,compare,display}=require('./quantities');

// Check an extremum of sampled points. This makes no statement about a
// continuous function, a fitted peak, the largest local feature or significance.
const extrema=/\b(?:highest|lowest|maximum|minimum|maximal|minimal|peak(?:s|ed)?|trough)\b/gi;
const unsupported=/\b(?:local(?:ly)?|fit(?:ted)?|interpolat\w*|estimated|extrapolat\w*|model(?:led|ed)?|predicted|continuous(?:ly)?|peak-to-peak|half[- ]maximum|significan\w*|potential(?:ly)?|may|might|can|would|could|if|not|no|never|fails? to|doesn.t|didn.t|at (?:most|least)|above|below|greater|less|smaller|roughly|around|approximately|about|near(?:ly)?|beyond|before|after|except|only when|up to|within|other than|first|last|second|final|initial)\b/i;
const xPrep=/\b(?:at|when|for)\s+(?:(?:a |the )?([\p{L}_-]+)\s*(?:of|=|is)\s*)?[$~]*$/iu;
function stripCommands(t){
  return t.replace(/\\(?:[a-zA-Z]*ref|[a-zA-Z]*cite[a-zA-Z]*|label)\*?(?:\[[^\]]*\])*\s*\{[^}]*\}/gi,s=>' '.repeat(s.length));
}
function sampled(s,series,groups,direction){
  const t=stripCommands(s.text),hits=Array.from(t.matchAll(extrema));
  if(!hits.length)return null;
  const hit=hits[0],sign=/^(?:minim|lowest|trough)/i.test(hit[0])?-1:1;
  const name=sign===1?'maximum':'minimum';
  const anchor={start:s.start+hit.index,end:s.start+hit.index+hit[0].length};
  const partial=(why,pos=anchor,points)=>({status:'insufficient',title:'Check the sampled '+name,why,anchor:pos,points});
  const conflict=(why,pos,points)=>({status:'conflict',title:'Check the reported '+name,why,anchor:pos,points});
  const {xs,ys}=series;
  const words=t.replace(/\\(?:SI|qty)\b\s*(?:\[[^\]]*\]\s*)?\{[^{}]*\}\s*\{[^{}]*\}/g,' ');
  if(direction||hits.length!==1||unsupported.test(words)||/[<>≤≥≈]|\\(?:leq?|geq?|sim|approx)\b/.test(t)||
    /\b(?:width|halfwidth|linewidth|FWHM|uncertaint\w*|variance|error|regime|threshold|subset|restricted|exceeds?|interval|except)\b/i.test(words))
    return partial('Separate each definite maximum or minimum from local, fitted, qualified or statistical claims.');
  if(!xs.length||xs.length!==ys.length||xs.some(q=>q.error))
    return partial('Unambiguous x coordinates are needed for each measured value.');
  const xName=(series.xLabel||'').trim().toLowerCase(),yName=(series.label||'').trim().toLowerCase();
  const names=(str,w)=>w&&(' '+str.toLowerCase().replace(/[^\p{L}\p{N}_-]+/gu,' ')+' ').includes(' '+w+' ');
  if(xName&&xName!==yName&&names(t,xName)){
    const left=t.slice(0,hit.index).split(/[,;]|\b(?:of|for|in|at)\b/i).at(-1);
    const right=t.slice(hit.index+hit[0].length).split(/[,;]|\b(?:of|for|in|at|is|occurs?|was)\b/i)[0];
    if(names(right,xName)||names(left,xName)&&!names(left,yName))
      return partial('The extreme may refer to the x axis. Name the measured y quantity.');
  }
  const before=q=>t.slice(0,q.start-s.start);
  let a=0,b=xs.length-1;
  const intervals=groups.filter(g=>g.length===2&&/\b(?:from|between)\s*[$~]*$/i.test(before(g[0])));
  const restrictions=t.match(/\b(?:from|between)\b/gi)||[];
  if(intervals.length>1||restrictions.length!==intervals.length)
    return partial('Give both endpoints of one sampled x interval.');
  if(intervals.length){
    const [lo,hi]=intervals[0];
    if(lo.error||hi.error)return partial('Check the uncertainty on the x interval.',lo);
    a=xs.findIndex(x=>compare(x,lo)===0);
    b=xs.findIndex(x=>compare(x,hi)===0);
    if(a<0||b<0)return partial('At least one endpoint of the x interval is missing. No interpolation was used.',a<0?lo:hi);
    if(a>b)[a,b]=[b,a];
  }
  if(b-a<2)return partial('Provide at least three measured points in the stated interval.');
  let x,y;
  for(const q of groups.filter(g=>g!==intervals[0]).flat()){
    const lead=before(q);
    const prep=xPrep.exec(lead);
    if(prep?.[1]&&xName&&!names(xName,prep[1])&&prep[1].toLowerCase()!=='x')
      return partial('The named coordinate could refer to another quantity.',q);
    if(prep&&!prep[1]&&compatible(q,ys[0])&&compatible(q,xs[0]))
      return partial('The axes have the same dimension. Identify the coordinate by name.',q);
    if(prep&&(prep[1]||compatible(q,xs[0])||!compatible(q,ys[0]))){
      if(x)return partial('Several positions are mentioned. State one sampled extreme per comparison.',q);
      x=q;
    }else{
      const qualifier=/([\p{L}_-]+)\s+of\s*[$~]*$/iu.exec(lead)?.[1];
      if(qualifier&&!/^(?:maxim\w*|minim\w*|peak|trough|value|signal|height|amplitude)$/i.test(qualifier)&&!names(yName,qualifier))
        return partial('The reported value may describe another quantity.',q);
      if(!prep&&!/(?:\b(?:of|is|was|at|equals?|reach(?:es|ed)?|measures?|measured|to)|[=(])\s*[$~]*$/i.test(lead))
        return partial('Identify the measured extreme and the position separately.',q);
      if(y)return partial('Several candidate extreme values are present.',q);
      y=q;
    }
  }
  if(!x&&!y)return partial('State the value or position of the sampled '+name+'.');
  let observed;
  if(x){
    if(x.error||!compatible(x,xs[0]))return partial('Check the x unit and give a single observed coordinate.',x);
    observed=xs.findIndex(q=>compare(q,x)===0);
    if(observed<a||observed>b)return partial('There is no measurement at '+display(x)+' in this interval. No interpolation was used.',x);
  }
  let best=a;
  for(let i=a+1;i<=b;i++)if(sign*(ys[i].value*ys[i].factor-ys[best].value*ys[best].factor)>0)best=i;
  for(let i=a;i<=b;i++)if(best!==i&&compare(ys[best],ys[i])!==sign)
    return partial('The leading samples at '+display(xs[best])+' and '+display(xs[i])+' are tied or have overlapping error intervals. A unique '+name+' is unresolved.',x||y,[best,i]);
  const detail='Among '+(b-a+1)+' points from '+display(xs[a])+' to '+display(xs[b])+', the sampled '+name+' is '+display(ys[best])+' at '+display(xs[best])+'.';
  if(x&&observed!==best)
    return conflict('At '+display(x)+' the value is '+display(ys[observed])+'. '+detail,x,[observed,best]);
  if(y){
    if(!compatible(y,ys[best])){
      if(!y.unit||!ys[best].unit||y.dim.startsWith('unknown')||ys[best].dim.startsWith('unknown'))
        return partial('Check the missing or unrecognized y unit. '+detail,y,[best]);
      return conflict('The reported value '+display(y)+' and the selected y axis have different dimensions. '+detail,y,[best]);
    }
    const delta=compare(y,ys[best]);
    if(delta===null)return partial('The reported and sampled values differ within the given intervals. '+detail,y,[best]);
    if(delta!==0)return conflict('The sentence gives '+display(y)+'. '+detail,y,[best]);
  }
  return {status:'supported',title:'Sampled '+name+' agrees',why:detail+' Only the sampled points were checked.',anchor:y||x,points:[best]};
}
module.exports={sampled};
