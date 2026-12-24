'use strict';
(()=>{
  const $=id=>document.getElementById(id);
  function make(tag,name,text){
    const node=document.createElement(tag);
    if(name)node.className=name;
    if(text!=null)node.textContent=text;
    return node;
  }
  const names={quick:'快速检查',desklib:'Desklib',luca:'Lukkinen',rank:'档案排名',contrast:'正文对照',
    edits:'对照加措辞',cross:'修订用词',combined:'排名加措辞',shift:'措辞'};
  const kinds={abstract:'摘要',introduction:'引言',methods:'方法',body:'正文',discussion:'讨论',results:'结果',figure:'图解读',caption:'图注'};
  const reasons={above:'报警','at-or-below':'未报警',clipped:'输入截断','unsupported-language':'语言不支持','no-reference':'无参考'};
  const labels={a:'仅 A 报警',b:'仅 B 报警',both:'均报警',none:'均未报警',missing:'未评估'};
  const singleLabels={a:'报警',none:'未报警',missing:'未评估'};
  const shownName=k=>state.b?labels[k]:singleLabels[k];
  const format=n=>n.toLocaleString('zh-CN');
  const score=v=>v==null?'—':Number(v.toPrecision(8)).toString();
  const place=w=>kinds[w.kind]+' · 第 '+w.line+' 行';
  const red=k=>['a','b','both'].includes(k);
  const tag=k=>make('span','pill '+(k==='both'?k:red(k)?'flag':k==='missing'?k:''),shownName(k));
  const pagesize=40;
  let state=null,source=null,example=false,filter='all',selected=-1,page=0,ticket=0,visible=[];
  function notify(text=''){
    $('message').hidden=!text;
    $('message').textContent=text;
  }
  function panel(side,item){
    const heading=$(side+'t'),hint=$(side+'d');
    if(!item){
      heading.textContent=side==='a'?'第一份报告':'第二份报告';
      hint.textContent=side==='a'?'先打开一份本地 JSON 报告。':'可选。对同稿换用另一种方法或阈值。';
      return;
    }
    const s=item.settings;
    heading.textContent=[names[s.engine],s.domain==='physics'?'物理':'通用',s.rawOnly?'仅原分':s.budget==='p05'?'5% 档':'1% 档'].join(' · ');
    const metric=s.engine==='quick'?[...new Set(item.rows.flatMap(w=>w.engine?[names[w.engine]]:[]))].join('、'):
      s.device.toUpperCase()+' '+s.precision.toUpperCase()+(s.imported?' · 导入分数，来源未核实':' · 本机运行');
    const coverage=item.checked?'高亮 '+format(item.alertWords)+' / '+format(item.checked)+' 词（'+Number(item.coverage.toFixed(1))+'%）':'没有可比较的词';
    hint.textContent=[metric,coverage,item.repeat?'附逐条复算':''].filter(Boolean).join(' · ');
  }
  function drawFrame(){
    panel('a',state?.a);panel('b',state?.b);
    $('mode').classList.toggle('real',!example);
    $('mode').textContent=example?'内置示例 · 虚构稿':'仅在本机读取';
    $('openB').disabled=!state||example;
    $('swap').hidden=!state?.b;
    $('openText').hidden=!state||example||source!==null;
    $('dropText').hidden=!state||example||source===null;
    $('review').hidden=!state;
    $('empty').hidden=!!state;
    $('match').textContent=state?(state.b?'同一正文指纹，窗口已对齐':'仅报告 A')+
      ' · '+state.a.hash.slice(0,12)+'…'+(source!==null?' · 原文已核对':' · 未载入原文'):'清空后可打开新的报告。';
    $('digest').textContent=state?'正文 SHA-256　'+state.a.hash:'';
    if(!state){
      for(const k of ['tabs','rows','kind','selected','subhead','page','headline','denominator'])$(k).replaceChildren();
      visible=[];return;
    }
    const {a,b,counts:c}=state;
    const diff=c.a.windows+c.b.windows;
    $('headline').textContent=state.windows===0?'没有可比较的主窗口':
      b?(diff?format(diff)+' 处判定不同':'可比窗口的判定均一致'):format(c.a.windows)+' 处报警';
    $('denominator').textContent=(b?'共同可比 ':'可比 ')+format(state.windows)+' 个窗口，'+format(state.shared)+
      ' / '+format(a.total)+' 词'+(a.total>a.rows.reduce((n,r)=>n+r.words,0)?' · 部分正文未成窗':'');
    const controls=[['all','全部',state.rows.length]];
    if(b)controls.push(['diff','判定不同',diff]);
    for(const key of Object.keys(b?labels:singleLabels))controls.push([key,shownName(key),c[key].windows]);
    if(a.repeat||b?.repeat)controls.push(['repeat','复算翻转',state.unstable]);
    $('tabs').replaceChildren();
    for(const [key,text,n] of controls){
      const btn=make('button','',text);
      btn.dataset.key=key;
      btn.append(make('b','',format(n)));
      btn.addEventListener('click',()=>{filter=key;refresh();});
      $('tabs').append(btn);
    }
  }
  function setup(a,b=null,text=null,sample=false){
    state=a?Comparisons.combine(a,b):null;
    source=text;example=sample;selected=-1;page=0;filter='all';
    notify();
    drawFrame();
    if(!state)return;
    const kind=$('kind');
    kind.replaceChildren(new Option('全部位置','all'));
    for(const k of new Set(a.rows.map(w=>w.kind)))kind.add(new Option(kinds[k],k));
    if(a.rows.some(w=>w.role?.startsWith('figure')))kind.add(new Option('涉图窗口','numbered'));
    refresh();
  }
  function refresh(){
    page=0;
    for(const tab of $('tabs').children)tab.setAttribute('aria-pressed',String(tab.dataset.key===filter));
    const kind=$('kind').value;
    visible=state.rows.filter(r=>(filter==='all'||filter===r.key||filter==='diff'&&['a','b'].includes(r.key)||filter==='repeat'&&r.flipped)&&
      (kind==='all'||kind===r.left.kind||kind==='numbered'&&r.left.role?.startsWith('figure')));
    const first=visible.find(r=>r.flipped)||visible.find(r=>red(r.key))||visible[0];
    selected=first?first.left.id:-1;
    if(first)page=Math.floor(visible.indexOf(first)/pagesize);
    inventory();
  }
  function inventory(){
    const count=Math.ceil(visible.length/pagesize);
    $('download').disabled=visible.length===0;
    $('subhead').textContent='已选 '+format(visible.length)+' 个窗口 · '+format(visible.reduce((n,r)=>n+r.left.words,0))+' 词';
    $('rows').replaceChildren();
    for(const r of visible.slice(page*pagesize,(page+1)*pagesize)){
      const w=r.left;
      const b=make('button','row'),top=make('span','item-title'),foot=make('span','row-states');
      b.dataset.id=w.id;
      top.append(make('strong','',place(w)),tag(r.key));
      foot.append(make('span','',w.words+' 词'),make('span','',w.firstSentence===w.lastSentence?'句 '+(w.firstSentence+1):
        '句 '+(w.firstSentence+1)+'–'+(w.lastSentence+1)));
      if(r.flipped)foot.append(make('span','warn','复算翻转'));
      if(r.key==='missing'){
        const d=[!w.ref?'A '+reasons[w.state]:null,r.right&&!r.right.ref?'B '+reasons[r.right.state]:null];
        foot.append(make('span','',d.filter(Boolean).join(' · ')));
      }
      b.append(top,foot);
      b.addEventListener('click',()=>{selected=w.id;detail();});
      $('rows').append(b);
    }
    $('paging').hidden=count<=1;
    $('back').disabled=!page;$('next').disabled=page+1>=count;
    $('page').textContent=(page+1)+' / '+count;
    $('rows').scrollTop=0;
    detail();
    const current=$('rows').querySelector('[aria-current=true]');
    if(current){
      const amount=current.getBoundingClientRect().bottom-$('rows').getBoundingClientRect().bottom;
      if(amount>0)$('rows').scrollTop+=amount+5;
    }
  }
  function card(side,w){
    const node=make('section','detail '+side);
    const heading=make('div','status'),h=make('h3');
    h.append(make('em','',side.toUpperCase()),document.createTextNode(names[w.engine]||'未运行'));
    heading.append(h,make('span','tag '+(w.ref?.above?'flag':''),reasons[w.state]));
    node.append(heading);
    function stat(name,n){
      const line=make('div','labelbox'),x=make('b','',score(n));
      x.title=String(n);
      line.append(make('span','',name),x);
      node.append(line);
    }
    if(w.raw!=null)stat('原始分',w.raw);
    if(w.ref){
      stat('报警阈值',w.ref.threshold);
      stat('参考百分位',w.ref.centile);
      const label=w.ref.role?(w.ref.role==='abstract0'?'物理摘要':w.ref.role.startsWith('figure')?'涉图正文':'物理引言'):'通用';
      node.append(make('p','',label+'参考 · '+format(w.ref.n)+' 个样本'+(w.approximate?' · 近似长度':'')));
      if(score(w.raw)===score(w.ref.threshold))node.append(make('p','','显示位数有限，按保存的完整数值判定。'));
    }
    if(w.repeat){
      const q=w.repeat;
      const result=({added:'改为报警',lost:'改为未报警',same:'判定一致',clipped:'有截断','no-reference':'没有阈值'})[q.state];
      node.append(make('p','repeat'+(q.flipped?' flag':''),'逐条复算 '+score(q.raw)+' · '+result));
    }
    return node;
  }
  function why({left:a,right:b,key,flipped}){
    if(key==='missing')return '至少一份读数缺少可用参考。无参考、截断或语言不支持都应保留为未评估。';
    if(flipped)return '相同文本逐条复算时跨过了阈值。原报告的判断已保留。先核对上下文和编辑记录，避免依赖这次分界。';
    if(!b)return '当前只查看报告 A。可以打开相同稿件的另一份报告，对照原始分和阈值。';
    if(a.engine!==b.engine)return '此处采用两种不同的评分方法。原始分的量纲不同，请分别对照各自的阈值。';
    if(a.raw===b.raw&&a.ref.threshold!==b.ref.threshold){
      return '两份报告的原始分相同。'+(a.ref.above!==b.ref.above?
        '阈值改变了这一段的判定。分数严格大于阈值才会报警。':'虽然阈值不同，这段文字的判定仍然一致。');
    }
    if(a.raw!==b.raw)return '同一种方法的原始分发生了变化。请核对评分设备、分批方式和输入来源。仅凭分差无法确定原因。';
    if(key==='both')return '两份报告都把这段列为复核对象。两次检查可能共享参考材料，不能当成独立证据。';
    return '两份报告在这里都未报警。仍要检查论证、关键数字和限制条件。';
  }
  function detail(){
    const dest=$('selected');
    dest.replaceChildren();
    for(const item of $('rows').children)item.setAttribute('aria-current',String(+item.dataset.id===selected));
    const r=state.rows[selected];
    if(!r){
      dest.append(make('h2','','没有符合条件的窗口'),make('p','lead','请更改位置范围或上方筛选。没有合适的窗口时，不能据此判断来源。'));
      return;
    }
    const w=r.left,title=make('div','item-title');
    title.append(make('h2','',place(w)),tag(r.key));
    dest.append(title,make('p','lead','第 '+w.column+' 列 · '+format(w.words)+' 词 · UTF-16 ['+w.start+', '+w.end+')'));
    if(source===null)dest.append(make('p','no-text','只读取了报告。可载入对应原文，核对指纹后在这里查看段落。'));
    else{
      const quote=make('blockquote','',source.slice(w.start,w.end));
      quote.lang='en';quote.tabIndex=0;dest.append(quote);
    }
    const metrics=make('div','metrics');
    metrics.append(card('a',w));
    if(r.right)metrics.append(card('b',r.right));
    dest.append(metrics,make('p','brief',why(r)));
  }
  async function fileText(file,limit){
    if(!file.size||file.size>limit*1024*1024)throw new Comparisons.InputError('请选择非空文件，大小不超过 '+limit+' MiB。');
    const bytes=await file.arrayBuffer();
    return new TextDecoder('utf-8',{fatal:true}).decode(bytes);
  }
  async function loadFile(file,slot){
    const id=++ticket;
    if(slot==='A')setup(null);
    if(slot==='B'){
      if(!state||example)return;
      setup(state.a,null,source);
    }
    if(slot==='Text'){
      if(!state||example)return;
      source=null;drawFrame();refresh();
    }
    notify();
    try{
      const text=await fileText(file,slot==='Text'?8:64);
      if(ticket!==id)return;
      if(slot==='Text'){
        const body=text.replace(/\r\n?/g,'\n');
        await Comparisons.matchSource(state.a,body);
        if(ticket===id){source=body;drawFrame();refresh();}
      }else{
        const saved=Comparisons.read(JSON.parse(text));
        if(slot==='A')setup(saved);
        else setup(state.a,saved,source);
      }
    }catch(e){
      if(ticket===id)notify(e instanceof Comparisons.InputError?e.message:'无法打开该文件。请检查 UTF-8 编码与 JSON 格式。');
    }
  }
  function demo(){
    const id=++ticket;
    const a=Comparisons.read(SAMPLE.a),b=Comparisons.read(SAMPLE.b);
    Comparisons.matchSource(a,SAMPLE.source).then(()=>{
      if(id===ticket)setup(a,b,SAMPLE.source,true);
    }).catch(()=>{if(id===ticket){setup(null);notify('浏览器未能验证示例指纹，仍可单独载入报告。');}});
  }
  for(const slot of ['A','B','Text']){
    const field=$('file'+slot);
    $('open'+slot).addEventListener('click',()=>field.click());
    field.addEventListener('change',()=>{
      const f=field.files[0];field.value='';
      if(f)loadFile(f,slot);
    });
  }
  $('demo').addEventListener('click',demo);
  $('reset').addEventListener('click',()=>{ticket++;setup(null);});
  $('swap').addEventListener('click',()=>{if(state?.b){ticket++;setup(state.b,state.a,source,example);}});
  $('dropText').addEventListener('click',()=>{ticket++;source=null;notify();drawFrame();refresh();});
  $('kind').addEventListener('change',refresh);
  for(const [id,by] of [['back',-1],['next',1]])$(id).addEventListener('click',()=>{
    const row=visible[(page+by)*pagesize];
    if(row){page+=by;selected=row.left.id;inventory();}
  });
  $('download').addEventListener('click',()=>{
    if(!visible.length)return;
    const url=URL.createObjectURL(new Blob([Comparisons.csv(visible)],{type:'text/csv;charset=utf-8'}));
    const link=make('a');link.href=url;link.download='paper-lens-windows.csv';
    document.body.append(link);link.click();link.remove();
    setTimeout(()=>URL.revokeObjectURL(url),1000);
  });
  setup(null);demo();
})();
