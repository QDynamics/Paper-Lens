(() => {
  'use strict';
  const source = /*EVIDENCE*/;
  const $ = id => document.getElementById(id);
  const roleNames = {abstract: '摘要', introduction: '引言', figure: '图解读'};
  const names = {rank:'档案排名', shift:'措辞', combined:'排名加措辞', contrast:'正文对照',
    edits:'正文加措辞', desklib:'Desklib', luca:'Lukkinen', half:'两稿词表',
    final:'仅后稿词表', amount:'改动比例'};
  const abstracts = {
    'quantum/test':'量子物理 · 主测', 'quantum/later':'量子物理 · 较晚',
    'physics/test':'其他物理 · 主测', 'physics/later':'其他物理 · 较晚'
  };
  const groups = {
    abstract:abstracts, introduction:{unseen:'全部合格样本','quant-ph':'仅 quant-ph'},
    figure:{all:'含数字图号', cue:'同时有解读线索'}
  };
  const labels = {write:'独立起草', complete:'接写', polish:'润色', light:'轻改', rewrite:'结构重写'};
  const tasks = {write:labels.write, complete:labels.complete, polish:labels.polish};
  const prefs = {
    family:'archive', role:'abstract', budget:'p05',
    abstract:'quantum/test', introduction:'unseen', figure:'all', task:'polish', fresh:'light',
    method:null
  };
  const int = n => n.toLocaleString('en-US');
  const pct = x => (x * 100).toFixed(2) + '%';
  const pp = x => (x < -0.00005 ? '−' : x >= 0.00005 ? '+' : '') + (100 * Math.abs(x)).toFixed(2);
  const pair = (values, formatter) => '[' + formatter(values[1]) + ', ' + formatter(values[2]) + ']';
  const vector = (values, formatter) => formatter(values[0]) + ' ' + pair(values, formatter);
  const span = (tag, text, cls) => {
    const node = document.createElement(tag);
    if (text !== undefined) node.textContent = text;
    if (cls) node.className = cls;
    return node;
  };
  function svgTag(tag, attrs) {
    const node = document.createElementNS('http://www.w3.org/2000/svg', tag);
    for (const [k, v] of Object.entries(attrs)) node.setAttribute(k, String(v));
    return node;
  }
  function choices(id, options, selected, visible=true) {
    const select = $(id);
    select.parentElement.hidden = !visible;
    select.replaceChildren();
    if (visible) {
      for (const [key, name] of Object.entries(options)) select.add(new Option(name, key));
      select.value = selected;
    }
  }
  function current() {
    const {family, role, budget, task, fresh} = prefs;
    const historical = family === 'archive';
    const revision = !historical && role === 'abstract' && fresh !== 'draft';
    const key = historical ? role + '/' + prefs[role] + (role === 'abstract' ? '/' + task : '') :
      revision ? 'revision/' + fresh : 'draft/' + role;
    const z = source.panels[key];
    const rows = z[budget];
    const target = budget === 'p05' ? 5 : 1;
    const label = historical ? (role === 'abstract' ? labels[task] : role === 'figure' ? '局部改写' : '独立生成') :
      revision ? labels[fresh] : '同题起草';
    const natural = revision ? '自然修订' : '原稿';
    const alternate = historical && role === 'abstract' ? labels[task] + '稿' :
      revision ? labels[fresh] + '稿' : (historical && role === 'figure' ? '改写稿' : '新稿');
    const dataset = historical ?
      {abstract:'GPABench2',introduction:'IDMGSP',figure:'DAGPap24'}[role] :
      revision ? 'arXiv · 量子物理' : 'Europe PMC · 同题';
    const scope = historical ? groups[role][prefs[role]] :
      revision ? '58 篇共同可比' : '40 篇同题';
    if (!Object.hasOwn(rows, prefs.method)) {
      prefs.method = historical ? {abstract:'combined',introduction:'edits',figure:'desklib'}[role] :
        (revision ? 'half' : role === 'abstract' ? 'combined' : role === 'introduction' ? 'edits' : 'luca');
    }
    return {historical, revision, key, z, rows, target, label, natural, alternate, dataset, scope,
            role, budget, method:prefs.method, row:rows[prefs.method]};
  }
  function filters(c) {
    for (const key of ['family','role','budget']) {
      for (const el of document.querySelectorAll('[data-' + key + ']')) {
        el.setAttribute('aria-pressed', String(el.dataset[key] === prefs[key]));
      }
    }
    const {historical, role} = c;
    if (historical) {
      choices('cohort', groups[role], prefs[role]);
      choices('task', tasks, prefs.task, role === 'abstract');
    } else {
      choices('cohort', role === 'abstract' ?
        {light:'量子摘要 · 轻改',rewrite:'量子摘要 · 结构重写',draft:'同题起草 · 整篇摘要'} :
        {draft:role === 'figure' ? '同题起草 · 依据原图与图注' : '同题起草 · 引言开头'},
        role === 'abstract' ? prefs.fresh : 'draft');
      $('cohort').disabled = role !== 'abstract';
      choices('task', {}, '', false);
    }
    if (historical || role === 'abstract') $('cohort').disabled = false;
  }
  function header(c) {
    const {historical, revision, target, scope, role, z} = c;
    $('overline').textContent = (historical ? '历史语料' : '新稿压力测试') + '　/　' + c.dataset + '　·　' + scope;
    $('headline').textContent = roleNames[role] + ' · ' + c.label + '的检出表现';
    $('origLabel').textContent = c.natural + '报警率';
    $('altLabel').textContent = c.alternate + '检出率';
    const info = [['校准目标', target + '%']];
    if (historical) {
      info.push(['定线原稿',z.calibration.map(int).join(' + ') + ' 篇']);
      if (role === 'abstract') info.push(['测试候选', int(z.source.pairs)+' 对']);
      else if (role === 'figure') info.push(['配对前', int(z.source.beforePairing)+' 篇']);
      else info.push(['候选原稿 / 生成', int(z.source.originals)+' / '+int(z.source.variants)]);
    }
    if (revision) info.push(['初选', z.initial + ' 篇'],['长度不足', (z.initial-z.originals)+' 篇']);
    if (z.paired) info.push([role === 'figure' && historical ? '同稿两处' : '按篇配对',int(z.originals) + ' 对']);
    else info.push(['原稿',int(z.originals) + ' 篇'],['独立生成',int(z.variants) + ' 篇']);
    if (role !== 'abstract') info.push(['取样',role === 'introduction' ? '开头 120 词' : '120 词']);
    if (!historical) info.push(['起草者', '仅本次主会话']);
    $('scope').replaceChildren(...info.map(([key,value]) => {
      const el = span('span',key+'　'); el.append(span('b',value)); return el;
    }));
  }
  function axis(node, max) {
    node.replaceChildren(...[0,max/2,max].map(n=>span('span',Math.round(n*100)+'%')));
  }
  function plot(triple, max, target) {
    const x = v => 100 * Math.min(max, Math.max(0, v)) / max + '%';
    const svg = svgTag('svg',{height:21, 'aria-hidden':true});
    const draw = (x1,y1,x2,y2,stroke,width,attrs={}) => svg.append(svgTag('line',
      {x1,y1,x2,y2,stroke,'stroke-width':width,...attrs}));
    draw(0,11,'100%',11,'#d6e0de',1.25);
    for (const t of [0,0.5,1]) draw(100*t+'%',8,100*t+'%',14,'#c9d6d3',1);
    if (target) draw(x(target),0,x(target),21,'#ab4723',1.5,{'stroke-dasharray':'3 2'});
    const [point,lo,hi] = triple.map(x);
    draw(lo,11,hi,11,'currentColor',2);
    for (const a of [lo,hi]) draw(a,7,a,15,'currentColor',1.5);
    svg.append(svgTag('circle',{cx:point,cy:11,r:4.4,stroke:'white','stroke-width':1.2,fill:'currentColor'}));
    return svg;
  }
  function drawTable(c) {
    const {z, rows, historical, target, method} = c;
    const max = historical ? 0.12 : 0.30;
    const list = $('rows');
    list.replaceChildren();
    for (const [name,v] of Object.entries(rows)) {
      const button = span('button');
      button.type = 'button';
      button.dataset.method = name;
      button.setAttribute('aria-pressed',String(method === name));
      const id = span('span',names[name],'method');
      if (name === z.first) id.append(span('small','比较基准'));
      if (name === 'amount') id.append(span('small','修改幅度对照'));
      button.append(id);
      for (const [i,key] of ['fpr','tpr'].entries()) {
        const domain = i ? 1 : max;
        const a = v.joint[key];
        const cell = span('span',undefined,'metric ' + key);
        const val = span('span',undefined,'numeric');
        const n = i ? z.variants : z.originals;
        const count = int(v.historicalCounts[i])+' / '+int(n);
        const label = (i ? c.alternate+'检出率 ' : c.natural+'报警率 ') + vector(a,pct) + '，' + count;
        cell.title = label;
        val.append(span('span',pct(a[0]),'rate'),span('span',count,'counts'));
        val.setAttribute('aria-hidden','true');
        cell.append(val,plot(a,domain,i ? null : target/100),span('span',label,'sr'));
        button.append(cell);
      }
      list.append(button);
    }
    axis($('originalAxis'),max);
    axis($('variantAxis'),1);
    $('plotNote').textContent = '左列量程为 0–' + Math.round(max*100) + '%，右列为 0–100%。分数超过原校准线才计入。' +
      (historical ? '区间同时考虑定线和测试样本的变化。' : '区间按每组实际篇数计算，定线保持不变。');
  }

  function detail(c) {
    const {historical,revision,z,method,row,budget,target,rows} = c;
    $('detailLabel').textContent = historical ? '排序诊断　/　原稿误报同为 ' + target + '%' : '按原校准线　/　' + target + '% 档';
    const box = $('delta');
    const facts = span('div',undefined,'facts');
    const fact = (label,value) => {
      const el = span('div',undefined,'fact');
      el.append(span('span',label),span('b',value));
      facts.append(el);
    };
    const bounds = span('div',undefined,'bounds');
    const big = span('p',undefined,'big');
    const line = span('p',undefined,'interpret');
    if (historical) {
      const base = rows[z.first];
      $('dtitle').textContent = names[method] + (row.delta ? ' 相对 ' + names[z.first] : ' · 比较基准');
      const tested = row.delta ? row.delta.rocAt : row.joint.rocAt;
      if (row.delta) {
        big.textContent = pp(tested[0]);
        big.append(span('small','个百分点'));
        bounds.textContent = '检出差的 95% 区间 ' + pair(tested,pp);
        fact('基准检出率',pct(base.joint.rocAt[0]));
        fact('所选方法检出率',pct(row.joint.rocAt[0]));
        fact('0–' + target + '% 平均检出差',pp(row.delta.meanLowRoc[0])+' 个百分点');
        const straddles = tested[1] <= 0 && tested[2] >= 0;
        const conclusion = straddles ? '区间包含零，方向仍有不确定性。' :
          (tested[1] > 0 ? '这组历史样本上，所选方法检出更多。' : '这组历史样本上，所选方法检出更少。');
        if (straddles) bounds.append(span('strong','　含零'));
        line.textContent = conclusion + '按原校准线，检出差为 ' + pp(row.delta.tpr[0]) +
          ' 个百分点，原稿报警差为 ' + pp(row.delta.fpr[0]) + ' 个百分点。';
      } else {
        big.textContent = pct(tested[0]);
        bounds.textContent = '检出率的 95% 区间 ' + pair(tested,pct);
        fact('0–' + target + '% 平均检出率',pct(row.joint.meanLowRoc[0]));
        fact('原校准线下的检出率',pct(row.joint.tpr[0]));
        fact('原稿实际报警率',pct(row.joint.fpr[0]));
        line.textContent = '选其他方法可查看相对这一行的检出率差及其区间。所有同误报读数都由测试集的经验 ROC 插值得到。';
      }
    } else {
      $('dtitle').textContent = names[method] + ' · ' + c.alternate + '检出';
      big.textContent = row.historicalCounts[1] + ' / ' + z.variants;
      bounds.textContent = '检出率 ' + vector(row.joint.tpr,pct);
      fact('未检出的新稿', (z.variants-row.historicalCounts[1]) + ' 篇');
      fact(c.natural+'报警', row.historicalCounts[0] + ' / ' + z.originals);
      fact('排序 AUC', row.auc[0].toFixed(3));
      if (revision) {
        line.textContent = method === 'amount' ?
          '改动幅度可以区分部分大幅重写。人类作者也会大改，改动量不能证明谁写了这段话。' :
          '两类新稿均由同一主会话只看第一版后起草。自然修订来自同一批论文。此处没有根据新稿重新选择阈值。';
      } else {
        line.textContent = '四种方法同时漏掉 ' + z.miss[budget][0] + ' 份新稿，至少一种方法提示了 ' +
          z.anyFP[budget][0] + ' 份原稿。各方法可提示同一份稿件，不能将各行相加。';
      }
    }
    box.replaceChildren(big,bounds,facts,line);
    $('status').textContent = [c.scope,$('headline').textContent,$('detailLabel').textContent,
      $('dtitle').textContent,big.textContent,bounds.textContent].join('。');
  }
  function caution(c) {
    const {historical, role, budget, target} = c;
    const revision = role === 'abstract' && prefs.task === 'polish';
    if (historical && revision) {
      const z = source.panels['revision/light'];
      const r = source.panels['revision/rewrite'];
      $('warning').textContent = '换到新起草的量子摘要，表现会怎样？';
      $('context').textContent = '另一次两稿词表实验在 ' + target + '% 档只检出 ' +
        z[budget].half.historicalCounts[1] + '/' + z.variants + ' 份轻改、' +
        r[budget].half.historicalCounts[1] + '/' + r.variants + ' 份重写，并对 ' +
        z[budget].half.historicalCounts[0] + ' 份自然修订报警。任务和方法都变了，不能把两组相减。';
    } else if (historical) {
      const z = source.panels['draft/' + role];
      $('warning').textContent = '换成依据研究材料新写的' + roleNames[role] + '，会漏掉多少？';
      $('context').textContent = '在另一组同题压力测试中，' + target + '% 档下四种方法共同漏掉 ' +
        z.miss[budget][0] + '/' + z.variants + ' 份新稿，至少一种方法对 ' +
        z.anyFP[budget][0] + '/' + z.originals + ' 份原稿报警。样本、定线和写作任务均有变化。';
    } else {
      $('warning').textContent = '只有一个起草者，不能代表所有写作方式';
      $('context').textContent = (c.revision ?
        '另两篇轻改摘要不足 80 词，留在跳过记录中。以往公开版本仅作自然修订对照，无法排除作者外的协助。' :
        '起草前提供题目、同一论文其他位置的材料、原图和图注。收齐 120 份新稿后才读对应原稿及分数。') +
        '所有检测方法只看文字。这组实验不能验证图像理解或科学结论的正确性。';
    }
    $('other').textContent = historical ? '查看新稿测试 →' : '返回历史语料 →';
  }
  function note(container, title, text) {
    const el = span('div');
    el.append(span('h3',title),span('p',text));
    container.append(el);
  }
  function notes(c) {
    const {historical, role, revision, target} = c;
    const el = $('why');
    el.replaceChildren();
    if (historical) {
      const constraints = {
        abstract:'量子组仅取首分类为 quant-ph 的论文。其他物理组排除含该分类的交叉稿。只纳入原稿与变体都通过解析、长度和截断筛查的论文。较晚组单独报告。',
        introduction:'原稿和独立生成来自不同论文。每份取开头 120 词。一般原稿与引言分别定线，取两者中较高者。quant-ph 是全部合格样本的子组。',
        figure:'同篇论文的原稿与改写取自不同位置。只要求数字图号时也会纳入流程说明。额外要求解读线索仍无法保证每处都在解释图。'
      };
      note(el,'哪些论文计入比较',constraints[role]);
      note(el,'校准目标和实际误报','原稿只提供来源近似。'+target+'% 指定定线目标，图中实测值会偏离目标。按论文重采样 ' +
        int(source.draws)+' 次，保留同稿及方法间的对应关系，报告 95% 分位区间。各组可能重用同一论文。');
      note(el,'同误报检出差','对测试分数的经验 ROC 在 '+target+
        '% 处插值，竖直段取上端。0–'+target+'% 平均值为该段面积除以区间宽度。只重采样测试论文。没有从测试集推导部署阈值，区间未经多重比较校正。');
    } else {
      note(el,'比较单位',revision ?
        '同一论文的初稿分别对应真实后续版本、轻改版本和重写版本。两稿词表用后稿分减去一半前稿分。仅后稿词表只用后稿。改动比例是修改幅度对照。' :
        '每篇对应一个原稿与一个同题新稿。'+(role==='abstract' ?
          '采用完整独立摘要，两侧不要求等长。' : '统一比较开头 120 个英文正文词元。编辑器可能因为句界或长度采用不同的窗口。'));
      note(el,'小样本与漏检','率的 95% 区间采用 Wilson 方法。原稿报警用作误报近似。样本来自公开历史论文，评分组件或起草者可能见过这些论文。没有使用新稿做阈值校准。');
      note(el,'为什么同时给出 AUC','AUC 衡量分数把新稿排在原稿前面的能力，同分计半。高 AUC 仍可能在指定校准线下漏掉大量新稿。保留原分数方向与按篇重采样的区间。');
    }
    const filename = historical ? 'cutoff-audit.json' : revision ? 'quantum-revisions/evaluation.json' : 'results/matched-evaluation.json';
    const detail = historical ? 'panels / ' + c.key + ' / budgets / ' + c.budget :
      revision ? 'edits / ' + prefs.fresh + ' / main / methods / 方法 / ' + c.budget :
      'all / ' + (role==='abstract'?'app':'equal') + ' / roles / ' + role + ' / methods / 方法 / ' + c.budget;
    const origin = $('provenance');
    origin.replaceChildren(span('p','完整离线包中的原始文件与 SHA-256'),
      span('code','research/v2/'+filename), span('code',source.files[filename]),span('p','分组位置'),span('code',detail));
    origin.append(span('p','本页只读取随附的统计量，不加载检测器，不使用网络。导出表中的率和差值均以小数表示，0.05 等于 5% 或 5 个百分点。空白表示该实验没有这个指标。'));
    origin.append(span('p','方法代号　' + Object.keys(c.rows).map(k=>k+' = '+names[k]).join('，')+'。'));
    origin.append(span('p','fpr 是对照原稿报警率，tpr 是变体检出率。rocAt 为同误报检出率，meanLowRoc 为低误报区域的平均检出率。delta 表示相对参考方法的差，cut 表示原校准线，lo95 与 hi95 是 95% 区间端点。'));
  }

  function exact(c) {
    const el = $('values');
    const head = $('precision').querySelector('summary');
    head.textContent = c.historical ? '查看精确区间和定线敏感性' : '查看各方法的精确区间';
    el.replaceChildren();
    function table(title, headings, render) {
      const frame = span('div',undefined,'table');
      const table = span('table');
      table.setAttribute('aria-label',title);
      const namesRow = table.createTHead().insertRow();
      for (const heading of headings) {
        const th = span('th',heading); th.scope='col'; namesRow.append(th);
      }
      const body = table.createTBody();
      for (const [k, v] of Object.entries(c.rows)) {
        const tr = body.insertRow();
        const th = span('th',names[k]); th.scope='row'; tr.append(th);
        for (const value of render(v)) tr.insertCell().textContent = value;
      }
      frame.append(table); frame.tabIndex=0;
      frame.setAttribute('role','region'); frame.setAttribute('aria-label',title);
      el.append(frame);
    }
    const rateHeaders = ['方法', c.natural+'报警率', c.alternate+'检出率'];
    const rateCells = v => [vector(v.joint.fpr,pct),vector(v.joint.tpr,pct)];
    if (!c.historical) {
      table('实际判定与排序',[...rateHeaders,'AUC'],v=>[...rateCells(v),vector(v.auc,n=>n.toFixed(3))]);
      return;
    }
    const fmt = n => n.toFixed(4);
    table('实际判定与敏感性',[...rateHeaders,'原校准线','提示变化篇数'],v=>[...rateCells(v),vector(v.cut,fmt),
      v.thresholdSensitive.map(int).join(' / ')]);
    el.append(span('p','提示变化篇数依次列出原稿与变体。在固定测试分数时，只更换校准样本，比较阈值的第 2.5 和第 97.5 百分位两端有多少提示改变。这些变化不代表误报。各方法分数单位不同，阈值不能横向比较。'));
    const roc = ['方法','同误报检出率','低误报平均','同误报检出差','低误报平均差'];
    table('测试排序诊断',roc,v=>[vector(v.joint.rocAt,pct),vector(v.joint.meanLowRoc,pct),
      ...(v.delta?[vector(v.delta.rocAt,pp),vector(v.delta.meanLowRoc,pp)]:['基准','基准'])]);
    el.append(span('p','最后两列以百分点给出与首行的差值及区间。差值的区间来自同一次重采样中的方法比较。'));
  }
  function refresh() {
    const c = current();
    filters(c); header(c); drawTable(c); detail(c); caution(c); notes(c); exact(c);
  }
  function exportCsv(c) {
    const stats = ['fpr','tpr','rocAt','meanLowRoc'];
    const fields = [...stats,...stats.map(k=>'delta_'+k),'cut','auc'];
    const data = [['panel','calibration_target','method','reference','original_total','variant_total',
      'original_alerts','variant_detections','original_sensitive','variant_sensitive',
      ...fields.flatMap(k=>[k,k+'_lo95',k+'_hi95'])]];
    for (const [method,v] of Object.entries(c.rows)) {
      const scores = [...stats.map(k=>v.joint[k]),...stats.map(k=>v.delta?.[k]),v.cut,v.auc];
      data.push([c.key,c.target/100,method,c.z.first||'',c.z.originals,c.z.variants,...v.historicalCounts,
        ...(v.thresholdSensitive||['','']), ...scores.flatMap(t=>t||['','',''])]);
    }
    const csv = '\ufeff'+data.map(row=>row.join(',')).join('\r\n')+'\r\n';
    const a = span('a');
    a.download = 'PaperLens-'+c.key.replaceAll('/','-')+'-'+c.budget+'.csv';
    a.href = URL.createObjectURL(new Blob([csv],{type:'text/csv;charset=utf-8'}));
    a.click();
    setTimeout(()=>URL.revokeObjectURL(a.href),3000);
  }
  for (const key of ['family','role','budget']) {
    for (const el of document.querySelectorAll('[data-'+key+']')) {
      el.addEventListener('click',()=>{
        if (prefs[key]===el.dataset[key]) return;
        if (key==='family' && el.dataset[key]==='fresh' && prefs.role==='abstract') {
          prefs.fresh=prefs.task==='polish'?'light':'draft';
        }
        prefs[key] = el.dataset[key];
        if (key!=='budget') prefs.method=null;
        refresh();
      });
    }
  }
  $('cohort').addEventListener('change',e=>{
    prefs[prefs.family==='archive'?prefs.role:'fresh']=e.target.value;
    prefs.method=null; refresh();
  });
  $('task').addEventListener('change',e=>{ prefs.task=e.target.value; refresh(); });
  $('rows').addEventListener('click',e=>{
    const el = e.target.closest('button[data-method]');
    if (!el) return;
    prefs.method=el.dataset.method;
    for (const btn of $('rows').children) btn.setAttribute('aria-pressed',String(btn===el));
    detail(current());
  });
  $('other').addEventListener('click',()=>{
    const family = prefs.family==='archive'?'fresh':'archive';
    const control = document.querySelector('[data-family="'+family+'"]');
    control.click(); control.focus(); window.scrollTo(0,0);
  });
  $('export').addEventListener('click',()=>exportCsv(current()));
  $('print').addEventListener('click',()=>window.print());
  refresh();
})();
