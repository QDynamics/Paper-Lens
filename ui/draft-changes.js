'use strict';
// A and C are scored in separate calls. No numeric result participates in
// matching. The alignment is deliberately incomplete when either side repeats.
const {clean,evaluate,stateOf}=require('./draft-review');
const {readText,join,interval}=require('./overlap-core');
const {read,matchSource,InputError}=require('./pair-core');
const {reasons,csv}=require('../scripts/change-csv.cjs');
const {reference,summarize}=require('../lib/signals');
const {contrast}=require('../lib/contrast');
const profiles=require('../lib/body-statistics.json');
function requireInput(ok,message){if(!ok)throw new InputError(message);}
function bind(array,x,y){
  if(array[x]===-1)array[x]=y;
  else if(array[x]!==y)array[x]=-2;
}
function align(a,c,k){
  const {lookup,valid}=join(a,{tokens:[]},c,k);
  requireInput(valid[0]&&valid[2],'两版各需有一段达到选定词数。请选择较短的连续词数，或补充完整段落。');
  const seen=new Map();
  for(const list of lookup[0].values())if(list.length===1)seen.set(list[0],1+(seen.get(list[0])||0));
  const old=new Int32Array(c.tokens.length).fill(-1);
  const now=new Int32Array(a.tokens.length).fill(-1);
  const why=new Uint8Array(c.tokens.length);
  // A word is aligned when all unambiguous unchanged sequences that include
  // it agree on its partner and the reverse map points back to the same word.
  for(const [j,list] of lookup[0]){
    const i=list[0];
    if(list.length!==1||seen.get(i)!==1){
      for(let t=0;t<k;t++)if(!why[j+t])why[j+t]=1;
      continue;
    }
    const literal=(d,n)=>d.source.slice(d.tokens[n].start,d.tokens[n+k-1].end);
    if(literal(a,i)!==literal(c,j)){
      why.fill(2,j,j+k);
      continue;
    }
    for(let t=0;t<k;t++){
      bind(old,j+t,i+t);
      bind(now,i+t,j+t);
    }
  }
  let matched=0;
  for(let j=0;j<old.length;j++){
    const i=old[j];
    if(i===-1)continue;
    if(i<0||now[i]!==j){old[j]=-1;why[j]=3;continue;}
    matched++;
  }
  // Two long exact runs can touch across a changed sign. Keep both words
  // next to that gap out of the "unchanged" count. Mark before modifying the
  // map so that two neighboring differences cannot mask one another.
  const gap=(d,i)=>d.source.slice(d.tokens[i-1].end,d.tokens[i].start);
  const changed=new Set();
  for(let j=1;j<old.length;j++){
    const i=old[j];
    if(i<1||old[j-1]!==i-1||a.tokens[i].p!==a.tokens[i-1].p||c.tokens[j].p!==c.tokens[j-1].p)continue;
    if(gap(a,i)!==gap(c,j)){changed.add(j-1);changed.add(j);}
  }
  for(const j of changed){old[j]=-1;why[j]=2;matched--;}
  return {old,why,matched};
}
function parse(source,settings,report,format){
  const role=['auto','abstract','introduction','results'].includes(settings.profile)?settings.profile:'auto';
  const d=readText(source,format,role);
  const {doc,measured}=evaluate(source,d,format,settings,report);
  const windows=new Int32Array(d.tokens.length).fill(-1);
  const readings=measured.map(b=>{
    windows.fill(b.id,b.first,b.first+b.n);
    return {id:b.id,first:b.first,after:b.first+b.n,start:b.start,end:b.end,kind:b.kind,role:b.role,
      ref:b.ref,state:stateOf(b),engine:b.engine??null,raw:b.raw??null,threshold:b.check?.threshold??null,
      transferred:!!b.transferred};
  });
  return {d,windows,readings,measured,tex:doc.tex,summary:summarize(measured,d.tokens.length)};
}
const roleOf=r=>(r.role||'').replace(/[0-9]+$/,'');
const rated=r=>r?.state==='above'||r?.state==='at-or-below';
function compare(x,y,a,c){
  if(!rated(x)||!rated(y))return [5,4];
  if(x.kind!==y.kind||roleOf(x)!==roleOf(y))return [5,5];
  if(x.engine!==y.engine)return [5,6];
  const status=y.state==='above'?(x.state==='above'?3:1):(x.state==='above'?2:4);
  if(x.ref!==y.ref||x.threshold!==y.threshold)return [status,7];
  if(x.after-x.first!==y.after-y.first)return [status,8];
  if(a.measured[x.id].text!==c.measured[y.id].text)return [status,9];
  return [status,x.raw!==y.raw?10:11];
}
function crossed(a,c,settings){
  if(a.readings.length!==1||c.readings.length!==1)return null;
  const x=a.readings[0],y=c.readings[0];
  if(compare(x,y,a,c)[1]!==7||![89,90].includes(a.d.tokens.length)||a.d.tokens.length+c.d.tokens.length!==179||
     !['contrast','desklib','luca'].includes(x.engine))return null;
  // Display both rules on both *actual* input windows. Only the diagonal
  // decides whether a word enters either highlighter.
  const rows=[a,c].map(sample=>[x,y].map(rule=>{
    const b=sample.measured[0];
    const raw=b.engine==='contrast'?contrast(b.text,profiles[rule.ref==='short'?'60':'120']):b.raw;
    const ref=reference(raw,rule.ref,b.engine,settings.budget,settings.domain==='physics'?rule.role:null);
    return ref?{raw,cutoff:ref.threshold,above:ref.above}:null;
  }));
  if(!rows.flat().every(Boolean)||![x,y].every((r,i)=>r.raw===rows[i][i].raw&&
      r.threshold===rows[i][i].cutoff&&(r.state==='above')===rows[i][i].above))return null;
  return rows;
}
const two=v=>[v[0],v[2]];
async function scan(input){
  requireInput(Array.isArray(input.texts)&&input.texts.length===3&&two(input.texts).every(t=>typeof t==='string'&&
    t.isWellFormed()&&!t.includes('\0')&&t.trim()),'请提供有效的旧稿 A 和当前稿 C。');
  const sources=two(input.texts).map(clean);
  const reports=[input.priorReport,input.report].map(r=>r==null?null:read(r));
  requireInput(!!reports[0]===!!reports[1],'请同时提供 A 和 C 对应的报告，或移除两份报告，独立进行两次快速检查。');
  for(let i=0;i<2;i++)if(reports[i]){
    try{await matchSource(reports[i],sources[i]);}
    catch{throw new InputError((i?'当前稿 C':'旧稿 A')+' 与对应报告的正文指纹不一致。请检查原文、换行和选区。');}
  }
  const settings=reports[1]?.settings||{profile:input.profile||'auto',domain:input.domain||'physics',
    budget:input.budget||'p05',engine:'quick',abstractMetric:'rank',bodyMetric:'contrast',rawOnly:false};
  const k=input.length??10;
  requireInput([6,10,18].includes(k)&&['physics','general'].includes(settings.domain)&&['p05','p01'].includes(settings.budget)&&
    (reports[1]||['auto','introduction','abstract','results','figure','discussion'].includes(settings.profile)),
    '请检查正文入口、参考组、长度和误报预算。');
  if(reports[0]){
    const same=['domain','budget','engine','precision','device','profile','abstractMetric','bodyMetric','rawOnly','tex'];
    requireInput(same.every(f=>reports[0].settings[f]===settings[f]),
      '两份报告需要使用相同的检测器、正文入口、格式、参考组、预算、读数类型和计算精度。请在主应用用同样的设置重新检查。');
  }
  const [a,c]=sources.map((v,i)=>parse(v,settings,reports[i],reports[i]?(settings.tex?'latex':'plain'):(input.format||'auto')));
  requireInput(a.tex===c.tex,'两版的自动格式识别不同。请统一指定纯文本或 LaTeX 格式。');
  const {old,why,matched}=align(a.d,c.d,k);
  const counts=[0,0,0,0,0,0],labels=new Uint8Array(old.length),ranges=[];
  const totals=reasons.map(()=>0);
  let last;
  for(let j=0;j<old.length;j++){
    const i=old[j],p=c.d.tokens[j].p;
    const x=a.windows[i],y=c.windows[j];
    let state=0,reason=why[j];
    if(i>=0){
      [state,reason]=compare(a.readings[x],c.readings[y],a,c);
      why[j]=reason;
    }
    labels[j]=state;
    counts[state]++;totals[reason]++;
    if(!last||last.state!==state||last.reason!==reason||last.paragraph!==p||
       (i>=0&&(old[j-1]!==i-1||a.d.tokens[i].p!==a.d.tokens[i-1]?.p||x!==a.windows[i-1]))||y!==c.windows[j-1]){
      last={first:j,after:j,prior:i,state,reason,paragraph:p};
      ranges.push(last);
    }
    last.after++;
  }
  const words=d=>d.tokens.map(t=>[t.start,t.end,t.p]);
  const view={pair:true,k,words:words(c.d),oldWords:words(a.d),formats:[a.tex,null,c.tex],
    labels,counts,matched,paired:matched-counts[5],ranges,totals,why,old,
    sizes:[a.d.tokens.length,0,c.d.tokens.length],summary:c.summary,oldSummary:a.summary,
    readings:c.readings,windows:c.windows,oldReadings:a.readings,oldWindows:a.windows,
    settings:{...settings,tex:c.tex,imported:reports.some(r=>r?.settings.imported)},report:!!reports[1],
    grid:crossed(a,c,settings)};
  return {a:a.d,c:c.d,view};
}
function locate({view:v,a,c},word){
  const current=interval(c,word,word+1);
  const i=v.old[word];
  return {word,current,old:i>=0?interval(a,i,i+1):null,sides:[],reason:reasons[v.why[word]]};
}
module.exports={align,scan,csv,locate,compare,crossed};
