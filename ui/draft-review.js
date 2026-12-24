'use strict';
// Project the present draft's regular windows onto word matches. The two
// reference drafts in three-way review never enter the current scoring request.
const {join,readText,findPhrase,interval}=require('./overlap-core');
const {read,matchSource,InputError}=require('./pair-core');
const {analyze}=require('../lib/manuscript');
const {summarize,selected}=require('../lib/signals');
const {adapters}=require('../lib/adapters');
const valid=(condition,text)=>{if(!condition)throw new InputError(text);};
const clean=s=>s.replace(/^\ufeff/,'').replace(/\r\n?/g,'\n');
const stateOf=b=>!b.eligible?'unsupported-language':b.clipped?'clipped':!b.check?'no-reference':b.check.above?'above':'at-or-below';
function matching(report,doc,blocks){
  const error='报告中的分析位置或读数无法在当前稿复现，请重新导出。';
  valid(report.total===doc.tokens.length&&report.settings.tex===doc.tex&&report.rows.length===blocks.length,error);
  report.rows.forEach((r,i)=>{
    const b=blocks[i];
    valid(r.words===b.n&&r.firstSentence===b.from&&r.lastSentence===b.to&&
      r.firstParagraph===b.paragraph&&r.lastParagraph===doc.sentences[b.to].paragraph&&
      r.state===stateOf(b)&&['start','end','kind','section','role','id'].every(k=>r[k]===b[k]),error);
    if(b.eligible)valid(r.engine===b.engine&&r.raw===b.raw&&
      (r.ref?.above??null)===(b.check?.above??null)&&(r.ref?.threshold??null)===(b.check?.threshold??null),error);
  });
}
// Source and settings are checked for one version at a time. The three-draft
// display still reads only C. Two-version comparison calls this separately for A and C.
function evaluate(source,words,format,settings,report){
  const {profile,rawOnly,budget,domain,engine}=settings;
  const {doc,blocks}=analyze(source,format,{profile,rawOnly,budget,domain});
  valid(doc.tokens.length===words.tokens.length&&doc.tokens.every((t,i)=>
    t.start===words.tokens[i].start&&t.end===words.tokens[i].end),'评分与匹配使用的正文边界不同，无法叠加结果。');
  const extra=engine==='quick'?null:{schema:'paper-lens-scores/2',engine,revision:adapters[engine].revision,
    precision:settings.precision,device:settings.device,
    rows:report.rows.filter(v=>v.state!=='unsupported-language').map(w=>({raw:w.channels,margin:w.raw,clipped:w.state==='clipped'}))};
  const measured=selected(blocks,extra,budget,domain,settings.abstractMetric||'rank',settings.bodyMetric||'contrast');
  if(report)matching(report,doc,measured);
  return {doc,measured};
}
async function scan(input){
  valid(Array.isArray(input.texts)&&input.texts.length===3&&input.texts.every(v=>typeof v==='string'
    &&v.trim()&&!v.includes('\0')&&v.isWellFormed()),'请提供三份有效的 UTF-8 文本。');
  const texts=input.texts.map(clean),source=texts[2];
  const report=input.report!=null?read(input.report):null;
  if(report)await matchSource(report,source);
  const defaults={engine:'quick',profile:input.profile||'auto',budget:input.budget||'p05',domain:input.domain||'physics',
    bodyMetric:'contrast',abstractMetric:'rank',rawOnly:false};
  const settings=report?.settings||defaults;
  const {profile,budget,domain}=settings;
  valid(['general','physics'].includes(domain)&&['p01','p05'].includes(budget),'请检查参考组和误报预算。');
  const format=report?(settings.tex?'latex':'plain'):(input.format||'auto');
  const role=['auto','abstract','introduction','results'].includes(profile)?profile:'auto';
  valid(report||role===profile,'请选择可用的正文入口。');
  const docs=texts.map((t,i)=>readText(t,i===2?format:(input.format||'auto'),role));
  const matches=join(...docs,input.length??10);
  valid(matches.valid.every(Boolean),'至少一份稿件没有足够长的段落。请选择较短的连续词数，或补充完整段落。');
  const {doc,measured}=evaluate(source,docs[2],format,settings,report);
  const summary=summarize(measured,doc.tokens.length);
  const windows=new Int32Array(doc.tokens.length).fill(-1);
  const marked=[0,0,0,0],comparable=[0,0,0,0];
  const readings=measured.map(b=>{
    const counts=[0,0,0,0];
    for(let j=b.first;j<b.first+b.n;j++){
      valid(windows[j]===-1,'检测窗口重叠，无法计数。');
      windows[j]=b.id;
      const type=matches.labels[j];
      counts[type]++;
      if(b.check)comparable[type]++;
      if(b.check?.above)marked[type]++;
    }
    return {id:b.id,first:b.first,after:b.first+b.n,kind:b.kind,start:b.start,end:b.end,
      engine:b.engine??null,state:stateOf(b),raw:b.raw??null,threshold:b.check?.threshold??null,
      centile:b.check?.centile??null,transferred:!!b.transferred,counts};
  });
  valid(comparable.reduce((a,b)=>a+b)===summary.checked&&marked.reduce((a,b)=>a+b)===summary.alertWords,
    '高亮统计不一致。');
  return {matches,view:{k:matches.k,labels:matches.labels,counts:matches.counts,isolated:matches.isolated,
    ranges:matches.ranges,words:docs[2].tokens.map(({start,end,p})=>[start,end,p]),sizes:docs.map(d=>d.tokens.length),
    formats:docs.map(d=>d.tex),windows,readings,marked,comparable,summary,
    settings:{...settings,tex:doc.tex},report:!!report}};
}
function locate(result,word,choices=[0,0]){
  const m=result.matches;
  const sides=choices.map((pick,i)=>{
    const w=findPhrase(m,word,i,pick);
    if(!w)return null;
    return {...w,focus:interval(m.docs[i],w.sourceWord,w.sourceWord+1)};
  });
  return {word,sides,current:interval(m.docs[2],word,word+1)};
}
function csv(v){
  // All fields are from enums and numeric indexes. No draft text or filenames.
  const name=['neither','A_only','B_only','both'];
  const lines=['start_utf16,end_utf16,first_word,after_word,paragraph,match_length,word_match,window_id,engine,status,raw,cutoff,reference,budget'];
  for(let i=0;i<v.words.length;){
    const w=v.windows[i],r=v.readings[w],key=v.labels[i],p=v.words[i][2];
    let j=i+1;
    while(j<v.words.length&&v.windows[j]===w&&v.labels[j]===key&&v.words[j][2]===p)j++;
    lines.push([v.words[i][0],v.words[j-1][1],i,j,p,v.k,name[key],w<0?'':w,r?.engine,
      r?.state||'no-window',r?.raw,r?.threshold,v.settings.domain,v.settings.budget].join(','));
    i=j;
  }
  return lines.join('\r\n')+'\r\n';
}
module.exports={clean,scan,locate,csv,evaluate,stateOf};
