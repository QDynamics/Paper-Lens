const el=id=>document.getElementById(id);
const host=typeof acquireVsCodeApi==='function'?acquireVsCodeApi():null;
const text=(tag,value,cls='')=>{
  const n=document.createElement(tag);
  if(cls)n.className=cls;
  if(value!=null)n.textContent=value;
  return n;
};
const number=v=>v.toLocaleString('zh-CN');
const types=['无长串','仅 A','仅 B','两稿共有','AI 提示窗'];
const names={quick:'快速检查',desklib:'Desklib',luca:'Lukkinen'};
const references={general:'通用',physics:'物理'};
const entries={auto:'自动',abstract:'摘要',introduction:'引言',results:'结果',discussion:'讨论',figure:'图段',
  'figure-summary':'独立图解读',body:'正文',methods:'方法',caption:'图注'};
const status=(msg,failed=false)=>{el('notice').textContent=msg;el('notice').className=failed?'error':'';};
const clean=s=>s.replace(/^\ufeff/,'').replace(/\r\n?/g,'\n');
const fields=['a','b','c'];
let inPair=false,priorReport=null,pendingRead=0;
const tagOf=n=>(inPair?changes:types)[n];
let job,workerURL,lastRun=0,ticket=0,loadID=0,current=null,report=null,initial=null,expired=false,demo=false;
let view,highlights,word=0,first=0,section=2,positions=[],cursor=0,occ=[0,0],activeDetail;
const PAGE=155;
const values=()=>fields.map(id=>clean(el(id).value));
const release=()=>{
  if(job)job.terminate();
  if(workerURL)URL.revokeObjectURL(workerURL);
  workerURL=null;job=null;
};
function clearResult(){
  el('cautionTools').hidden=true;el('cautionTools').replaceChildren();
  release();lastRun++;ticket++;view=current=activeDetail=null;highlights=null;
  positions=[];cursor=first=word=0;occ=[0,0];
  el('download').disabled=true;el('result').hidden=true;el('blank').hidden=true;
  el('jump').hidden=true;
  for(const id of ['brief','text','info','tiles','setting','summary','coordinates','slice','size','index'])
    el(id).replaceChildren();
}
function updateReport(newData,oldData=priorReport){
  report=newData;priorReport=oldData;
  el('remove').hidden=!report;el('removePrior').hidden=!priorReport;
  const any=!!(report||priorReport);
  el('loaded').hidden=!any;
  el('loaded').textContent=!any?'':inPair?(report&&priorReport?'已选 A 和 C 的报告，核对时会分别检查。':
    '已选 '+(report?'C':'A')+' 的报告。还需载入 '+(report?'A':'C')+' 的报告，或移除现有报告。'):
    '使用 C 的报告设置。会核对正文、窗口和参考线。改变当前稿会卸下报告。';
  el('loadReport').textContent=report?'更换 C 的报告':'载入 C 的 JSON 报告';
  el('loadPrior').textContent=priorReport?'更换 A 的报告':'载入 A 的 JSON 报告';
  el('remove').textContent=inPair?'移除 C 报告':'移除报告';
  for(const key of ['ref','profile'])el(key).disabled=any;
  el('format').disabled=inPair&&any;
}
function mode(pair){
  if(pair===inPair)return;
  inPair=pair;loadID++;clearResult();
  document.body.classList.toggle('pair',pair);
  el('triple').setAttribute('aria-pressed',String(!pair));el('pair').setAttribute('aria-pressed',String(pair));
  el('heading').textContent=pair?'两稿的提示变化':'三稿对照';
  el('inputTitle').textContent=pair?'粘贴或打开前后两版':'粘贴或打开三份稿件';
  el('priorLabel').textContent=pair?'旧稿 A':'参考稿 A';
  el('submitTitle').textContent=pair?'核对两稿':'核对三稿';
  el('c').placeholder=pair?'修订后的稿件或选区':'准备核对的合稿或选区';
  if(!pair&&['figure','discussion'].includes(el('profile').value))el('profile').value='auto';
  for(const x of document.querySelectorAll('#profile .pairOnly'))x.disabled=!pair;
  updateReport(report,null);
  el('method').open=false;
  if(demo){showExample();return;}
  el('sources').open=true;
  el('blank').hidden=!!(el('a').value||el('c').value);
  status(pair?'仅核对旧稿 A 和当前稿 C。未清空参考稿 B。':'请提供两份参考稿和当前稿 C。旧稿报告已卸下。');
}
function reset(){
  loadID++;clearResult();updateReport(null,null);demo=false;initial=null;
  for(const k of fields)el(k).value='';
  el('file').value=el('reportFile').value='';
  el('sources').open=true;el('method').open=false;el('editorNote').hidden=true;
  el('length').value='10';el('format').value=el('profile').value='auto';el('ref').value='physics-p05';
  el('blank').hidden=false;
  if(host)host.postMessage({action:'forget'});
  status('已清空页面中的稿件、记录和结果。');
}
function changed(k){
  loadID++;clearResult();
  if(k==='c')updateReport(null);
  if(k==='a')updateReport(report,null);
  if(fields.includes(k))demo=false;
  el('sources').open=true;
  status('内容或设置有变化，请再次核对'+(inPair?'两':'三')+'稿。');
}
function begin(){
  if(pendingRead)return;
  loadID++;clearResult();
  current=values();
  if(inPair)current[1]='';
  if(inPair&&(!current[0].trim()||!current[2].trim())){
    el('sources').open=true;status('请填写旧稿 A 和当前稿 C。',true);return;
  }
  if(!inPair&&current.some(t=>!t.trim())){
    el('sources').open=true;status('请分别填写 A、B 和当前稿 C。',true);return;
  }
  const gen=lastRun;
  const [domain,budget]=el('ref').value.split('-');
  const fail=msg=>{
    if(gen!==lastRun)return;
    clearResult();el('sources').open=true;status(msg,true);
  };
  try{
    workerURL=URL.createObjectURL(new Blob(['('+work.toString()+')();'],{type:'text/javascript'}));
    job=new Worker(workerURL);
    job.onerror=()=>fail('本地后台检查无法完成。请在支持 Web Worker 的浏览器中重试，长稿可先选取同一节。');
    job.onmessage=({data})=>{
      if(gen!==lastRun)return;
      if(data.kind==='error')return fail(data.message);
      if(data.kind==='ready')return present(data.view);
      if(data.kind==='word'&&data.ticket===ticket)return details(data.value);
      if(data.kind==='csv')return download(data.content);
    };
    status(inPair?'正在本机核对两版原话和检测窗口…':'正在本机解析三稿、核对位置…');
    job.postMessage({action:'scan',input:{texts:current,length:Number(el('length').value),format:el('format').value,
      profile:el('profile').value,report,domain,budget,mode:inPair?'changes':'three',priorReport}});
  }catch{fail('无法创建离线检查进程。请在现代桌面浏览器中打开。');}
}
function showExample(){
  if(!demo&&fields.some(k=>el(k).value.trim())&&!host&&
      !window.confirm('载入示例会清空本页的全部文字。继续吗？'))return;
  if(host&&!demo&&fields.some(k=>el(k).value.trim())){
    if(!el('confirmDemo')){
      const button=text('button','确认换成示例');
      button.id='confirmDemo';
      button.onclick=()=>{button.remove();demo=true;showExample();};
      el('notice').replaceChildren('示例会替换页面中的全部稿件。',button);
    }
    return;
  }
  reset();demo=true;
  fields.forEach((k,i)=>el(k).value=(inPair?changeSample:sample)[i]);
  begin();
}
function resultStatus(){
  if(expired&&initial!==null)return status('编辑器原稿已变化，已停用回到编辑器。此页仍显示打开时的版本。',true);
  if(inPair)return status((demo?'虚构示例。旧稿的 noise 改成了 background noise。':'两版已分别核对。')+
    ' 每个词只计一次，窗口状态不能证明某个词的来源。');
  const caption=demo?'虚构示例。先核对 C 的 > 0.50 和 B 的 < 0.50。':
    '已按当前稿正文逐词核对。'+(report?' 已核对报告位置与阈值。报告没有签名。':'');
  status(caption+' 匹配只描述用词，无法确定作者。');
}
function present(data){
  view=data;const v=view,s=v.settings,t=v.summary;
  highlights=v.readings.filter(r=>r.state==='above');
  el('sources').open=false;el('result').hidden=false;el('download').disabled=false;
  el('brief').textContent=['A','B','C'].map((n,i)=>inPair&&i===1?'':n+' '+number(v.sizes[i])+' 词').filter(Boolean).join('　');
  el('setting').textContent=[v.report?'已载入报告':'本机计算',names[s.engine],entries[s.profile],references[s.domain],
    (s.budget==='p05'?'5%':'1%')+' 档',...(s.rawOnly?['仅原始分']:[])].join(' · ');
  const tiles=el('tiles');
  tiles.replaceChildren();
  if(inPair){
    showChangeTiles(v,tiles);
    cautionTools(v);
    el('size').textContent=number(t.total)+' 词';
    resultStatus();
    choose([1,2,3,4,5,0].find(i=>v.counts[i]>0));
    if(host)host.postMessage({action:'shown',pair:true,words:t.total,flags:t.alertWords,counts:v.counts});
    return;
  }
  for(const n of [1,2,3,0,4]){
    const amount=n===4?t.alertWords:v.counts[n];
    const button=text('button',null,'tile m'+n);button.dataset.n=n;
    const hint=n===4?(t.checked?number(t.above)+' / '+number(t.compared)+' 窗越线':'没有可比窗口'):
      (v.comparable[n]?'提示窗内 '+number(v.marked[n])+' / '+number(v.comparable[n])+' 词':'未评估');
    button.append(text('span',types[n]),text('strong',n===4?(t.checked?t.coverage.toFixed(1)+'%':'—'):number(amount)),text('small',hint));
    button.disabled=!amount;
    button.setAttribute('aria-pressed','false');button.onclick=()=>choose(n);
    tiles.append(button);
  }
  el('size').textContent=number(t.total)+' 词';
  el('summary').textContent='当前稿 '+number(t.total)+' 词，'+number(t.checked)+' 词有参考线，'+number(t.alertWords)+' 词在提示窗。'+
    (v.isolated?number(v.isolated)+' 个词位于不足 '+v.k+' 词的段落，计入无长串。':'')+
    (s.imported?' 外接分数由报告导入，来源未经验证。':'')+
    (s.engine!=='quick'?' 使用报告内的外接读数，没有重新运行分类器。':'')+
    ' 词的匹配位置与整窗的检测信号分开计算。';
  resultStatus();
  choose(v.counts[2]?2:v.counts[1]?1:v.counts[3]?3:0);
  if(host)host.postMessage({action:'shown',words:t.total,flags:t.alertWords,counts:v.counts});
}
function choose(state){
  if(!view)return;
  section=state;positions=!inPair&&state===4?highlights:view.ranges.filter(r=>r.state===state);
  for(const b of el('tiles').children)b.setAttribute('aria-pressed',String(Number(b.dataset.n)===state));
  go(0);
}
function go(j){
  if(!positions.length)return;
  cursor=(j+positions.length)%positions.length;
  selectWord(positions[cursor].first);
}
function selectWord(idx){
  if(!view||idx<0||idx>=view.words.length)return;
  const state=view.labels[idx];
  if(section!==state&&!(!inPair&&section===4&&view.readings[view.windows[idx]]?.state==='above')){
    section=state;positions=view.ranges.filter(r=>r.state===state);
  }
  cursor=positions.findIndex(r=>r.first<=idx&&r.after>idx);
  if(cursor<0)return;
  for(const b of el('tiles').children)b.setAttribute('aria-pressed',String(Number(b.dataset.n)===section));
  el('index').textContent=(cursor+1)+' / '+positions.length;
  el('before').disabled=el('after').disabled=positions.length<2;
  word=idx;first=Math.floor(word/PAGE)*PAGE;occ=[0,0];activeDetail=null;
  el('info').replaceChildren();el('coordinates').textContent='';
  el('jump').hidden=true;
  showText();askWord();
}
function askWord(){
  if(job&&view)job.postMessage({action:'word',ticket:++ticket,word,choices:occ});
}
function showText(){
  const n=view.words.length,end=Math.min(n,first+PAGE),source=current[2];
  const reader=el('text'),prev=reader.scrollTop;
  const doc=document.createDocumentFragment();
  let pos=first?view.words[first][0]:0;
  const changes=new Set();
  for(const side of activeDetail?.sides||[])for(const gap of side?.gaps||[])if(!gap.whitespace)changes.add(gap.target[0]);
  const snippet=gap=>gap.length>2200?gap.slice(0,850)+'\n[…显示时省略部分原文…]\n'+gap.slice(-850):gap;
  for(let i=first;i<end;i++){
    const [start,after]=view.words[i],r=view.readings[view.windows[i]];
    if(pos<start||changes.has(pos)){
      const s=snippet(source.slice(pos,start));
      const gap=text('span',s,changes.has(pos)?'changed':'');
      doc.append(gap);
    }
    const node=text('span',snippet(source.slice(start,after)),'m'+view.labels[i]);
    node.dataset.i=i;
    if(r?.state==='above')node.classList.add('flag');
    if(i===word)node.classList.add('selected');
    if(i!==word&&activeDetail?.sides.some(t=>t&&t.target.first<=i&&i<t.target.after))node.classList.add('chosen');
    node.title=tagOf(view.labels[i])+' · '+(r?.state==='above'?'提示窗':r?.state==='at-or-below'?'未越线':'未评估');
    if(inPair&&view.cautions[i]){
      node.classList.add('ambiguous');
      if(view.cautions[i]&1)node.title+=' · 完整写法不同';
      if(view.cautions[i]&2)node.title+=' · 六词片段另有位置';
    }
    doc.append(node);
    pos=after;
  }
  const last=end<n?view.words[end][0]:source.length;
  doc.append(document.createTextNode(snippet(source.slice(pos,last))));
  reader.replaceChildren(doc);
  reader.scrollTop=prev;
  const focus=reader.querySelector('.selected');
  if(focus){
    const box=focus.getBoundingClientRect(),parent=reader.getBoundingClientRect();
    if(box.top<parent.top+8||box.bottom>parent.bottom-8)
      reader.scrollTop+=box.top-parent.top-parent.height/3;
  }
  el('back').disabled=!first;
  el('more').disabled=end>=n;
  el('slice').textContent='正文词 '+number(first+1)+'–'+number(end)+' / '+number(n);
}
function quote(src,bounds,items,cls){
  const q=text('blockquote',null,cls);
  q.lang='en';let i=bounds.start;
  for(const [lo,hi] of items){
    q.append(document.createTextNode(src.slice(i,lo)));
    q.append(text('mark',src.slice(lo,hi)||'∅'));
    i=hi;
  }
  q.append(document.createTextNode(src.slice(i,bounds.end)));
  return q;
}
function details(d){
  if(!view||d.word!==word)return;
  activeDetail=d;showText();
  const info=el('info'),focus=text('div',null,'focus'),{current:point}=d;
  const kind=view.labels[word];
  el('coordinates').textContent='第 '+point.line+' 行 · 第 '+point.column+' 列';
  el('jump').hidden=!host||expired||!initial||initial!==current[2];
  focus.append(text('span',tagOf(kind),'badge m'+kind),text('strong',current[2].slice(point.start,point.end)));
  info.replaceChildren(focus);
  if(inPair)return changeDetails(d,info);
  let hits=0;
  d.sides.forEach((entry,i)=>{
    if(!entry)return;
    hits++;
    const section=text('div',null,'source');
    const title=text('div',null,'sourcehead');
    title.append(text('b','参考稿 '+(i?'B':'A')),text('span','第 '+entry.original.line+' 行 · 第 '+entry.original.column+' 列'));
    if(entry.count>1){
      const next=text('button',(entry.occurrence+1)+'/'+entry.count+' · 下一处');
      next.onclick=()=>{occ[i]=(entry.occurrence+1)%entry.count;askWord();};
      title.append(next);
    }
    const raw=entry.gaps.filter(g=>!g.whitespace);
    section.append(title,quote(current[i],entry.original,raw.map(g=>g.original),'m'+(i+1)));
    if(raw.length){
      section.append(text('p','当前稿 C 的词间字符有差异，下方标出对应位置。','warn'),
        quote(current[2],entry.target,raw.map(g=>g.target),''));
    }else{
      section.append(text('p',entry.gaps.length?'连续 '+view.k+' 词相同，词间空白不同。':'选中的连续 '+view.k+' 词包含相同的词间字符。'));
    }
    if(entry.count>1)section.append(text('p','这一词串在该稿出现 '+entry.count+' 次，不能确定是哪一处。'));
    info.append(section);
  });
  if(!hits)info.append(text('p','两份参考稿都没有包含这个词的连续 '+view.k+' 词匹配。可能是新写、短段或局部编辑。','source'));
  const r=view.readings[view.windows[word]];
  const stats=text('div',null,'stats');
  stats.append(text('h3','当前稿的 AI 检查'));
  if(!r)stats.append(text('p','此词没有进入主窗口，未评估。'));
  else{
    const assessment=r.state==='above'?'超过参考线':r.state==='at-or-below'?'未超过参考线':r.state==='clipped'?'输入被截断，未评估':
      r.state==='unsupported-language'?'语言不受支持，未评估':'无适用参考线，未评估';
    const tag=text('strong',assessment,r.state==='above'?'hot':'');
    stats.append(tag,text('p','窗口 '+(r.id+1)+' · '+(r.after-r.first)+' 词'+(r.engine?' · '+r.engine:'')));
    const a=r.raw,b=r.threshold;
    if(a!=null){
      const near=b!=null&&a!==b&&a.toFixed(4)===b.toFixed(4);
      const fmt=v=>near?String(v):v.toFixed(4);
      stats.append(text('p','原分 '+fmt(a)+(b!=null?' · 参考线 '+fmt(b):'')+(r.transferred?' · 借用邻近长度参考':'')));
    }
    stats.append(text('p','窗内仅 A '+r.counts[1]+' 词， 仅 B '+r.counts[2]+' 词，共有 '+r.counts[3]+' 词，无长串 '+r.counts[0]+' 词。'));
  }
  info.append(stats);
}
function download(content){
  if(host){
    host.postMessage({action:'copy',content});return;
  }
  const url=URL.createObjectURL(new Blob([content],{type:'text/csv;charset=utf-8'}));
  const link=text('a',null);link.download=inPair?'paper-lens-alert-changes.csv':'paper-lens-positions.csv';link.href=url;
  document.body.append(link);link.click();link.remove();setTimeout(()=>URL.revokeObjectURL(url),30000);
  status('已请求导出位置和检测读数，CSV 不含原文。');
}
function receive(key,value){
  if(typeof value!=='string'||value.includes('\0')||!value.trim())throw Error('Invalid file');
  if(key==='report'||key==='priorReport'&&inPair){
    const x=JSON.parse(value);
    if(x?.schema!=='paper-lens-review/2')throw Error('Invalid report');
    if(key==='report')updateReport(x);else updateReport(report,x);
    changed('report');
    status('已选择报告。核对时会检查是否对应'+(key==='report'?'当前稿 C。':'旧稿 A。'));
    return;
  }
  if(!fields.includes(key))throw Error('Invalid field');
  el(key).value=clean(value);
  changed(key);
}
function fileError(){
  clearResult();updateReport(null,null);el('sources').open=true;
  status('未载入文件。请检查 UTF-8 格式、大小和内容。稿件限 2 MB，报告限 32 MB。',true);
}
// Wait for the selected file before accepting a check or another file.
// Text edits and Clear still invalidate the outstanding read through loadID.
function reading(id){
  pendingRead=id;
  for(const node of document.querySelectorAll('#run,#demo,#loadReport,#loadPrior,#length,#pair,#triple,[data-pick]'))
    node.disabled=!!id;
  el('sources').setAttribute('aria-busy',String(!!id));
  if(id)status('正在等待读取文件…');
}
function pick(key){
  if(pendingRead)return;
  const id=++loadID;
  if(host){reading(id);host.postMessage({action:'pick',key,id});return;}
  const json=key==='report'||key==='priorReport';
  const node=el(json?'reportFile':'file');
  node.value='';
  node.onchange=async()=>{
    const file=node.files[0];
    if(!file||id!==loadID)return;
    reading(id);
    try{
      if(file.size>(json?32000000:2000000))throw Error('Too large');
      const value=new TextDecoder('utf-8',{fatal:true}).decode(await file.arrayBuffer());
      if(loadID===id)receive(key,value);
    }catch{if(loadID===id)fileError();}
    finally{node.value='';if(pendingRead===id)reading(0);}
  };
  node.click();
}
for(const name of fields)el(name).addEventListener('input',()=>changed(name));
for(const name of ['format','profile','ref'])el(name).onchange=()=>changed(name);
for(const b of document.querySelectorAll('[data-pick]'))b.onclick=()=>pick(b.dataset.pick);
el('pair').onclick=()=>mode(true);
el('triple').onclick=()=>mode(false);
el('loadPrior').onclick=()=>pick('priorReport');
el('removePrior').onclick=()=>{updateReport(report,null);changed('report');};
el('loadReport').onclick=()=>pick('report');
el('remove').onclick=()=>{updateReport(null);changed('report');};
el('length').onchange=()=>{if(view)begin();else changed('length');};
el('run').onclick=begin;
el('demo').onclick=showExample;
el('clear').onclick=reset;
el('before').onclick=()=>go(cursor-1);
el('after').onclick=()=>go(cursor+1);
el('back').onclick=()=>selectWord(Math.max(first-PAGE,0));
el('more').onclick=()=>selectWord(first+PAGE);
el('download').onclick=()=>{if(view&&job)job.postMessage({action:'csv'});};
el('text').onclick=e=>{
  const target=e.target.closest('span[data-i]');
  if(target)selectWord(Number(target.dataset.i));
};
el('text').onkeydown=e=>{
  if(view&&['ArrowRight','ArrowLeft'].includes(e.key)&&!(e.ctrlKey||e.altKey||e.metaKey||e.shiftKey)){
    e.preventDefault();selectWord(word+(e.key==='ArrowRight'?1:-1));
  }
};
if(host){
  el('download').textContent='复制位置 CSV';
  el('jump').onclick=()=>{
    if(!expired&&activeDetail&&initial&&initial===current[2]){
      const {start,end}=activeDetail.current;
      host.postMessage({action:'jump',start,end});
    }
  };
  window.addEventListener('message',({data})=>{
    if(!data)return;
    if(['file','cancel','dismiss'].includes(data.action)){
      if(!pendingRead||data.id!==pendingRead)return;
      reading(0);
      if(data.id!==loadID)return;
      if(data.action==='dismiss'){status('已取消选择，当前稿件和报告保持不变。');return;}
    }
    if(data.action==='init'&&typeof data.text==='string'){
      clearResult();initial=clean(data.text);el('c').value=initial;
      el('format').value=data.tex?'latex':'auto';
      el('editorNote').hidden=false;el('sources').open=true;
      status('已读取编辑器中的当前稿 C。请提供参考稿 A 和 B，或切换到“两稿变化”只加旧稿 A。');
      host.postMessage({action:'loaded',characters:initial.length});
    }else if(data.action==='file'&&data.id===loadID){
      try{receive(data.key,data.text);}catch{fileError();}
    }else if(data.action==='cancel'&&data.id===loadID)fileError();
    else if(data.action==='stale'){
      expired=true;el('jump').hidden=true;
      if(initial!==null)status('编辑器原文已改变。当前页保留之前的快照，已停用原文定位。',true);
    }else if(data.action==='copied')status('位置和检测读数已复制，表格不含原文。');
    else if(data.action==='copyError')status('未能复制表格。',true);
  });
  host.postMessage({action:'ready'});
}else showExample();
window.addEventListener('pagehide',()=>{release();loadID++;});
window.addEventListener('pageshow',e=>{if(e.persisted){reading(0);changed('page');}});
