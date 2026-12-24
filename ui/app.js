'use strict';

const {review, style, model, abstractRange} = require('../lib/review');
const {metrics, protect} = require('../lib/prose');
const $ = id => document.getElementById(id);
const draft=$('draft'), mirror=$('mirror'), ref=$('reference'), scroller=$('scroller');
const host = typeof acquireVsCodeApi === 'function' ? acquireVsCodeApi() : null;
const sample = 'In order to test whether correlated noise limits a quantum sensor, we measured the phase of two spins in the same magnetic field. We varied the distance between the spins from 2 to 20 micrometres and kept the interrogation time fixed at 40 microseconds.\n\nWe performed an analysis of 600 trials at each separation. At 2 micrometres, the variance of the phase difference was 0.018 radians squared. At 20 micrometres, it rose to 0.071 radians squared. When we applied independent fields to the two spins, the variance changed by less than 3% over the same range.\n\nThese results highlight the importance of spatial correlations in the design of quantum sensors. Our method offers a significant improvement over conventional measurements and paves the way for applications in imaging.';
const categories = {clarity:'Concision',evidence:'Evidence',flow:'Flow'};
const icon = name => '<svg class="icon small" aria-hidden="true"><use href="#i-'+name+'"/></svg>';
function el(tag, cls, text) {
  const n = document.createElement(tag);
  if (cls) n.className=cls;
  if (text!=null) n.textContent=text;
  return n;
}
function button(label, cls, action) {
  const b=el('button',cls,label);
  b.onclick=action;
  return b;
}
const spacer = () => el('span','spacer');
const plural = (n,word) => n.toLocaleString('en-US')+' '+word+(n===1?'':'s');
let current, notes=[], active=-1, hidden=[], page='detector';
let format='auto', filename='', baseline='', history=[], future=[], typing=null;
let timer, notice, stale=false, previous='', selected=null, inputBefore=null;
let savedText = '';
let project=null,hostSection=null,exampleProfile=false;
$('profile').addEventListener('change',()=>{exampleProfile=false;});
function sourceMap(){return project&&!stale&&draft.value===project.snapshot?project.map:null;}
let computing=false,documentId=0;
const detector=require('detector').create({$,el,button,spacer,plural,draft,mirror,scroller,host,sync,show,markUp,
  localOnly:()=>!!(project||hostSection)});
const science=require('workbench').create({$,el,button,spacer,draft,mirror,host,sync,show,toast,refresh,markUp,
  activePage:()=>page,sourceReady:()=>!stale&&draft.value===savedText,sourceMap});
const jobs=require('compute').scheduler(accept,message=>{
  computing=false;
  $('computing').textContent=message;
  $('computing').hidden=false;
  $('scroller').hidden=true;
  toast(message);
});
function toast(message) {
  clearTimeout(notice);
  $('toast').textContent=message;
  $('toast').hidden=false;
  notice=setTimeout(()=>$('toast').hidden=true,3600);
}
function capture() {
  return {text:draft.value, start:draft.selectionStart,end:draft.selectionEnd,
    scroll:draft.scrollTop,hidden:hidden.slice(),format,filename,baseline,documentId,project,
    profile:$('profile').value,exampleProfile,rawOnly:$('rawOnly').checked&&!$('rawOnly').disabled};
}
function push(state) {
  history.push(state);
  if (history.length>80) history.shift();
  future=[];
  typing=null;
}
function load(state) {
  if(state.documentId!==documentId){
    documentId=state.documentId;
    science.reset(state.profile,state.rawOnly);
    detector.reset();
    jobs.clear();
  }else if(draft.value!==state.text)science.discard();
  exampleProfile=!!state.exampleProfile;
  filename=state.filename;
  format=state.format;
  baseline=state.baseline;
  project=state.project||null;
  hidden=state.hidden;
  $('filename').textContent=filename;
  previous=draft.value=state.text;
  draft.setSelectionRange(state.start,state.end);
  draft.scrollTop=state.scroll;
  active=-1; selected=null; typing=null; inputBefore=null;
  refresh();
}
function openText(text,name,lang='auto',map=null,profile=null) {
  if (current||draft.value) push(capture());
  const normal=text.replace(/\r\n?/g,'\n');
  const example=!host&&name==='Example abstract'&&normal===sample;
  load({text:normal,start:0,end:0,scroll:0,hidden:[],format:lang,filename:name,baseline:normal,documentId:documentId+1,
    project:map?{map,snapshot:normal}:null,profile:example?'abstract':profile,exampleProfile:example});
  show('detector');
  if(!normal) draft.focus();
}
function undo(redo=false) {
  const from=redo?future:history, to=redo?history:future;
  if (!from.length) return;
  to.push(capture());
  load(from.pop());
  draft.focus({preventScroll:true});
}
function moveDismissed(before,after) {
  if(!hidden.length) return;
  let i=0, j=0;
  while(i<Math.min(before.length,after.length) && before[i]===after[i]) i++;
  while(j<Math.min(before.length,after.length)-i && before[before.length-1-j]===after[after.length-1-j]) j++;
  const delta = after.length-before.length;
  hidden=hidden.filter(h=>h.end<=i || h.start>=before.length-j).map(h=>
    h.end<=i ? h : {...h,start:h.start+delta,end:h.end+delta});
}
function sync() {
  mirror.scrollTop=draft.scrollTop;
  mirror.scrollLeft=draft.scrollLeft;
}
function markUp() {
  if(computing){mirror.replaceChildren();return;}
  if(science.paint())return;
  if(page==='detector')return detector.paint();
  mirror.replaceChildren();
  if (!$('highlights').checked) return;
  const t=draft.value;
  let pos=0;
  const frag=document.createDocumentFragment();
  for (const [i,n] of notes.entries()) {
    frag.append(t.slice(pos,n.start),el('mark',n.kind+(i===active?' current':''),n.quote));
    pos=n.end;
  }
  frag.append(t.slice(pos)+(t.endsWith('\n')?' ':''));
  mirror.append(frag);
  sync();
}
function reveal(i, focus) {
  const note=notes[i];
  if(!note) return;
  const tag=mirror.querySelector('mark.current');
  if (tag) {
    const y=tag.getBoundingClientRect().top-mirror.getBoundingClientRect().top;
    if (y<10 || y>draft.clientHeight-65) draft.scrollTop+=y-draft.clientHeight*.32;
    sync();
  }
  if(focus) {
    draft.focus({preventScroll:true});
    draft.setSelectionRange(note.start,note.end);
  }
}
function pick(i, fromEditor=false) {
  active=i;
  markUp();
  renderNotes();
  const open=$('notes').querySelector('.open');
  if (open) {
    const box=open.getBoundingClientRect(), frame=scroller.getBoundingClientRect();
    if (box.bottom>frame.bottom-12 || box.top<frame.top) scroller.scrollTop+=box.top-frame.top-14;
    if(!fromEditor) open.querySelector('button').focus({preventScroll:true});
  }
  if (!fromEditor) reveal(i,false);
}
function change(n) {
  if (draft.value!==previous || draft.value.slice(n.start,n.end)!==n.quote || n.fix==null) {refresh();return;}
  push(capture());
  const scroll=draft.scrollTop;
  draft.setRangeText(n.fix,n.start,n.end,'end');
  draft.scrollTop=scroll;
  moveDismissed(previous,draft.value);
  previous=draft.value;
  science.discard();
  selected=null;
  refresh();
  reveal(active,false);
  toast('Edit applied. Use Undo to restore the wording.');
}
function dismiss(n) {
  hidden.push(n);
  refresh();
}
function renderNotes() {
  const box=$('notes');
  box.replaceChildren();
  $('badge').textContent=notes.length;
  $('restore').hidden=!hidden.length;
  if (!notes.length) {
    box.append(el('p','',current.m.n?'No more suggestions from these checks. Read through the claims, units and limitations before sharing.':'Write or paste a passage to start reviewing.'));
    return;
  }
  const first=Math.max(0,active-35),limit=Math.min(first+120,notes.length);
  if(first)box.append(button('Earlier suggestions','link',()=>pick(first-1)));
  for (let i=first;i<limit;i++) {
    const n=notes[i];
    const isOpen=active===i;
    const entry=el('article','note '+n.kind+(isOpen?' open':''));
    const head=button(null,'note-head',()=>pick(active===i?-1:i));
    head.setAttribute('aria-expanded',String(isOpen));
    const tag=el('span','row',categories[n.kind]);
    tag.append(spacer());tag.insertAdjacentHTML('beforeend',icon('down'));
    head.append(tag,el('strong','',n.title));
    entry.append(head);
    if (isOpen) {
      const detail=el('div','note-body');
      const quote=el('div','changes');
      quote.append(el(n.fix?'del':'q','',n.quote));
      if(n.fix){
        quote.insertAdjacentHTML('beforeend',icon('next'));
        quote.append(el('ins','',n.fix));
      }
      const actions=el('div','row actions');
      const go=n.fix ? button('Apply edit','primary',()=>change(n)) :
        button('Select phrase','primary',()=>reveal(i,true));
      actions.append(go,button('Dismiss','subtle',()=>dismiss(n)));
      detail.append(quote,el('p','',n.reason),actions);
      entry.append(detail);
    }
    box.append(entry);
  }
  if(limit<notes.length)box.append(button('More suggestions · '+(notes.length-limit),'link',()=>pick(limit)));
}
function comparison(data,target,details) {
  target.replaceChildren();
  const row=el('div','row');
  row.append(el('h3','',selected?'Selection · RAID index':'RAID archive index'),spacer());
  if (!details) {
    const more=button('Details','',()=>show('model'));
    more.insertAdjacentHTML('beforeend',icon('next'));
    row.append(more);
  }
  target.append(row);
  if(!data.benchmark) {
    target.append(el('p','','For a comparison, write or select 90–250 words from an English abstract. The editing checks work at any length.'));
    return;
  }
  const x=data.benchmark.index;
  const block=el('div','index-row'), number=el('span','big',String(Math.round(x)));
  number.append(el('small','',' / 100'));
  const scale=el('div','spacer'), track=el('div','track'), pin=el('span','pin');
  pin.style.left=x+'%';track.append(pin);
  const labels=el('div','labels');
  labels.append(el('span','','Below cutoff'),el('span','','Above cutoff'));
  scale.append(track,labels);block.append(number,scale);
  target.append(block);
  target.append(el('p','', (selected?plural(data.m.n,'word')+' selected. ':'')+'A rank against archived Grammarly scores for abstracts. It does not measure authorship.'));
}
function benchmark() {
  const data=selected||current;
  comparison(data,$('summary'),false);
  const box=$('model-view');
  if(page!=='model')return;
  box.replaceChildren(el('h2','','The archive comparison'));
  const overview=el('div','overview');
  comparison(data,overview,true);
  box.append(overview);
  box.append(el('p','','Higher ranks mean more resemblance to abstracts above the RAID cutoff. The index weights the two groups equally. It is neither an AI percentage nor a live Grammarly score.'));
  if(data.benchmark) {
    box.append(el('h3','','Largest influences on this rank'),el('p','fine','These patterns moved the local model up or down. They can occur in excellent writing.'));
    for(const e of data.benchmark.effects) {
      const r=el('div','row impact');
      r.append(el('span','',e.name),spacer(),el('b','',e.value>0?'↑ Higher':'↓ Lower'));box.append(r);
    }
  }
  const v=model.validation;
  box.append(el('h3','','How often the groups overlap'));
  const hist=el('div','hist');
  hist.setAttribute('role','img');
  hist.setAttribute('aria-label','Ranks for held-out abstracts, grouped in intervals of ten and normalized within each group.');
  for(let j=0;j<10;j++){
    const bin=el('div','bin');
    if(data.benchmark && Math.min(9,Math.floor(data.benchmark.index/10))===j)bin.classList.add('active');
    const scores=[v.bins[0][j]/v.below, v.bins[1][j]/v.above];
    for (const [i,value] of scores.entries()) {
      const bar=el('i',i?'hi':'lo');bar.style.height=(value*450)+'%';bin.append(bar);
    }
    bin.title='Rank '+(j*10)+'–'+((j+1)*10)+' · Below '+(scores[0]*100).toFixed(1)+'% · Above '+(scores[1]*100).toFixed(1)+'%';
    hist.append(bin);
  }
  const labels=el('div','labels');labels.append(el('span','','0'),el('span','','50'),el('span','','100'));
  const legend=el('div','legend');legend.append(el('i','lo'),'Below cutoff',el('i','hi'),'Above cutoff');
  box.append(hist,labels,legend,
    el('p','fine','Bars show each group’s share in each interval. At rank 50, '+v.below_scoring_50_or_more+' of '+v.below+' below-cutoff abstracts ranked high and '+v.above_scoring_under_50+' of '+v.above.toLocaleString('en-US')+' above-cutoff abstracts ranked low.'),
    el('h3','','What was tested'),
    el('p','fine','The model uses 48 prose features, excludes layout and learns from the public February 2026 Grammarly submission to RAID. The target is RAID’s 1% false-positive setting for abstracts. The five-fold test used estimated topic groups and achieved a ranking AUC of '+v.auc.toFixed(3)+'. This is an internal check on the archive. Performance on new papers is unknown.'));
}
function renderStyle() {
  const stat=metrics(protect(ref.value).text);
  const mine=style(current.m), other=style(stat);
  $('refwords').textContent=stat.n?plural(stat.n,'reference word'):'Reference stays on this device';
  $('clearRef').hidden=!ref.value;
  const table=el('table');
  const header=el('tr');
  for(const h of ['Measure','Draft','Reference']) header.append(el('th','',h));
  table.append(header);
  for(const key of Object.keys(mine)) {
    const tr=el('tr');
    for(const s of [key,current.m.n?mine[key]:'—',stat.n?other[key]:'—'])tr.append(el('td','',s));
    table.append(tr);
  }
  $('comparison').replaceChildren(table);
  if(stat.n && current.m.n) {
    const box=$('comparison');
    const starts=m=>[...new Set(m.lines.filter(s=>/^we\s/i.test(s.text)).map(s=>s.words.slice(0,2).join(' ')))].slice(0,4);
    const their=starts(stat), ours=starts(current.m);
    if(their.length || ours.length) {
      box.append(el('h3','','How you introduce an action'));
      for(const [label,items] of [['Draft',ours],['Reference',their]]) {
        const line=el('p','fine');
        line.append(el('strong','',label+'  ·  '),items.length?items.map(w=>'“'+w+'”').join(', '):'No sentences open with “We”.');
        box.append(line);
      }
    }
    if(stat.lines.length>=3 && current.m.lines.length>=3) {
      const i=current.m.lengths.indexOf(Math.max(...current.m.lengths));
      const j=stat.lengths.indexOf(Math.max(...stat.lengths));
      const link=button('Find the longest draft sentence','link',()=>{
        const {lines}=require('../lib/prose').metrics(protect(draft.value,format).text);
        const matches=[...protect(draft.value,format).text.matchAll(/\S+/g)];
        const first=lines[i].start, last=lines[i].end;
        let at=0, a, b;
        for(const m of matches){
          const stop=at+m[0].length;
          if(a==null && stop>first)a=m.index;
          if(stop>=last){b=m.index+m[0].length;break;}
          at=stop+1;
        }
        if(a==null||b==null)return;
        draft.focus();
        draft.setSelectionRange(a,b);
        const range=document.createRange();
        const walker=document.createTreeWalker(mirror,NodeFilter.SHOW_TEXT);
        for(let node; (node=walker.nextNode()); ) {
          if(a<node.length) {
            range.setStart(node,a);range.collapse(true);
            draft.scrollTop+=range.getBoundingClientRect().top-mirror.getBoundingClientRect().top-draft.clientHeight*.25;
            sync();break;
          }
          a-=node.length;
        }
      });
      box.append(el('h3','','Sentence length'),
        el('p','fine','The longest sentence in the draft has '+current.m.lengths[i]+' words. The longest in the reference has '+stat.lengths[j]+'.'),link);
    }
  }
}
function calculating(){
  computing=true;
  $('computing').textContent='Reading the updated manuscript…';
  $('computing').hidden=false;
  $('scroller').hidden=true;
  $('counts').textContent='Updating…';
  $('undo').disabled=!history.length;
  $('redo').disabled=!future.length;
  $('send').disabled=stale||draft.value===savedText;
  mirror.replaceChildren();
}
function refresh() {
  clearTimeout(timer);
  $('filePosition').hidden=!project;
  $('filePosition').title='';
  $('filePosition').textContent=sourceMap()?project.map.files.length+' files':project?'Detached draft':'';
  previous=draft.value;
  const options=science.options();
  if(previous.length+options.prior.length>=4500||options.data.some(d=>d.points.length>1000))calculating();
  jobs.compute(previous,format,options);
}
function accept(result){
  computing=false;
  $('computing').hidden=true;
  $('scroller').hidden=false;
  current=result.editorial;
  notes=current.notes.filter(n=>!hidden.some(h=>n.start===h.start && n.quote===h.quote));
  active=notes.length ? Math.max(0, Math.min(active,notes.length-1)) : -1;
  $('counts').textContent=plural(result.doc.words,'word')+'  ·  '+plural(result.doc.sentences.length,'sentence');
  $('undo').disabled=!history.length;
  $('redo').disabled=!future.length;
  $('send').disabled=stale || previous===savedText;
  detector.update(previous,format,result.legacy);
  science.apply(result);
  markUp();
  benchmark();
  renderNotes();
  if(page==='style')renderStyle();
}
function show(view) {
  page=view;
  for (const b of document.querySelectorAll('[data-view]')) {
    $(b.dataset.view+'-view').hidden=b.dataset.view!==page;
    b.setAttribute('aria-pressed',String(b.dataset.view===page));
  }
  if(computing||!current)return;
  science.pageChanged();
  if(view==='style') renderStyle();
  if(view==='model') benchmark();
  detector.update(draft.value,format);
  markUp();
  scroller.scrollTop=0;
}
function checkSelection(event) {
  if(!current||computing||page==='science')return;
  if(page==='detector'&&science.inspecting()){
    if(event?.type==='click'&&draft.selectionStart===draft.selectionEnd)science.locate(draft.selectionStart);
    return;
  }
  const a=draft.selectionStart,b=draft.selectionEnd;
  if(a===b) {
    if(selected){selected=null;benchmark();}
    if(page==='detector'){detector.locate(a);return;}
    const i=notes.findIndex(n=>a>=n.start && a<n.end);
    if(i>=0 && $('highlights').checked) {
      if(page!=='review')show('review');
      pick(i,true);
    }
  } else {
    selected=null;
    if(b-a>=model.min&&b-a<15000) {
      const part=review(draft.value.slice(a,b),format);
      if(part.benchmark) selected=part;
    }
    benchmark();
  }
}

// A burst of adjacent keystrokes can share an undo step. Never let a
// selection replacement or paste absorb another draft or the next edit.
function rememberInput(e,prior,newDocument){
  if(prior.text===draft.value)return;
  const now=performance.now(),type=e.inputType;
  const single=type==='insertText'&&e.data&&e.data.length<=2&&[...e.data].length===1;
  const deletion=(type==='deleteContentBackward'||type==='deleteContentForward')&&
    prior.text.length-draft.value.length===1;
  const groups=!newDocument&&inputBefore&&prior.start===prior.end&&
    draft.selectionStart===draft.selectionEnd&&(single||deletion);
  if(!groups||typing?.type!==type||prior.start!==typing.end||now-typing.time>750)push(prior);
  typing=groups?{type,time:now,end:draft.selectionEnd}:null;
}
draft.addEventListener('beforeinput',e=>{
  if(['historyUndo','historyRedo'].includes(e.inputType)){
    e.preventDefault();undo(e.inputType==='historyRedo');return;
  }
  inputBefore=capture();
});
draft.addEventListener('input',e=>{
  // Some tools emit one event per line after committing the full value.
  // Keep the existing scan and history when no characters changed.
  if(previous===draft.value){inputBefore=null;return;}
  const prior=inputBefore||{...capture(),text:previous};
  // A replacement of the built-in example is a new draft. Do not silently
  // score an unlabelled paste against the example's abstract reference.
  const replaced=exampleProfile&&(!draft.value||prior.start===0&&prior.end===previous.length&&!draft.value.includes(sample));
  rememberInput(e,prior,replaced);
  if(replaced){
    exampleProfile=false;
    documentId++;
    $('filename').textContent=filename='Untitled draft';
    baseline='';
    $('profile').value='auto';
    hidden=[];
  }
  inputBefore=null;
  moveDismissed(previous,draft.value);
  previous=draft.value;
  selected=null;
  jobs.invalidate();
  science.discard();
  if(previous.length>4500) {
    clearTimeout(timer);
    calculating();
    timer=setTimeout(refresh,210);
  } else refresh();
});
draft.addEventListener('scroll',sync);
draft.addEventListener('click',checkSelection);
draft.addEventListener('select',checkSelection);
draft.addEventListener('keyup',e=>{if(e.key.startsWith('Arrow'))checkSelection();});
document.addEventListener('keydown',e=>{
  if(e.key==='Escape') menu(false);
  if((e.target!==draft&&e.target.matches('textarea,input'))||document.querySelector('dialog[open]')||!(e.ctrlKey||e.metaKey)||e.altKey)return;
  const key=e.key.toLowerCase();
  if(key==='z'||key==='y') {e.preventDefault();undo(e.shiftKey||key==='y');}
  if(key==='s'&&!host){e.preventDefault();download();}
});
$('undo').onclick=()=>undo();
$('redo').onclick=()=>undo(true);
$('restore').onclick=()=>{hidden=[];refresh();};
$('highlights').onchange=markUp;
$('clearRef').onclick=()=>{ref.value='';renderStyle();};
ref.oninput=renderStyle;
for (const b of document.querySelectorAll('[data-view]')) b.onclick=()=>show(b.dataset.view);
$('help').onclick=()=>$('guide').showModal();
$('close').onclick=()=>$('guide').close();
$('guide').onclick=e=>{if(e.target===$('guide') && e.offsetX<0)$('guide').close();};
$('copy').onclick=async()=>{
  if(host) {host.postMessage({action:'copy',text:draft.value});return;}
  try{await navigator.clipboard.writeText(draft.value);toast('Copied draft');}
  catch{
    draft.focus();draft.select();
    toast(document.execCommand('copy')?'Copied draft':'Press Ctrl+C to copy your selection.');
  }
};
function menu(visible) {
  $('fileMenu').hidden=!visible;
  $('fileButton').setAttribute('aria-expanded',String(visible));
}
$('fileButton').onclick=()=>menu($('fileMenu').hidden);
document.addEventListener('click',e=>{if(!e.target.closest('#fileButton'))menu(false);});
$('start').onclick=$('new').onclick=()=>openText('','Untitled draft');
$('example').onclick=()=>openText(sample,'Example abstract');
$('study').onclick=()=>{openText(require('fiction'),'Example manuscript.md');show('science');};
$('load').onclick=()=>$('file').click();
$('loadProject').onclick=()=>$('projectFiles').click();
$('projectFiles').onchange=async()=>{
  const files=Array.from($('projectFiles').files);
  $('projectFiles').value='';
  if(!files.length)return;
  if(files.length>120||files.reduce((s,f)=>s+f.size,0)>2000000)return toast('Choose up to 120 LaTeX files totalling at most 2 MB.');
  const before=draft.value;
  try{
    const {assemble,stamp}=require('../lib/project');
    const supplied=await Promise.all(files.map(async f=>({name:f.name,text:new TextDecoder('utf-8',{fatal:true}).decode(await f.arrayBuffer())})));
    const joined=assemble(supplied,null,{flat:true});
    const map=await stamp(joined,require('../lib/audit').fingerprint);
    if(before!==draft.value)return toast('The draft changed while loading. Select the files again.');
    openText(joined.text,'Combined '+map.root,'latex',map);
    show('science');
    toast(map.files.length+' files combined. Saving makes one new file.'+(map.ignored?' '+map.ignored+' unreferenced files ignored.':''));
  }catch(error){toast(error.message||'Could not read this LaTeX project.');}
};
$('file').onchange=async()=>{
  const file=$('file').files[0];
  if(!file)return;
  $('file').value='';
  if(file.size>2000000){toast('Open a text excerpt smaller than 2 MB.');return;}
  try {
    const content=await file.text();
    if(content.includes('\0')) throw Error();
    openText(content,file.name,/\.(?:tex|ltx)$/i.test(file.name)?'latex':'auto');
    toast('Full file loaded. The original is unchanged.');
  } catch{toast('Please choose a UTF-8 text, Markdown or LaTeX file.');}
};
function download() {
  const a=el('a');
  const name=filename.match(/^(.*)\.(tex|md|markdown|txt|ltx)$/i);
  a.download=name?name[1]+'-revised.'+name[2]:'draft.txt';
  a.href=URL.createObjectURL(new Blob([draft.value],{type:'text/plain;charset=utf-8'}));
  a.click(); setTimeout(()=>URL.revokeObjectURL(a.href),1000);
  baseline=draft.value;
}
$('save').onclick=download;
if (host) {
  $('files').hidden=$('start').hidden=true;
  $('source').hidden=$('send').hidden=false;
  $('retention').textContent='Apply to VS Code replaces the reviewed passage in the editor. You can undo the change there. Save the document in VS Code when ready. Copy any unfinished work before closing the panel.';
  $('send').onclick=()=>{
    if(stale||project)return;
    $('send').disabled=true;
    host.postMessage({action:'apply',text:draft.value,original:savedText});
  };
  window.addEventListener('message',e=>{
    const msg=e.data;
    if(msg?.action==='localResult'||msg?.action==='localError'){science.message(msg);return;}
    if(msg.action?.startsWith('check')||msg.action==='imageReport'){detector.message(msg);return;}
    if(msg.action==='open'){
      detector.enableImages(!!msg.ocr);
      $('source').textContent=msg.name;
      savedText=msg.text.replace(/\r\n?/g,'\n');
      hostSection=['abstract','introduction','results','discussion'].includes(msg.section)?msg.section:null;
      $('sectionOnly').hidden=!hostSection;
      openText(savedText,msg.name,msg.format,msg.project,hostSection);
      if(hostSection){
        $('retention').textContent='Apply to VS Code replaces only this section body. The original heading stays in the editor. Use Undo in VS Code to reverse a change.';
      }
      if(msg.project){
        $('send').hidden=$('checkOnline').hidden=true;
        $('retention').textContent='The joined draft stays separate. Use Show in editor to edit an original, then reopen the project. Local draft changes detach the source map until undone.';
        toast('Combined project. Edit the original files in VS Code. Copy any changes you make here.');
      }
      if(['review','science'].includes(msg.view))show(msg.view);
      host.postMessage({action:'loaded',length:draft.value.length,profile:$('profile').value});
    }
    if(msg.action==='applied'){
      savedText=msg.text;
      $('send').disabled=draft.value===savedText;
      toast('Applied in VS Code. Save the document when ready.');
    }
    if(msg.action==='copied')toast('Copied draft');
    if(msg.action==='stale'){
      science.message(msg);
      stale=true;$('send').disabled=true;$('send').textContent='Source changed';
      if(project){$('filePosition').textContent='Reopen project';$('filePosition').title='';}
      toast('Source changed. Copy this draft or reopen the review before applying.');
    }
    if(msg.action==='failed') {
      $('send').disabled=stale || draft.value===savedText;
      toast('Edit could not be applied. Copy the revision to keep it.');
    }
  });
  host.postMessage({action:'ready'});
} else {
  window.addEventListener('beforeunload',e=>{
    if(draft.value!==baseline && draft.value){e.preventDefault();e.returnValue=true;}
  });
  openText(sample,'Example abstract');
}
