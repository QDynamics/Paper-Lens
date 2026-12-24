// Two-version view for the shared draft workspace. All text is literal.
const changes=['未对齐','进入提示窗','移出提示窗','两版都提示','两版都未越线','读数不可比'];
const explanations={
  unmatched:'没有覆盖这个词的完整连续串。可能是新词，也可能只是靠近修改处，剩余的词串太短。',
  repeat:'这个词只落在重复出现的词串里。没有唯一对应的位置。',
  characters:'连续用词能找到，但串内字符有变化。核对标点、空格、不等号、公式和引文。三稿对照可查看词间字符差异。',
  conflict:'不同词串指向多个可能的对应位置。为避免重复计数，保留未对齐。',
  missing:'至少有一版没有可用参考，无法判断状态是否改变。原始分缺少比较线时不会计成未越线。',
  method:'该处两版实际采用的评分方法不同。回到主应用核对这一窗所支持的评分方法。',
  section:'这两处的章节或图文角色不同。建议按相同的正文入口分别检查。',
  reference:'这个词所在的窗口改用了另一组参照。先核对窗口和分界，再读原句。',
  length:'使用同一组参照，窗口长度变了。核对被加入或移出的上下文。',
  context:'窗口长度和参照相同，打分的上下文不同。展开两个窗口查看周围的变化。',
  repeat_score:'两版送入的窗口文字相同，原分不同。外接检测器的批次、精度或报告来源都值得核对。',
  same_input:'两版送入评分的窗口文字、原分和参照相同。仍需回看被遮蔽的公式、数据和条件。'
};
const titles=['含新词、歧义或字符差异','旧稿未越线，当前越线','旧稿越线，当前未越线','两边均在越线窗内','两边都可比且未提示','未评估或角色不同'];
function showChangeTiles(v,tiles){
  for(const i of [1,2,3,4,0,5]){
    const b=text('button',null,'tile m'+i);
    b.append(text('span',changes[i]),text('strong',number(v.counts[i])),text('small',titles[i]));
    b.dataset.n=i;b.disabled=!v.counts[i];b.setAttribute('aria-pressed','false');
    b.setAttribute('aria-label',changes[i]+' '+v.counts[i]+' 词。'+titles[i]);
    b.onclick=()=>choose(i);tiles.append(b);
  }
  const summary=(s)=>s.checked?number(s.alertWords)+' / '+number(s.checked)+' 词在提示窗':'缺少可比较的窗口';
  el('summary').textContent='当前 '+number(v.summary.total)+' 词，原字符对齐 '+number(v.matched)+' 词，其中 '+number(v.paired)+
    ' 词能对比窗口状态。旧稿 '+summary(v.oldSummary)+'，当前稿 '+summary(v.summary)+'。其中 '+number(v.totals[7])+
    ' 个对齐词换了参照。未对齐和未评估的词分别保留。'+(v.report?' 已核对两份报告，报告无签名。':'')+
    (v.settings.engine!=='quick'?' 外接读数未重跑。':'')+(v.settings.imported?' 外接分数由报告导入，来源未经验证。':'');
}
function changeReadout(container,id,source,point,r){
  const sec=text('div',null,'readout');
  const title=text('div',null,'sourcehead');
  title.append(text('b',id),text('span','第 '+number(point.line)+' 行 · 第 '+number(point.column)+' 列'));
  sec.append(title);
  if(!r){
    sec.append(text('p','此词没有进入评分窗口。'));container.append(sec);return;
  }
  const above=r.state==='above',covered=above||r.state==='at-or-below';
  const tag=above?'越线':covered?'未越线':r.state==='clipped'?'输入被截断':r.state==='unsupported-language'?'语言不支持':'无参考线';
  title.append(text('strong',tag,above?'hot':''));
  const rule=r.ref==='abstract'?'摘要':r.ref==='body'?'120 词':r.ref==='short'?'60 词':null;
  const count=r.after-r.first;
  const detail=text('details');
  detail.append(text('summary','窗口 '+(r.id+1)+' · '+count+' 词'+(rule?' · '+(r.transferred?'借用':'')+rule+'参照':'')));
  detail.append(text('p',(entries[r.kind]||'正文')+' · 正文第 '+number(r.first+1)+'–'+number(r.after)+' 词'+
    (r.engine?' · '+(names[r.engine]||r.engine):'')));
  const raw=source.slice(r.start,r.end);
  const b=text('blockquote');b.lang='en';
  const around=(s,front)=>s.length>2800?front?'…'+s.slice(-2700):s.slice(0,2700)+'…':s;
  if(r.start<=point.start&&point.end<=r.end)
    b.append(document.createTextNode(around(source.slice(r.start,point.start),true)),text('mark',source.slice(point.start,point.end)),
      document.createTextNode(around(source.slice(point.end,r.end),false)));
  else b.textContent=around(raw,false);
  detail.append(b);
  if(r.raw!=null){
    const near=covered&&r.raw!==r.threshold&&r.raw.toFixed(4)===r.threshold.toFixed(4);
    const fmt=s=>near?String(s):s.toFixed(4);
    sec.append(text('p','原分 '+fmt(r.raw)+(covered?'　参考线 '+fmt(r.threshold):''),'rawValues'));
  }
  sec.append(detail);container.append(sec);
}
function swapTable(v){
  const table=text('table'),head=text('thead'),line=text('tr');
  const css=text('div',null,'matrix');
  const native=[v.oldReadings[0],v.readings[0]];
  line.append(text('th','使用的文字'),...native.map(r=>text('th',r.ref==='short'?'60 词参照':'120 词参照')));
  head.append(line);table.append(head);
  const body=text('tbody');
  v.grid.forEach((row,i)=>{
    const tr=text('tr');
    const h=text('th',(i?'C · ':'A · ')+(native[i].after-native[i].first)+' 词');h.scope='row';tr.append(h);
    row.forEach((c,j)=>{
      const td=text('td',null,i===j?'actual':'');
      const b=text('span',c.above?'越线':'未越线',c.above?'hot':'');
      td.title='原分 '+String(c.raw)+'，参考线 '+String(c.cutoff);
      td.append(b,text('small',i===j?'实际':'试算'));tr.append(td);
    });
    body.append(tr);
  });
  table.append(body);
  const [[a,b],[c,d]]=v.grid.map(row=>row.map(x=>x.above));
  let label;
  if(a===d)label=(a===b&&c===d)?'两个窗口在两套规则下的提示状态相同。':'实际状态相同，交叉试算可见参照的影响。';
  else if(a===c&&b===d)label='固定任一套参照，两版提示状态都相同。固定任一版文字，换参照都会翻转。';
  else if(a===b&&c===d)label='使用任一套参照，两版之间都会翻转。只换参照不会改变提示。';
  else label=a===b?'只换参照或只换文字都不足以改变旧稿的提示。':'只换参照或只换文字都能改变旧稿的提示。';
  css.append(text('h3','如果只换参照'),table,text('p',label),
    text('p',v.settings.engine==='quick'?'快速检查随参照一起更换统计规则。试算不影响高亮。':'试算保留外接原分，只换参考线。试算不影响高亮。','muted'));
  return css;
}
function cautionTools(v){
  const strip=el('cautionTools');
  strip.hidden=!v.checks[2];strip.replaceChildren();
  if(strip.hidden)return;
  strip.append(text('b',number(v.checks[2])+' 个对齐词需核对'));
  for(const [bit,label] of [[1,'完整写法不同'],[2,'六词片段另有位置']]){
    const n=v.checks[bit-1];
    if(!n)continue;
    const stops=[];
    for(let i=0;i<v.words.length;i++)if(v.cautions[i]&bit){
      if(bit===1||!i||!(v.cautions[i-1]&bit)||v.old[i-1]+1!==v.old[i]||
         v.words[i-1][2]!==v.words[i][2]||v.oldWords[v.old[i-1]][2]!==v.oldWords[v.old[i]][2])stops.push(i);
    }
    const b=text('button',label+' · '+number(n)+' 词'+(stops.length===n?'':' / '+number(stops.length)+' 处')+' →');
    b.title='跳到下一处，最后一处之后会回到开头';
    b.onclick=()=>{
      selectWord(stops.find(i=>i>word)??stops[0]);
    };
    strip.append(b);
  }
  strip.append(text('small','点线标出需核对的词。两类可能重叠，点击按钮逐处查看。'));
}
function cautionDetail(d,info){
  if(!d.caution)return;
  const box=text('div',null,'ambiguity');
  const labels=['旧稿 A','当前稿 C'];
  const excerpt=(src,span,pos)=>{
    const first=Math.max(span.start,pos.start-140),last=Math.min(span.end,pos.end+140);
    const q=quote(src,{start:first,end:last},[[pos.start,pos.end]],'');
    if(first!==span.start)q.prepend(document.createTextNode('…'));
    if(last!==span.end)q.append(document.createTextNode('…'));
    return q;
  };
  if(d.caution.surface){
    box.append(text('b','完整写法不同'),text('p','标出的部分相同。再看相连的字母、标点和符号。'));
    d.caution.surface.forEach((span,i)=>{
      const line=text('div',null,'surface');
      line.append(text('span',labels[i]),excerpt(current[2*i],span,i?d.current:d.old));
      box.append(line);
    });
  }
  if(d.caution.other.some(Boolean)){
    box.append(text('b','六词片段另有位置'),text('p','下面是另一个可能的上下文。请比较所在句子和条件。'));
    d.caution.other.forEach((other,i)=>{
      if(!other)return;
      const at=other.target;
      box.append(text('p',labels[i]+' · 第 '+number(at.line)+' 行 · 第 '+number(at.column)+' 列'),
        excerpt(current[2*i],other.context,at));
    });
  }
  box.append(text('small','保留原配对。提示不计入读数或 CSV。'));
  info.append(box);
}
function changeDetails(d,info){
  const v=view;
  cautionDetail(d,info);
  info.append(text('p',explanations[d.reason],'explain'));
  const a=v.oldReadings[v.oldWindows[v.old[d.word]]],c=v.readings[v.windows[d.word]];
  const stats=text('div',null,'stats');
  if(d.old)changeReadout(stats,'旧稿 A',current[0],d.old,a);
  changeReadout(stats,'当前稿 C',current[2],d.current,c);
  if(d.old&&v.grid)stats.append(swapTable(v));
  info.append(stats);
}
