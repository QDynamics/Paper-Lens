'use strict';
// Project incoming reports onto an allowlist. No report string is interpreted as HTML,
// a filename, a URL or a detector. Only compare the original nonoverlapping windows.
const Comparisons=(()=>{
  const {reference}=require('../lib/signals');
  const {validScore,adapters}=require('../lib/adapters');
  const kinds=['abstract','introduction','methods','body','discussion','results','figure','caption'];
  const roles=[null,'abstract0','introduction60','introduction120','figure60','figure120'];
  const methods=['rank','combined','shift','contrast','edits','cross','desklib','luca'];
  const states=['above','at-or-below','clipped','unsupported-language','no-reference'];
  const groupKeys=['id','start','end','line','column','section','kind','words','role',
    'firstSentence','lastSentence','firstParagraph','lastParagraph'];
  const axes=['a','b','both','none','missing'];
  const digest=/^[0-9a-f]{64}$/;
  class InputError extends Error{}
  function demand(ok,msg='文件内容与 Paper Lens 2.x 的报告格式或计数不符，请重新导出 JSON 报告。'){
    if(!ok)throw new InputError(msg);
  }
  function integer(v,min=0){return Number.isSafeInteger(v)&&v>=min&&v<=1e8;}
  function choice(v,allowed){demand(allowed.includes(v));return v;}
  function copy(v,fields){return Object.fromEntries(fields.map(k=>[k,v[k]]));}
  function same(a,b,props){return props.every(k=>a[k]===b[k]);}
  function readSettings(s){
    demand(s&&s.detector);
    const v=copy(s,['profile','tex','budget','domain','rawOnly','abstractMetric','bodyMetric']);
    v.engine=choice(s.detector.engine,['quick','desklib','luca']);
    choice(v.profile,['auto','figure-summary',...kinds]);
    choice(v.budget,['p01','p05']);
    choice(v.domain,['general','physics']);
    demand(typeof v.tex==='boolean'&&typeof v.rawOnly==='boolean');
    if(v.engine==='quick'){
      choice(v.abstractMetric,['rank','combined','shift']);
      choice(v.bodyMetric,['contrast','edits','cross']);
    }else{
      const d=s.detector;
      demand(d.revision===adapters[v.engine].revision&&typeof d.fingerprint==='string'&&digest.test(d.fingerprint));
      demand(d.device==='cpu'&&d.precision==='fp32'||d.device==='cuda'&&d.precision==='fp16');
      v.device=d.device;
      v.imported=choice(d.source,['local','imported-unverified'])==='imported-unverified';
      v.precision=d.precision;
      v.abstractMetric=v.bodyMetric=null;
    }
    return v;
  }
  const rawReading=(w,r)=>validScore({raw:r.rawChannels,margin:r.raw,clipped:w.state==='clipped'},w.engine);
  function checkRef(w,v,s){
    const ref=reference(w.raw,v.kind,w.engine,s.budget,s.domain==='physics'?w.role:null);
    demand(ref&&same(ref,v,['engine','kind','raw','threshold','centile','above','budget','role','n','base','roleCutoff']),
      '报告中的阈值、百分位或判定与这版 Paper Lens 不一致。请使用配套版本。');
    demand((w.state==='above')===ref.above);
    return ref;
  }
  function readWindow(r,s,i,last,len){
    demand(r&&typeof r==='object');
    const w=copy(r,groupKeys);
    demand(w.id===i&&integer(w.start,last)&&integer(w.end,w.start+1)&&w.end<=len);
    for(const key of ['line','column','words'])demand(integer(w[key],1));
    for(const key of ['section','firstSentence','lastSentence','firstParagraph','lastParagraph'])demand(integer(w[key]));
    demand(w.lastSentence>=w.firstSentence&&w.lastParagraph>=w.firstParagraph);
    choice(w.kind,kinds);
    choice(w.role,roles);
    w.state=choice(r.state,states);
    if(w.state==='unsupported-language'){
      demand(r.raw==null&&r.engine==null&&r.reference==null);
      return w;
    }
    w.engine=choice(r.engine,methods);
    demand(Number.isFinite(r.raw));
    w.raw=r.raw;
    if(s.engine==='quick'){
      demand(!['desklib','luca'].includes(w.engine)&&w.state!=='clipped');
    }else{
      demand(w.engine===s.engine&&rawReading(w,r));
      w.channels=r.rawChannels.slice();
    }
    if(w.state==='no-reference'||w.state==='clipped'){
      demand(r.reference==null);
      return w;
    }
    demand(!s.rawOnly&&r.reference&&w.kind!=='caption');
    const abstract=w.kind==='abstract';
    demand(abstract?(w.words>=80&&w.words<=360):w.words>=45);
    const interval=abstract?'abstract':w.words<90?'short':'body';
    demand(r.reference.kind===interval);
    const expected=s.engine!=='quick'?s.engine:abstract?s.abstractMetric:
      interval==='short'||s.bodyMetric==='cross'&&w.words!==120?'contrast':s.bodyMetric;
    demand(w.engine===expected);
    w.approximate=!abstract&&w.words!==(interval==='short'?60:120);
    w.ref=checkRef(w,r.reference,s);
    return w;
  }
  function batch(record,rows,s){
    demand(record&&record.method==='same-input-single-window/1'&&s.engine!=='quick'&&
      same(record,s,['engine','device','precision'])&&record.revision===adapters[s.engine].revision&&Array.isArray(record.rows));
    const assessed=rows.filter(x=>x.state!=='unsupported-language');
    demand(assessed.length===record.rows.length&&record.windows===assessed.length);
    const counts={added:0,lost:0,same:0,clipped:0,withoutReference:0,rawChanged:0,centileChanged:0};
    for(const [i,w] of assessed.entries()){
      const b=record.rows[i];
      demand(b&&same(b,w,['id','start','end','line','column'])&&b.threshold===(w.ref?.threshold??null));
      const {grouped:g,single:t}=b;
      demand(g&&t&&g.raw===w.raw&&g.clipped===(w.state==='clipped')&&Array.isArray(g.channels)&&
        g.channels.length===w.channels.length&&w.channels.every((x,j)=>x===g.channels[j]));
      demand(g.above===(w.ref?.above??null)&&g.centile===(w.ref?.centile??null));
      demand(validScore({raw:t.channels,margin:t.raw,clipped:t.clipped},s.engine)&&Number.isFinite(b.change)&&b.change===t.raw-g.raw);
      const alt=t.clipped||!w.ref?null:reference(t.raw,w.ref.kind,s.engine,s.budget,w.ref.role);
      demand((alt?.above??null)===t.above&&(alt?.centile??null)===t.centile);
      const state=g.clipped||t.clipped?'clipped':!w.ref?'no-reference':
        g.above===t.above?'same':t.above?'added':'lost';
      demand(state===b.state);
      counts[state==='no-reference'?'withoutReference':state]++;
      if(b.change!==0)counts.rawChanged++;
      if(alt&&alt.centile!==g.centile)counts.centileChanged++;
      w.repeat={state,raw:t.raw,centile:t.centile,change:b.change,flipped:state==='added'||state==='lost'};
    }
    demand(same(counts,record,Object.keys(counts))&&record.compared===counts.added+counts.lost+counts.same&&
      record.unsupported===rows.length-assessed.length);
    return counts;
  }
  function read(r){
    demand(r?.schema==='paper-lens-review/2'&&['2.0.0','2.1.0'].includes(r.version),
      '请选择 Paper Lens 2.0 或 2.1 的「Save JSON」报告。窗口输入、评分文件和纯文本不能在这里打开。');
    const hash=r.inputs?.sha256?.draft,len=r.inputs?.characters;
    demand(typeof hash==='string'&&digest.test(hash)&&integer(len)&&len<=10000000);
    const settings=readSettings(r.settings),t=r.research?.summary,list=r.research?.windows;
    demand(t&&integer(t.total)&&t.total<=len&&Array.isArray(list)&&list.length<=20000);
    let previous=0,checked=0,assessed=0,alertWords=0,above=0,compared=0,words=0;
    const rows=list.map((x,i)=>{
      const w=readWindow(x,settings,i,previous,len);
      previous=w.end;
      words+=w.words;
      if(!['clipped','unsupported-language'].includes(w.state))assessed+=w.words;
      if(w.ref){
        checked+=w.words;compared++;
        if(w.ref.above){above++;alertWords+=w.words;}
      }
      return w;
    });
    const counts={assessed,checked,alertWords,compared,above,skipped:t.total-assessed};
    demand(words<=t.total&&same(counts,t,Object.keys(counts)));
    const coverage=checked?100*alertWords/checked:null;
    demand(coverage===t.coverage);
    const repeat=Object.hasOwn(r.research,'batchReview')?batch(r.research.batchReview,rows,settings):null;
    return {version:r.version,hash,len,settings,rows,total:t.total,...counts,coverage,repeat};
  }
  function category(a,b){
    if(!a.ref||b&&!b.ref)return 'missing';
    if(!b)return a.ref.above?'a':'none';
    if(a.ref.above)return b.ref.above?'both':'a';
    return b.ref.above?'b':'none';
  }
  function combine(a,b=null){
    if(b){
      demand(a.hash===b.hash&&a.len===b.len,'两份报告的正文指纹不同。请对同一份原文分别导出两份报告。');
      demand(a.version===b.version,'两份报告的 Paper Lens 版本不同，请用同一版本重新检测。');
      demand(a.total===b.total&&same(a.settings,b.settings,['profile','tex'])&&a.rows.length===b.rows.length&&
        a.rows.every((w,i)=>same(w,b.rows[i],groupKeys)),
        '两份报告的段落、窗口或章节设置不同。请保持格式、入口和选区一致后重新导出。');
    }
    const counts=Object.fromEntries(axes.map(k=>[k,{windows:0,words:0}]));
    let shared=0,windows=0,unstable=0;
    const rows=a.rows.map((left,i)=>{
      const right=b?.rows[i],key=category(left,right);
      counts[key].windows++;
      counts[key].words+=left.words;
      if(key!=='missing'){shared+=left.words;windows++;}
      const flipped=Boolean(left.repeat?.flipped||right?.repeat?.flipped);
      if(flipped)unstable++;
      return {left,right,key,flipped};
    });
    return {rows,a,b,counts,shared,windows,unstable};
  }
  async function matchSource(a,source){
    demand(typeof source==='string'&&source.length===a.len,'原文长度不符。请使用生成报告时打开的文件或原选区。');
    demand(globalThis.crypto?.subtle,'当前浏览器无法核对本地文件指纹。');
    const b=new Uint8Array(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(source)));
    const hash=Array.from(b,v=>v.toString(16).padStart(2,'0')).join('');
    demand(hash===a.hash,'原文与报告的指纹不同。未显示任何原文。');
    let cursor=0,offset=0,line=1;
    for(const w of a.rows){
      while(cursor<w.start){if(source[cursor]==='\n'){line++;offset=cursor+1;}cursor++;}
      demand(w.line===line&&w.column===w.start-offset+1,'报告的行、列与原文不符。');
    }
    return true;
  }
  function csv(rows){
    // Only predefined tokens and finite numeric fields can reach the download.
    const values=r=>[r?.engine,r?.state,r?.raw,r?.ref?.threshold,r?.ref?.centile,r?.repeat?.raw,r?.repeat?.state];
    const side=x=>['engine','state','raw','threshold','centile','single','single_state'].map(y=>x+'_'+y);
    const lines=[['window_id','line','column','start_utf16','end_utf16','section_id','kind','words','result',...side('a'),...side('b')]];
    for(const {left:w,right,key} of rows)
      lines.push([w.id,w.line,w.column,w.start,w.end,w.section,w.kind,w.words,key,...values(w),...values(right)]);
    return lines.map(row=>row.join(',')).join('\r\n')+'\r\n';
  }
  return {read,combine,matchSource,csv,InputError};
})();
if(typeof module==='object')module.exports=Comparisons;
