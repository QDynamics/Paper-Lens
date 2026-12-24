'use strict';

const {local,remote,calibration,explain,painted,batches}=require('../lib/detect');
const {imported,parse}=require('../lib/report');
const labels={clear:'Unflagged',weak:'Weak',moderate:'Moderate',strong:'Strong',flagged:'Flagged'};
const percent=n=>n>0&&n<.5?'<1%':n>99.5&&n<100?'>99%':Math.round(n)+'%';
function create({$,el,button,spacer,plural,draft,mirror,scroller,host,sync,show,markUp,localOnly=()=>false}) {
  let source,lang,estimate,official,report,focus,filter='',analysis,task=null,seq=0;
  const summary=$('detectorSummary'),nav=$('navigator'),list=$('passageList');
  const online=$('checkOnline'),cancel=$('cancelCheck'),status=$('onlineStatus');
  const dialog=$('reportDialog'),input=$('reportInput'),file=$('reportFile'),info=$('reportStatus');
  let archive=false;
  const switcher=$('archiveView');
  switcher.onclick=()=>{
    archive=!archive;
    show('detector');
  };
  let ocr=false,reading=0,savedReport='',prior='';
  const visible=()=>!$('detector-view').hidden;
  const group=()=>filter?report.flagged.filter(c=>c.level===filter):report.flagged;
  function say(msg='') {
    status.hidden=!msg;status.textContent=msg;
  }
  function busy() {
    online.hidden=!host || !!task || localOnly();
    cancel.hidden=!task;
    online.disabled=!source?.trim()||source.trim().split(/\s+/).length<30;
    online.textContent=(official?.kind==='grammarly'?'Recheck':'Check')+' with Grammarly · requires MCP';
    $('importReport').hidden=$('webDetector').hidden=!!task;
    $('webInstructions').hidden=!!task || !!official;
    $('disconnect').hidden=!host;
    $('mode').textContent=task?'Grammarly check':official && report===official && visible()?(official.kind==='import'?'Imported report':'Grammarly result'):'On device';
  }
  function reset(r){
    report=r;filter='';focus=r.flagged[0];analysis=null;
  }
  function update(text,format,prepared){
    if(source!==text || lang!==format) {
      const last=focus?.start;
      const hadLive=!!official;
      if(savedReport)prior=savedReport;
      source=text;lang=format;official=null;savedReport='';
      estimate=prepared||local(text,format);
      reset(estimate);
      if(last!=null && estimate.flagged.length) focus=estimate.flagged.reduce((best,p)=>Math.abs(p.start-last)<Math.abs(best.start-last)?p:best);
      if(!task)say(hadLive?'The draft changed. The previous Grammarly result was cleared.':'');
    }else if(prepared&&prepared.withheld!==estimate?.withheld){
      const localVisible=report===estimate;
      estimate=prepared;
      if(localVisible)reset(estimate);
    }
    if(visible())render();
    busy();
  }
  function paint(){
    mirror.replaceChildren();
    if(!report || source!==draft.value || !$('highlights').checked)return;
    const frag=document.createDocumentFragment();
    let pos=0,first=true;
    for(const r of painted(report,focus,analysis?.emphasis)) {
      const node=el('mark','signal '+r.level+(r.selected?' selected':'')+(r.deep?' deep':''),source.slice(r.start,r.end));
      if(r.selected && first){node.classList.add('anchor');first=false;}
      frag.append(source.slice(pos,r.start),node);
      pos=r.end;
    }
    frag.append(source.slice(pos)+(source.endsWith('\n')?' ':''));
    mirror.append(frag);sync();
  }
  function jump(select=false) {
    if(!focus||source!==draft.value)return;
    if(!$('highlights').checked){$('highlights').checked=true;paint();}
    const tag=mirror.querySelector('mark.anchor');
    if(tag){
      draft.scrollTop+=tag.getBoundingClientRect().top-mirror.getBoundingClientRect().top-draft.clientHeight*.19;
      sync();
    }
    if(select){
      draft.focus({preventScroll:true});draft.setSelectionRange(focus.start,focus.end);
    }
  }
  function choose(chunk,go=true){
    focus=chunk;render();paint();
    const row=list.querySelector('.inspect');
    if(row){
      const r=row.getBoundingClientRect(),s=scroller.getBoundingClientRect();
      if(r.top<s.top||r.bottom>s.bottom)scroller.scrollTop+=r.top-s.top-54;
    }
    if(go)jump();
  }
  function locate(offset) {
    if(!report||!$('highlights').checked)return;
    const p=report.flagged.find(c=>c.start<=offset&&offset<c.end);
    if(p){if(p.level!==filter)filter='';choose(p,false);}
  }
  function use(r){reset(r);render();markUp();scroller.scrollTop=0;}
  function enableImages(enabled){
    ocr=enabled && !!host;
    if(!ocr)return;
    file.accept='.png,.jpeg,.jpg,.txt,image/png,image/jpeg,text/plain';
    $('chooseReport').textContent='Open screenshot or text';
    $('reportGuide').textContent='Paste a screenshot of the English AI Detector sidebar with Ctrl+V, or paste its text. Include the percentage and the cards you want to find. Windows reads the image locally.';
  }
  function prompt(message,error=false){
    info.textContent=message;
    info.className=error?'error strong':'';
    $('useReport').disabled=!!reading||error||!input.value.trim();
    $('chooseReport').disabled=$('clearReport').disabled=input.readOnly=!!reading;
  }
  function preview(){
    if(!input.value.trim())return prompt('');
    try{
      const data=parse(input.value);
      prompt((data.score==null?'No percentage':data.score+'%')+' · '+plural(data.cards.length,'preview'));
    }catch(e){prompt(e.message,true);}
  }
  function append(text){
    const original=input.value.trim();
    if(original){
      // Keep only one summary when adding screenshots of subsequent cards.
      let head,extra;
      try{head=parse(original);extra=parse(text);}catch{prompt('Clear the current entry before opening another report.',true);return;}
      if(['score','n'].some(k=>head[k]!=null&&extra[k]!=null&&head[k]!==extra[k])||
        ['weak','moderate','strong'].some(k=>head.counts[k]!=null&&extra.counts[k]!=null&&head.counts[k]!==extra.counts[k])){
        prompt('The two summaries differ. Clear this entry to start a new report.',true);return;
      }
      const seen=new Set(head.cards.map(c=>c.quote));
      const add=extra.cards.filter(c=>!seen.has(c.quote)).map(c=>labels[c.level]+' | '+c.quote);
      if(head.score==null && extra.score!=null)add.unshift('Possible AI text detected '+extra.score+'%');
      if(head.n==null && extra.n!=null)add.unshift(extra.n+' passages'+['strong','moderate','weak'].filter(k=>extra.counts[k]!=null).map(k=>', '+extra.counts[k]+' '+k).join(''));
      input.value=[original,...add].join('\n');
    }else input.value=text;
    preview();
  }
  async function read(f){
    if(reading || !f)return;
    if(f.type==='text/plain'||/\.txt$/i.test(f.name)){
      if(f.size>500000)return prompt('Choose a smaller text file.',true);
      try{append(await f.text());}catch{prompt('Could not read this file.',true);}
      return;
    }
    if(!ocr||f.size>12*1024*1024)return prompt('Choose a PNG or JPEG no larger than 12 MB.',true);
    const id=reading=++seq;
    prompt('Reading the image on this device…');
    const reader=new FileReader();
    reader.onload=()=>{if(id===reading)host.postMessage({action:'readImage',id,data:reader.result.split(',')[1]});};
    reader.onerror=()=>{reading=0;prompt('Unable to read this screenshot.',true);};
    reader.readAsDataURL(f);
  }
  $('importReport').onclick=()=>{input.value=savedReport;preview();dialog.showModal();input.focus();};
  $('closeReport').onclick=()=>dialog.close();
  dialog.onclose=()=>{reading=0;input.value='';};
  $('chooseReport').onclick=()=>file.click();
  file.onchange=()=>{read(file.files[0]);file.value='';};
  $('clearReport').onclick=()=>{input.value='';preview();input.focus();};
  dialog.onpaste=e=>{
    const image=Array.from(e.clipboardData?.files||[]).find(f=>f.type.startsWith('image/'));
    if(image){e.preventDefault();if(ocr)read(image);else prompt('Screenshot import is available in VS Code on Windows. Paste text here.',true);}
  };
  input.oninput=preview;
  $('useReport').onclick=()=>{
    try{
      if(source!==draft.value)update(draft.value,lang);
      official=imported(source,input.value);savedReport=input.value;prior='';
      dialog.close();say('');use(official);jump();
    }catch(e){prompt(e.message,true);}
  };
  function render() {
    if(!report)return;
    const real=report.kind==='grammarly';
    const web=report.kind==='import';
    if(report.withheld)archive=false;
    const primary=!real&&!web&&!archive;
    $('researchPanel').hidden=!primary;
    switcher.hidden=real||web||!!report.withheld;
    const ranked=Number.isFinite(report.meanRank);
    switcher.textContent=archive?'← Back to research scan':(ranked?'Archive rank '+report.meanRank.toFixed(1)+' · ':'')+'Open legacy highlighter';
    switcher.title=archive?'Return to the selected reference and detector.':ranked?
      'Separate 1.1 comparison, weighted by word count. Mean margin '+report.meanMargin.toFixed(3)+'. The active detector can use a different reference.':
      'Separate 1.1 comparison, weighted by word count.';
    switcher.setAttribute('aria-pressed',String(archive));
    nav.hidden=list.hidden=$('method').hidden=primary;
    summary.hidden=primary&&!official&&!prior&&!report.withheld;
    const all=report.flagged,showing=group();
    analysis=!primary&&focus?explain(report,focus):null;
    summary.replaceChildren();nav.replaceChildren();list.replaceChildren();
    busy();
    const top=el('div','row');
    top.append(el('span','reportLabel',report.prior?'Earlier report · Reference':web?'Grammarly · Imported':real?'Grammarly · Official connector':primary?'Local research scan · Experimental':'Archive highlighter · Experimental'),spacer());
    if(official)top.append(button(report===official?'View local':official.prior?'Prior previews':official.kind==='import'?'View import':'View Grammarly','link',()=>use(report===official?estimate:official)));
    else if(prior)top.append(button('Find prior previews','link',()=>{
      const old=imported(source,prior);
      official={...old,prior:true,score:null,reported:null,counts:{}};
      use(official);say('');jump();
    }));
    summary.append(top);
    if(report.withheld){
      summary.append(el('p','fine','Archive highlights are off for '+(report.withheld==='proof'?'documents containing marked proofs.':'raw-score review.')+' Use Inspect windows for individual scores.'));
      return;
    }
    if(primary)return;
    const number=el('div','row result');
    const value=real ? report.score.toFixed(1).replace(/\.0$/,'') : report.score==null?'—':web?report.score+'%':percent(report.score);
    number.append(el('strong','',value),el('span','',web?(report.score==null?'No score imported':'possible AI text'):real?(report.scores.length===1?'AI score / 100':'Combined score / 100'):'of prose flagged locally'));
    if(!report.prior)summary.append(number);
    else summary.append(el('p','fine','These previews come from an earlier draft. Run a new scan for a current score.'));
    const split=el('div','split');
    const legend=el('div','levels');
    for(const level of real?['clear','flagged']:['clear','weak','moderate','strong']) {
      const set=report.chunks.filter(c=>c.level===level);
      const n=web?0:set.reduce((s,c)=>s+c.n,0),pct=100*n/(report.total||1);
      if(n){
        const piece=el('span',level);
        piece.style.width=pct+'%';
        piece.title=labels[level]+' · '+plural(n,'word')+' · '+percent(pct);
        split.append(piece);
      }
      if(level==='clear')continue;
      const b=button('','level '+level,()=>{
        filter=filter===level?'':level;
        const next=group()[0];focus=next;render();paint();jump();
      });
      b.append(el('i'),el('span','',labels[level]),el('b','',String(web?(report.counts[level]??'–'):set.length)));
      b.setAttribute('aria-pressed',String(filter===level));
      b.title=web?'Show '+plural(set.length,'matched preview'):'Show '+labels[level].toLowerCase()+' passages';
      b.disabled=!set.length||real;
      if(!real)legend.append(b);
    }
    if(web){
      if(report.score!=null){
        for(const [kind,pct] of [['clear',100-report.score],['flagged',report.score]]){
          if(!pct)continue;
          const bar=el('span',kind);bar.style.width=pct+'%';bar.title=labels[kind]+' · '+pct+'%';
          split.append(bar);
        }
        summary.append(split);
      }
      if(report.reported!=null){
        const breakdown=Object.values(report.counts).every(x=>x!=null)&&report.reported>0;
        if(breakdown)summary.append(legend);
        summary.append(el('p','fine',plural(report.reported,'passage')+' in the imported report.'));
      }
      summary.append(el('p','fine',all.length+' of '+plural(report.previews,'preview')+' located in this draft. Highlights cover only matched text. Verify the revision before editing.'));
    } else if(report.score!=null){
      summary.append(split);
      if(!real)summary.append(legend);
      const copy=real?
        plural(all.length,'passage')+' flagged in '+plural(report.scores.length,'request')+'. The bar shows word coverage in returned passages.':
        report.marked.toLocaleString()+' of '+plural(report.total,'word')+' in flagged passages. Local results can differ sharply from Grammarly and cannot establish authorship.';
      summary.append(el('p','fine',copy));
      if(real && report.scores.length>1)summary.append(el('p','fine','Part scores  ·  '+report.scores.join('  /  ')+'  ·  Combined by character count.'));
    } else {
      summary.append(el('p','fine','Add at least 30 English prose words to scan. Equations and recognized markup are excluded locally.'));
    }
    const index=showing.indexOf(focus);
    const title=el('div','row sectionline');
    title.append(el('h2','',filter?labels[filter]+' passages':web?'Matched previews':'Passages to review'),spacer());
    if(showing.length){
      const step=(sign)=>choose(showing[(index+sign+showing.length)%showing.length]);
      for(const [n,label,txt] of [[-1,'Previous passage','‹'],[1,'Next passage','›']]){
        const b=button(txt,'step',()=>step(n));b.title=label;b.setAttribute('aria-label',label);b.disabled=showing.length<2;
        if(n>0)title.append(el('span','step-count',(index+1)+' of '+showing.length));
        title.append(b);
      }
    }
    nav.append(title);
    if(!all.length)list.append(el('p','empty',web?'No unique previews matched. Add visible cards from the same revision to locate passages.':report.score==null?'Highlights will appear here when there is enough prose.':'No passages flagged by this scan. This result cannot establish who wrote the text.'));
    if(focus){
      const box=el('article','inspect '+focus.level);
      const label=el('div','row');
      const left=el('strong','',real?'Grammarly flag':labels[focus.level]+(web?' AI patterns':' local signal'));
      const right=web?(focus.partial?'Partial match':'Preview'):real?(focus.raw==null?'Part '+focus.part:'Raw score '+Number(focus.raw.toFixed(3))):'Rank '+focus.index.toFixed(1);
      label.append(left,spacer(),el('span','raw',right));
      const quote=el('blockquote','',focus.excerpt+(focus.excerpt.length===175?'…':''));
      const btn=button('','passage-button',()=>jump());btn.append(label,quote);
      box.append(btn);
      if(real)box.append(el('p','fine','Grammarly flagged this span in part '+focus.part+'. Its connector returns a binary flag and a raw value. Strength labels in the web editor may differ.'));
      if(analysis){
        if(analysis.effects.length)box.append(el('p','effects','Largest upward influences include '+analysis.effects.map(x=>x.toLowerCase()).join(', ')+'.'));
        if(analysis.emphasis)box.append(el('p','fine','Without the darker sentence, the local rank drops '+analysis.emphasis.drop.toFixed(1)+' points.'));
        box.append(el('p','cue',analysis.cues[0]));
      }
      const tools=el('div','row');
      tools.append(button('Go to passage','primary',()=>jump()),button('Select text','subtle',()=>jump(true)));
      box.append(tools);list.append(box);
      const limit=Math.min(showing.length-1,5);
      for(let j=1;j<=limit;j++){
        const part=showing[(index+j)%showing.length];
        const b=button('','peek '+part.level,()=>choose(part));
        b.append(el('span','',labels[part.level]),el('span','',part.excerpt));list.append(b);
      }
    }
    $('explainScore').textContent=web?'This is a snapshot of the report you imported. Check OCR digits and labels against the original. Matching ignores case, spaces and punctuation. It cannot recover missing passages or prove that this draft is the same revision.':real?'This score comes from Grammarly’s check_ai_generated tool. A multi-part result is the character-weighted average of the returned scores. Text without a flag can still be AI-assisted.':
      'A local model compares 30–89 word passages to the public RAID archive. Weak, moderate and strong start at ranks '+calibration.levels.map(x=>x.toFixed(1)).join(', ')+'. These are local thresholds. A score is never proof of authorship.';
    $('sourceNote').textContent=localOnly()?'Direct online checks are off in this view. Imported reports stay on this device.':host?'Grammarly is optional. Checking sends the text after confirmation. Editing clears a previous remote result. The Style reference stays local.':'This HTML file works offline. Use Paper Lens in VS Code for the optional official Grammarly check.';
  }
  $('webDetector').onclick=()=>{
    if(host)host.postMessage({action:'openDetector'});
    else window.open('https://www.grammarly.com/ai-detector','_blank','noopener,noreferrer');
  };
  online.onclick=()=>{
    if(task||!host||localOnly())return;
    const text=draft.value;
    task={id:++seq,text};
    busy();
    say('Confirm '+plural(batches(text).length,'request')+' in VS Code.');
    host.postMessage({action:'check',id:task.id,text});
  };
  cancel.onclick=()=>{if(host&&task){host.postMessage({action:'cancelCheck'});say('Cancelling…');}};
  $('disconnect').onclick=()=>host?.postMessage({action:'disconnect'});
  function message(msg){
    if(msg.action==='imageReport'){
      if(!reading || msg.id!==reading)return;
      reading=0;
      if(msg.error)prompt(msg.error,true);
      else append(msg.text);
      return;
    }
    if(!task || task.id!==msg.id)return;
    if(msg.action==='checkStatus')return say(msg.message);
    const snapshot=task.text;task=null;busy();
    if(msg.action==='checkFailed')return say(msg.message);
    if(snapshot!==draft.value || snapshot!==source)return say('The draft changed while scanning. Run a new check for this revision.');
    try{
      official=remote(snapshot,msg.results);savedReport='';prior='';say('');use(official);show('detector');
    }catch{say('The returned report could not be aligned with this draft.');}
  }
  return {paint,locate,update,message,enableImages,reset(){archive=false;source=undefined;official=null;focus=null;savedReport=prior='';}};
}
module.exports={create};
