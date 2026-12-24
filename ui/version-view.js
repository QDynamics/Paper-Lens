'use strict';
(() => {
  const raw = /*TABLES*/null;
  const $ = id => document.getElementById(id);
  const labels = {legacy:'1.1', quick:'2.0 快速', desklib:'Desklib', luca:'Lukkinen'};
  const arms = {original:'原稿', reworded:'改写稿', mixed:'混合稿', generated:'独立起草稿'};
  const sets = [
    ['cc-introduction-quant','reworded','量子物理引言 · 改写'],
    ['cc-equal-quant','reworded','量子物理引言 · 两稿等窗数'],
    ['cc-introduction-all','reworded','全学科引言 · 改写'],
    ['cc-equal-all','reworded','全学科引言 · 两稿等窗数'],
    ['cc-abstract-quant','reworded','量子物理摘要 · 单窗改写'],
    ['cc-abstract-all','reworded','全学科摘要 · 单窗改写'],
    ['aig','mixed','背景与相关工作 · 混写'],
    ['aig-equal','mixed','背景与相关工作 · 混写等窗数'],
    ['field/Astrophysics and Astronomy','mixed','天体物理与天文 · 混写'],
    ['aig','reworded','背景与相关工作 · 改写'],
    ['aig-equal','reworded','背景与相关工作 · 改写等窗数'],
    ['field/Astrophysics and Astronomy','reworded','天体物理与天文 · 改写'],
    ['idm','generated','独立起草 · 不同论文'],
    ['pmc-early',null,'PMC 较早一组 · 仅原稿'],
    ['pmc-later',null,'PMC 较晚一组 · 仅原稿']
  ];
  const n = v => Number(v).toLocaleString('en-US');
  const digit = v => (100 * Math.abs(v)).toFixed(1);
  const pct = v => digit(v) + '%';
  const sign = v => v < 0 ? '−' : v > 0 ? '+' : '';
  const fmt = (v, auc=false) => auc ? Number(v).toFixed(3) : pct(v);
  const signed = (v, auc=false) => sign(v) + (auc ? Math.abs(v).toFixed(3) : digit(v));
  const interval = (a,b,auc=false) => '['+fmt(a,auc)+'，'+fmt(b,auc)+']';
  const diff = (v,a,b,auc=false) => signed(v,auc) + (auc ? '' : ' 个百分点') +
    '　[' + signed(a,auc) + '，' + signed(b,auc) + ']';
  const net = (v,verb) => v===0 ? verb+'总数不变' : (v>0?'多':'少')+verb+' '+n(Math.abs(v))+' 份';
  function index(csv, names){
    const [header,...lines]=csv.trimEnd().split('\n');
    const fields=header.split(',');
    const rows=new Map();
    for(const line of lines){
      const items=line.split(',');
      const record=Object.fromEntries(fields.map((k,i)=>[k,items[i]]));
      const key=names.map(k=>record[k]).join('|');
      if(rows.has(key)||items.length!==fields.length)throw Error('Invalid version table');
      rows.set(key,record);
    }
    return (...keys)=>{
      const value=rows.get(keys.join('|'));
      if(!value)throw Error('No row for '+keys.join(' '));
      return value;
    };
  }
  const measured=index(raw.rates,['group','side','method','budget']);
  const ordered=index(raw.order,['group','variant','method','contrast','metric']);
  for(const [i,s] of sets.entries())$('group').add(new Option(s[2],String(i)));
  let sorting=false;
  function bar(point,a,b){
    const x=v=>Math.max(0,Math.min(100,100*v))+'%';
    return '<svg height="16" width="100%" aria-hidden="true"><rect class="axis" x="0" y="6" width="100%" height="4" rx="2"/>'+
      '<rect class="interval" x="'+x(a)+'" y="4" width="'+x(b-a)+'" height="8" rx="2"/>'+
      '<line class="mark" x1="'+x(point)+'" x2="'+x(point)+'" y1="2" y2="14"/></svg>';
  }
  function meter(title,r,tone,auc=false){
    const p=sorting?r.value:r.rate, l=sorting?r.low:r.lo, h=sorting?r.high:r.hi;
    const volume=sorting?'':'<span class="count">'+n(r.alerts)+' / '+n(r.n)+'</span>';
    return '<div class="reading '+tone+'"><span class="label">'+title+'</span>'+
      '<div class="values"><b>'+fmt(p,auc)+'</b>'+volume+'<em>'+interval(l,h,auc)+'</em></div>'+bar(p,l,h)+'</div>';
  }
  function scoreChange(r,auc){
    return '<div class="effect"><b>'+signed(r.value,auc)+(auc?'':' 个百分点')+'</b><span>相对 1.1　['+
      signed(r.low,auc)+'，'+signed(r.high,auc)+']</span></div>';
  }
  function cells(title,r){
    const values=[['both','都提示'],['removed','仅 1.1'],['added','仅 2.0'],['neither','都未提示']];
    return '<div class="matrix"><h3>'+title+' · '+n(r.n)+' 份</h3><div class="cells">'+
      values.map(([k,label])=>'<div class="plate"><small>'+label+'</small><b>'+n(r[k])+'</b></div>').join('')+
      '</div><p>提示率相差 '+diff(r.delta,r.deltaLo,r.deltaHi)+'</p></div>';
  }
  function update(){
    const [g,side]=sets[Number($('group').value)];
    const abs=g.startsWith('cc-abstract');
    const independent=g==='idm';
    if(!side)sorting=false;
    $('ordered').disabled=!side;
    $('actual').setAttribute('aria-pressed',String(!sorting));
    $('ordered').setAttribute('aria-pressed',String(sorting));
    $('budgetField').hidden=sorting;
    $('metricField').hidden=$('orders').hidden=!sorting;
    $('method').disabled=abs;
    for(const opt of $('method').options)opt.disabled=(opt.value==='raw')!==abs;
    if(abs)$('method').value='raw';
    else if($('method').value==='raw')$('method').value='mean';
    const focus=$('focus').value, budget=$('budget').value, metric=$('metric').value;
    const auc=metric==='auc', basis=$('baseline').value, form=$('method').value;
    const name=labels[focus];
    const present=(s,k)=>measured(g,s,k,k==='legacy'?'coverage_ge_50':budget);
    const rank=(k,c='observed')=>ordered(g,side,k==='legacy'?basis:k+'-'+form,c,metric);
    const base=present('original','legacy'), current=present('original',focus);
    const earlier=side&&present(side,'legacy'), newer=side&&present(side,focus);
    const companion=side?arms[side]+'检出':'';
    const topic=g.startsWith('cc-')?'IDMGSP · CC':g.startsWith('pmc-')?'PMC':independent?'IDMGSP':'AIGTxt';
    const cohort=!side?n(base.n)+' 份原稿，缺少对应变体，无法比较检出率或排序':
      independent?n(base.n)+' 份原稿和 '+n(earlier.n)+' 份不同论文的起草稿':
      n(base.n)+' 对论文，原稿与'+arms[side]+'各 '+n(base.n)+' 份';
    const titles=sorting?['排序依据',$('metric').selectedOptions[0].textContent,'相对 1.1 的差值']:
        ['检测方式','原稿提示',companion];
    $('cohort').textContent=topic+'　·　'+cohort+'。一份原稿占 '+(100/base.n).toFixed(2)+' 个百分点。';
    const rowClass='line'+(side?'':' single');
    let html='<div class="'+rowClass+' head">'+titles.filter(Boolean).map(t=>'<span>'+t+'</span>').join('')+'</div>';
    const reference=(k)=>sorting? (k==='legacy'?$('baseline'):$('method')).selectedOptions[0].textContent:
      k==='legacy'?'历史线 ≥ 50%':(k==='quick'?'内置':'本机可选')+' · '+(abs?'单窗':'整节');
    const compare=basis==='rank'?'minusOldRank':'minusOldCoverage';
    for(const [k,title] of Object.entries(labels)){
      const control=k==='legacy'?title:'<button class="choose" data-pick="'+k+'" aria-pressed="'+(k===focus)+
        '" aria-label="与 1.1 对照，选择 '+title+'">'+title+'</button>';
      html+='<div data-engine="'+k+'" class="'+rowClass+(k===focus?' focus':'')+'"><h3>'+control+'<small>'+reference(k)+'</small></h3>';
      if(sorting){
        html+=meter(titles[1],rank(k),'pos',auc);
        html+=k==='legacy'?'<div class="effect"><span>比较基准</span></div>':scoreChange(rank(k,compare),auc);
      }else{
        html+=meter(titles[1],present('original',k),'neg');
        if(side)html+=meter(titles[2],present(side,k),'pos');
      }
      html+='</div>';
    }
    $('chart').innerHTML=html;
    const precision=sorting&&(metric.endsWith('01') ? 0.01 : 0.05);
    if(!sorting){
      $('headline').textContent='与 1.1 相比，'+name+'对原稿'+net(current.alerts-base.alerts,'提示')+
        (side?'，对'+arms[side]+net(newer.alerts-earlier.alerts,'检出'):'');
      $('interpret').textContent=(side?'有 '+n(newer.n-newer.alerts)+' 份'+arms[side]+'未被检出。':'这组只有原稿。')+
        '每款按各自条件检查。档位不同会改变误报和检出，这里的差是净变化。';
      $('stat').textContent='短线是实测比例，色带和方括号是 Wilson 95% 区间。每条横轴从 0 到 100%。1.1 沿用旧分析线。2.0 的档位取自校准样本，实际原稿提示率见表。';
      $('traceTitle').textContent='同一批稿件，哪些提示变了';
      $('matrix').innerHTML=cells('原稿',current)+(side?cells(arms[side],newer):'');
      $('guide').textContent='两代程序分别检查同一份稿件。“仅 1.1”和“仅 2.0”分别列出离开和进入提示的稿件数。方括号是按论文重抽 3,000 次的 95% 区间。';
    }else{
      const x=rank(focus), y=rank('legacy'), d=rank(focus,compare);
      const label=$('metric').selectedOptions[0].textContent;
      $('headline').textContent=label+'，1.1 为 '+fmt(y.value,auc)+'，'+name+' 为 '+fmt(x.value,auc);
      const message=auc?'AUC 概括整条排序曲线。':metric.startsWith('mean')?'这是检出曲线在所选低误报区间内的平均高度。':'这是按相同的实测原稿提示率做的回顾性插值。';
      const warning=!auc&&base.n*precision<1?' 这里一份原稿已超过所选误报率，尤其需要谨慎。':'';
      $('interpret').textContent=message+'不能当作默认设置的检出率。'+warning;
      $('stat').textContent='短线是估计值，色带和方括号是按论文重抽 3,000 次的 95% 区间。'+(auc?'每条横轴从 0 到 1。差值也用 AUC 单位。':'每条横轴从 0 到 100%。差值用百分点。');
      $('traceTitle').textContent='差值有多大，结果有多稳';
      const crossed=Number(d.low)<=0&&Number(d.high)>=0;
      $('matrix').innerHTML='<div class="matrix"><h3>'+name+' 减去 1.1</h3><p>'+diff(d.value,d.low,d.high,auc)+'</p></div>'+
        '<div class="matrix"><h3>重抽范围</h3><p>'+(Number(d.low)===0&&Number(d.high)===0?'在显示精度下，两者在这组的排序结果相同。':crossed?'区间包含零。样本不足以分清差异的方向。':'区间在零的同一侧。这个方向只适用于这组材料和所选指标。')+'</p></div>';
      $('guide').textContent=(independent?'两组取自不同论文，分开重抽。':'每次将同一篇的原稿和变体一起重抽。')+
       (abs?'摘要只取单个适用窗口的原分。':'平均百分位和高亮覆盖是两种不同的排序依据。平均百分位不改变默认提示。')+
       '所有数字都来自同一轮历史对照。';
    }
    $('origin').textContent=topic+'。'+(g.startsWith('cc-')?
      '按相应章节入口运行改写对照。量子组来自 quant-ph。等窗数指原稿和改写稿分成相同数量的检查窗口，仍可能包含不同词数。':
      independent?'两批材料没有逐篇对应关系。主题和长度可以影响分数。':!side?'仅使用第一处能定位的引言小节。':
      '把背景、相关工作等文本当成没有标题的引言送检。原稿、改写、混合三稿均合格。等窗子组要求三者的窗口数都相同。');
    const denominator=(title,r)=>'<dt>'+title+'</dt><dd>1.1 计入 '+n(r.oldAssessedWords)+' 词，2.0 检查 '+n(r.newCheckedWords)+
      ' / '+n(r.newTotalWords)+' 词。两代有效词数相同的有 '+n(r.sameWordCount)+' / '+n(r.n)+' 份。</dd>';
    $('denominator').innerHTML='<dl>'+denominator('原稿',base)+(side?denominator(arms[side],earlier):'')+'</dl>';
  }
  $('chart').addEventListener('click',e=>{
    const control=e.target.closest('[data-pick]');
    if(!control)return;
    const method=control.dataset.pick;
    $('focus').value=method;
    update();
    $('chart').querySelector('[data-pick="'+method+'"]').focus({preventScroll:true});
  });
  for(const id of ['group','budget','metric','method','baseline','focus'])$(id).addEventListener('change',update);
  for(const id of ['ordered','actual'])$(id).addEventListener('click',()=>{sorting=id==='ordered';update();});
  for(const key of ['rates','order'])$(key+'File').addEventListener('click',()=>{
    const a=document.createElement('a');
    a.href=URL.createObjectURL(new Blob([raw[key]],{type:'text/csv;charset=utf-8'}));
    a.download='version-'+key+'.csv';
    a.click();
    setTimeout(()=>URL.revokeObjectURL(a.href),30000);
  });
  update();
})();
