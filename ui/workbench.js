'use strict';

const {mountReview}=require('flow-panel');
const {summarize,engines,panels}=require('../lib/signals');
const {layout,inspect:scan,empirical}=require('../lib/abstract-scan');
const {inputDigests,createReport}=require('../lib/audit');
const {textReview}=require('../lib/text-review');
const {coverageNote}=require('../lib/coverage-note');
const {grouped}=require('../lib/aggregate');
const {locality}=require('../lib/locality');
const {targetsView}=require('../lib/quarters');
const {noteComparison}=require('../lib/note-comparison');
const {compareSubject}=require('../lib/subject-comparison');
const {paragraphView}=require('../lib/paragraph-scan');
const {inspectThree}=require('../lib/triple');
const {versionView}=require('../lib/version-comparison');
const {stability}=require('../lib/stability');
const versionTransfer=require('../lib/version-transfer');
const readingReference=require('./reading-reference.json');
const figureReadingStudy=require('./references/figure-reading.json');
const {sources}=require('../lib/project');
const {parseData}=require('../lib/datasets');
const {plot}=require('plot');
const {openReader}=require('reader');
const {sequencePanel}=require('sequence');
const {lengthGuide,pairNumbers}=require('length-guide');
const {compact}=require('../lib/structure');
const {context}=require('../lib/context');
const {omissions,omit}=require('../lib/omissions');
const {prepareLocal,localPayload,readLocal,measured}=require('../lib/local-sentences');
const displayN=n=>Number.isFinite(n)?Number(n.toFixed(3)).toString():'–';
const pct=n=>!Number.isFinite(n)?'–':n>0&&n<.5?'<1%':n>99.5&&n<100?'>99%':Math.round(n)+'%';
const labels={conflict:'Possible conflict',supported:'Supported',insufficient:'Insufficient',review:'Review'};
const short=(s,n=135)=>{const clean=compact(s);return clean.length>n?clean.slice(0,n-1)+'…':clean;};

function create({$,el,button,spacer,draft,mirror,host,sync,show,toast,refresh,markUp,activePage,sourceReady,sourceMap}){
  let snapshot=null,source='',prior='',data=[],image=null,mode='evidence',filter='',section=-1;
  let anchor=null,sequence=0,task=null,extra=null,blocks=[],index=0,readId=0,revision=0;
  let statusMessage='',paused=false,fullChanges=false;
  let targetMap=null,targetIndex=-1;
  let threeStart=0;
  let paragraphId=-1;
  let rawPreference=false;
  let flagged=[],alertSection=-1,alertPage=0,alertOpen=false;
  const alertBatch=5;
  const state=$('scienceResults'),detail=$('windowView'),overview=$('scanOverview');
  const dialog=$('dataDialog'),localDialog=$('localDialog');
  const row=(...children)=>{const r=el('div','row');r.append(...children);return r;};
  const para=(target,text,cls='fine')=>target.append(el('p',cls,text));
  const sourceText=r=>source.slice(r.start,r.end);
  const words=n=>n.toLocaleString('en-US')+' word'+(n===1?'':'s');
  const snippet=(r,len)=>short(sourceText(r),len);
  const option=(name,value)=>{const x=el('option','',name);x.value=value;return x;};
  function quantity(label,value,hint=''){
    const box=el('div','measure');
    box.append(el('strong','',value),el('span','',label));
    if(hint)box.title=hint;
    return box;
  }
  function goto(range){
    if(!range||!snapshot||source!==draft.value)return;
    if(range.external!=null){openData(range.external,range.point);return;}
    if(!Number.isInteger(range.start)||!Number.isInteger(range.end)||range.end<=range.start||range.end>source.length)return;
    anchor=range;
    $('highlights').checked=true;
    paint();
    draft.focus({preventScroll:true});
    draft.setSelectionRange(range.start,range.end);
    const tag=mirror.querySelector('.sourceTarget');
    if(tag){
      draft.scrollTop+=tag.getBoundingClientRect().top-mirror.getBoundingClientRect().top-draft.clientHeight*.24;
      sync();
    }
    const map=sourceMap();
    const parts=sources(map,range.start,range.end);
    if(map){
      const first=parts[0];
      const position=first?map.files[first.file].name+' · L'+first.line+' · '+first.column+(parts.length>1?' +'+(parts.length-1):''):'Between files';
      $('filePosition').textContent=position;
      $('filePosition').title=parts.map(x=>map.files[x.file].name+' · line '+x.line+' column '+x.column).join('\n');
    }
    if(host)$('goSource').hidden=!sourceReady()||!!map&&!parts.length;
  }
  function paint(){
    if(!snapshot||source!==draft.value)return false;
    const science=activePage()==='science';
    const note=!!anchor?.formatTarget||!!anchor?.noteTarget&&$('withNotes').checked;
    const finer=detail.hidden&&targetMap?.state==='experimental'&&$('withTargets').checked;
    if(!science&&(activePage()!=='detector'||$('researchPanel').hidden))return false;
    mirror.replaceChildren();
    if(!$('highlights').checked)return true;
    let spans=[];
    if(science&&mode==='versions'){
      if($('oldText').value!==prior)return true;
      const parts=fullChanges?(snapshot.affected?.items||[]):(snapshot.revisions?.events||[]).flatMap(e=>e.changes);
      spans=parts.map(r=>({...r,style:'revision'}));
    }
    else if(science&&['argument','evidence'].includes(mode)){
      spans=snapshot.checks.findings.filter(f=>f.channel===mode&&f.status!=='supported'&&(!filter||filter===f.status)&&(section<0||f.section===section))
        .map(f=>({...f.anchor,style:f.status}));
    }else if(!science&&finer&&!note){
      spans=targetMap.targets.filter(t=>t.above).map(t=>({start:t.start,end:t.end,style:'review'}));
    }else if(!science&&!note){
      const active=detail.hidden?null:blocks[index];
      spans=blocks.filter(b=>b.check?.above||b===active).map(b=>({...b,style:b.check?.above?'review':'supported'}));
    }
    if(anchor){
      spans=spans.filter(s=>s.end<=anchor.start||s.start>=anchor.end);
      spans.push({...anchor,style:'sourceTarget'});
    }
    spans.sort((a,b)=>a.start-b.start||a.end-b.end);
    const frag=document.createDocumentFragment();
    let at=0;
    for(const s of spans){
      if(at>s.start)continue;
      frag.append(source.slice(at,s.start),el('mark','labMark '+s.style,sourceText(s)));
      at=s.end;
    }
    frag.append(source.slice(at)+(source.endsWith('\n')?' ':''));
    mirror.append(frag);
    sync();
    return true;
  }
  function status(text){
    statusMessage=text;
    $('localStatus').textContent=$('deepStatus').textContent=text;
    $('localStatus').hidden=!text;
    $('stopDeep').hidden=!task;
    $('localEngine').disabled=$('withParagraphs').disabled=$('withFlow').disabled=$('withSentenceScores').disabled=!!task;
    paragraphControl();
    $('runDeep').disabled=!!task||paused||!blocks.some(b=>b.eligible)||!snapshot;
    $('exportWindows').disabled=!snapshot||!blocks.some(b=>b.eligible);
    $('clearScores').hidden=!extra;
  }
  function cancel(){
    if(task&&host)host.postMessage({action:'cancelLocal',id:task.id});
    task=null;
  }
  function discard(preserveNotice=false){
    const invalidated=!!(task||extra);
    cancel();
    $('readerCheck')?.close();
    if($('reviewExport').open)$('reviewExport').close();
    if(invalidated)status('Draft changed. Check the new revision for fresh local scores.');
    else if(!preserveNotice)status('');
    extra=null;
    paragraphId=-1;
    $('paragraphView').hidden=true;
    clearThree(true);
    targetMap=null;targetIndex=-1;
    anchor=null;
    revision++;
    $('goSource').hidden=true;
  }
  function reset(profile=null,raw=false){
    cancel();
    $('readerCheck')?.close();
    paused=false;
    revision++;
    readId++;
    snapshot=null;
    flagged=[];alertSection=-1;alertPage=0;alertOpen=false;
    source='';
    prior='';
    fullChanges=false;
    data=[];
    image=null;
    extra=anchor=null;
    blocks=[];
    mode='evidence';
    filter='';section=-1;index=0;
    $('oldText').value=$('seriesInput').value=$('imageLabel').value='';
    $('withVersions').checked=false;
    $('profile').value=profile||'auto';
    rawPreference=raw;
    $('rawOnly').disabled=$('profile').value==='figure-summary';
    $('rawOnly').checked=raw||$('rawOnly').disabled;
    $('subject').value='off';
    $('withNotes').checked=false;
    $('withContext').checked=false;
    $('withParagraphs').checked=false;paragraphId=-1;
    $('withSentenceScores').checked=false;
    $('withTargets').checked=false;targetMap=null;targetIndex=-1;
    clearThree(true);
    $('goSource').hidden=detail.hidden=true;
    $('imagePreview').replaceChildren();
    $('dataPreview').replaceChildren();
    $('dataStatus').textContent='';
    status('');
  }
  function options(){
    return {profile:$('profile').value,budget:$('budget').value,domain:$('domain').value,targets:$('withTargets').checked,rawOnly:$('rawOnly').checked,prior,data,versionCheck:$('withVersions').checked};
  }
  function apply(result){
    if(source!==draft.value){
      discard(true);
      alertSection=-1;alertPage=0;alertOpen=false;
    }
    snapshot=result;
    source=draft.value;
    anchor=null;
    $('goSource').hidden=true;
    if(section>=result.doc.sections.length)section=-1;
    if(mode!=='versions'&&mode!=='outline'&&filter&&!result.checks.findings.some(f=>f.channel===mode&&f.status===filter))filter='';
    $('issueCount').textContent=result.checks.findings.filter(f=>f.status==='conflict').length;
    $('issueCount').hidden=$('issueCount').textContent==='0';
    renderOverview();
    if(activePage()==='science')renderScience();
  }

  function settings(){
    return {budget:$('budget').value,domain:$('domain').value,abstractMetric:$('abstractMetric').value,bodyMetric:$('bodyMetric').value,rawOnly:$('rawOnly').checked,neighborhood:$('withContext').checked,noteComparison:$('withNotes').checked,subject:$('subject').value,
      versionCheck:$('withVersions').checked,three:threeStart,paragraphs:!!extra?.paragraphs,paragraphSources:snapshot?.paragraphSources};
  }
  function renderOverview(){
    if(!snapshot)return;
    $('profileNote').hidden=$('profile').value!=='auto'||!snapshot.doc.words||!!snapshot.doc.headings.length||
      !snapshot.doc.paragraphs.some(p=>p.kind==='body');
    const hasAbstract=snapshot.blocks.some(b=>b.ref==='abstract');
    $('versionControl').hidden=$('rawOnly').checked||$('domain').value!=='physics';
    $('contextControl').hidden=!hasAbstract||$('rawOnly').checked;
    $('metricControl').hidden=!hasAbstract||!!extra;
    $('bodyControl').hidden=!!extra||!snapshot.blocks.some(b=>b.ref==='body');
    $('targetControl').hidden=$('rawOnly').checked||!snapshot.blocks.some(b=>b.ref==='body'&&!b.unmatched)&&!$('withTargets').checked;
    $('bodyLimit').hidden=$('bodyControl').hidden||$('bodyMetric').value==='contrast';
    if(!$('bodyLimit').hidden&&$('bodyMetric').value==='cross'){
      const n=snapshot.blocks.filter(b=>b.ref==='body'&&b.n===120).length;
      $('bodyLimit').textContent='Experimental · '+n+' exact 120-word '+(n===1?'window uses':'windows use')+' revision wording. Other body lengths keep Body contrast. In a Physics 5% test, it missed 40 of 40 introductions drafted from research notes.';
    }else if(!$('bodyLimit').hidden){
      const {budget,domain}=settings();
      const {alerts:k,n,fraction:rate}=empirical('introduction120','edits',budget,domain);
      $('bodyLimit').textContent='Experimental · 90–149 words only. This setting flagged '+k+' of '+n+' earlier quantum-topic introduction openings ('+(rate*100).toFixed(1)+'%). Mixed writing can go undetected.';
    }
    if(!hasAbstract)$('withContext').checked=false;
    blocks=scan(snapshot.blocks,extra,settings());
    const nearby=locality(blocks,$('budget').value);
    const sum=summarize(blocks,snapshot.doc.words);
    index=Math.min(Math.max(index,0),Math.max(0,blocks.length-1));
    overview.replaceChildren();
    const metrics=el('div','metrics');
    metrics.append(quantity('Flag coverage',pct(sum.coverage),sum.checked?
        sum.alertWords+' of '+sum.checked+' compared words in flagged windows. This does not estimate who wrote the text.':
        'No comparable words. Flag coverage is unavailable.'),
      quantity('Analyzed',pct(sum.share),sum.assessed+' of '+sum.total+' prose words in complete research windows.'),
      quantity('Above cutoff',sum.checked?sum.above+'/'+sum.compared:'–','Research windows above the selected reference cutoff. '+sum.alertWords+' of '+sum.checked+' compared words.'));
    overview.append(metrics);
    const band=el('div','window-band'+(blocks.length>32?' dense':''));
    band.setAttribute('role','group');
    band.setAttribute('aria-label','Research windows in reading order. Width follows word count, including windows without a cutoff.');
    const stride=Math.max(1,Math.ceil(blocks.length/100));
    for(let j=0;j<blocks.length;j+=stride){
      const group=blocks.slice(j,j+stride);
      const selectedBlock=group.find(b=>b.check?.above)||group[0];
      // Limit keyboard stops, never pool the colors of neighboring windows.
      const mark=button('','bandPart',event=>{
        const id=event.target.dataset.window;
        inspect(id===undefined?selectedBlock.id:Number(id));
      });
      const wordCount=group.reduce((sum,x)=>sum+x.n,0);
      mark.style.flexGrow=String(wordCount);
      for(const b of group){
        const piece=el('span',b.check?(b.check.above?'isAbove':'assessed'):'uncalibrated');
        piece.dataset.window=b.id;
        piece.style.flexGrow=String(b.n);
        piece.title=(snapshot.doc.sections[b.section]?.title||'')+' · '+words(b.n)+' · '+
          (b.check?(b.check.above?'Above cutoff':'At or below cutoff')+' · Reference rank '+b.check.centile:'No matched reference');
        mark.append(piece);
      }
      mark.title=group.length===1?mark.firstChild.title:
        'Windows '+(j+1)+'–'+(j+group.length)+' · '+words(wordCount)+' · '+group.filter(b=>b.check?.above).length+' flagged';
      mark.setAttribute('aria-label','Inspect window '+(selectedBlock.id+1)+'. '+mark.title);
      band.append(mark);
    }
    if(blocks.length)overview.append(band);
    const link=button('Science ↗','link',()=>show('science'));
    const tag=extra?engines[extra.engine]+' · '+extra.device.toUpperCase():'Offline statistics';
    const exportButton=button('Report','link',openReport);
    exportButton.id='exportReview';
    exportButton.title='Preview a private checklist or save a text or JSON report';
    exportButton.disabled=!!task||!source.trim();
    overview.append(row(el('span','fine',tag+' · '+sum.checked+'/'+sum.total+' words compared'),spacer(),exportButton,link));
    mountReview({overview,blocks,options:settings(),snapshot,extra,el,button,para,goto,inspect,sourceText});
    if(extra?.comparisons){
      const n=Object.values(extra.comparisons).reduce((sum,x)=>sum+x.evaluated,0);
      para(overview,n?n+' sentence '+(n===1?'change':'changes')+' checked locally. Open Sentence & wording in a window.':
        'No complete sentence met the requirements for comparison. Open Sentence & wording for details.','fine');
    }
    renderFlagged();
    if(snapshot.warnings?.length){
      const n=snapshot.warnings.length;
      const warning=el('div','formatNotice');
      para(warning,n+' possible TeX '+(n===1?'percentage':'percentages')+' read as comments. A bare % after a number hides the rest of that line. For a percentage, type \\%. Keep intentional comments as they are.','caution');
      let next=0;
      const jump=button('Inspect % · 1 of '+n,'link',()=>{
        goto({...snapshot.warnings[next],formatTarget:true});
        next=(next+1)%n;
        jump.textContent='Inspect % · '+(next+1)+' of '+n;
      });
      warning.append(jump);
      overview.append(warning);
    }
    if(snapshot.standalone)para(overview,'Standalone figure summary · raw scores only. Published expert summaries often exceed ordinary body cutoffs. Scientific checks remain available.','caution rawWarning');
    else if($('rawOnly').checked)para(overview,'Raw scores only. PDF extraction and proofs can change detector scores substantially. Comparisons and archive alerts are off. Science checks remain available.','caution rawWarning');
    else if(blocks.some(b=>b.unmatched==='proof'))para(overview,'Windows that overlap an explicit proof have no prose cutoff. Archive highlights are off for this draft.','caution rawWarning');
    else if(extra?.engine==='luca')para(overview,'Copied from a PDF? Turn on raw scores. In a format test with the same cutoff, 711 of 3,692 extracted originals triggered alerts, versus 146 LaTeX originals.','caution');
    const guide=lengthGuide(blocks,settings());
    if(guide?.n===sum.total)showLength(overview,guide);
    if(!sum.assessed)para(overview,'Add 30 or more words of English prose in one section. Shorter text remains available for evidence checks.');
    else if(sum.checked===0)para(overview,'No matched cohort for these lengths or roles. Raw signals only.');
    else{
      const messages=[];
      messages.push('Flagged windows cover '+sum.alertWords.toLocaleString('en-US')+' of '+sum.checked.toLocaleString('en-US')+' compared words.');
      if($('domain').value==='physics')messages.push(sum.guarded?sum.guarded+' of '+sum.compared+' windows use a physics reference.':'No matching physics role. General cutoffs apply.');
      if(sum.transferred)messages.push(words(sum.transferred)+' use nearby reference lengths.');
      if(sum.skipped)messages.push(words(sum.skipped)+' unassessed.');
      if(blocks.some(b=>b.phrasing&&b.ref==='abstract'))messages.push('Phrasing is experimental. Edited and original abstracts can overlap.');
      if(blocks.some(b=>b.role?.startsWith('figure')))messages.push('For an independent figure description, choose Standalone figure summary above.');
      messages.push('Scores cannot establish authorship.');
      para(overview,messages.join(' '));
      exposure();
      if(snapshot.doc.sections.length>1||sum.compared>1)bySection();
    }
    if(nearby)adjacent(nearby);
    renderParagraphs();
    renderSubject(hasAbstract);
    renderNoteComparison();
    renderTargets();
    renderThree();
    $('openWindows').disabled=!blocks.length;
    if(!blocks.length)detail.hidden=true;
    $('openWindows').textContent=detail.hidden?'Inspect windows':targetMap?.targets.length?'Show targets':'Close windows';
    if($('withContext').checked){
      const matches=blocks.filter(b=>b.neighborhood);
      const hits=matches.filter(b=>b.neighborhood.count);
      const focus=hits[0]||matches[0];
      if(focus)overview.append(button('Abstract contexts · '+hits.length+' of '+matches.filter(b=>b.neighborhood.complete).length+' above · inspect','link',()=>inspect(focus.id)));
    }
    $('openLocal').textContent=task?'Checking…':extra?'Detector options':'Local detector';
    status(statusMessage);
    if(!detail.hidden)renderWindow();
  }
  function showLength(target,g){
    const ref=g.type==='reference';
    const title={
      'abstract-start':'Abstract comparison starts at 80 words',
      'abstract-end':'Abstract comparison ends at 360 words',
      'body-start':'Body comparison starts at 45 words',
      reference:g.changed?'Same text, different flag':'The reference changes at 90 words',
      split:'The window splits at 150 words',
      rebalance:'A single word can move a window boundary'
    }[g.type];
    const note={
      'abstract-start':'Below 80 words, the abstract has no comparison. A first flag at 80 words covers the whole abstract. It cannot single out the added word.',
      'abstract-end':'From 361 words, the abstract splits into windows with no whole-abstract cutoff. An empty comparison does not clear a previous flag.',
      'body-start':'Below 45 words, this passage has no comparison. The first reading applies to the whole passage.',
      reference:'An 89-word window uses 60-word references. A 90-word window uses 120-word references. An edit can change both the text and the comparison.',
      split:'149 words stay together. At 150, two 75-word windows use the shorter reference. Compare the same span before interpreting a change.',
      rebalance:'178 words split into 89 + 89. At 179 the split is 90 + 89. At 180 it becomes 120 + 60. Shared words can move between windows and references.'
    }[g.type];
    const part=g.prefix?'Final '+g.tail+' words of '+g.n:g.n+' words';
    const menu=el('details','lengthGuide'+(g.changed?' sensitive':''));
    menu.dataset.kind=g.type;
    menu.append(el('summary','',part+' · '+title));
    para(menu,note);
    if(ref&&g.rows){
      para(menu,'Same '+g.tail+' words under each reference. '+(g.engine==='contrast'?
        'Body contrast recalculates the score for each reference.':'The local detector score stays fixed. Only the cutoff changes.'));
      for(const r of g.rows){
        const [raw,cut]=pairNumbers(r.raw,r.cutoff);
        const line=el('div','refLine');
        const left=el('div','');
        left.append(el('strong','',(r.active?'In use':'Trial')+' · '+r.length+'-word reference'),
          el('span','',raw+(r.above?' > ':' ≤ ')+cut+' cutoff'));
        line.append(left,el('span','',r.above?'Above':'At or below'));
        menu.append(line);
      }
      para(menu,'Only the reference in use affects flags, coverage and exported reports.');
    }else if(ref)para(menu,'Use the default Body contrast or a local detector to compare both references on this text.');
    menu.open=!!g.changed;
    target.append(menu);
  }
  function paragraphControl(){
    const available=$('localEngine').value==='desklib'&&!$('rawOnly').checked;
    $('paragraphControl').hidden=!available;
    if(!available)return;
    const n=(snapshot?.paragraphSources||[]).filter(x=>!x.skip).length;
    $('paragraphHint').textContent=n+' eligible body '+(n===1?'paragraph':'paragraphs')+' · 90–360 words. Adds whole passages and isolated windows on the next run. Separate cutoffs vary with length mix. Primary highlights stay unchanged.';
  }
  function renderParagraphs(){
    const view=$('paragraphView');
    view.replaceChildren();view.hidden=true;
    if(!extra?.paragraphs||!snapshot)return;
    const result=paragraphView(layout(snapshot.blocks,$('withContext').checked,snapshot.paragraphSources),extra,settings());
    const {rows,evaluated,offered,alerts,history,skipped}=result;
    view.hidden=false;
    view.append(row(el('strong','','Whole paragraphs'),spacer(),el('span','fine','Desklib · '+(result.budget==='p05'?'5%':'1%')+' target')));
    const h1=words(result.words)+' of '+result.totalWords.toLocaleString('en-US')+' body words compared.';
    para(view,evaluated+' of '+offered+' body paragraphs compared · '+alerts+' above the whole cutoff. '+h1);
    const reasons={length:'outside 90–360 words',language:'language',proof:'proof',clipped:'truncated',scope:'out of scope'};
    if(offered!==evaluated)para(view,'Skipped · '+Object.keys(skipped).map(k=>skipped[k]+' '+reasons[k]).join(' · '));
    if(!offered){para(view,'No body paragraphs. Abstracts and captions use different comparisons.');return;}
    const picks=el('select','paraChoice');
    picks.setAttribute('aria-label','Paragraph to compare');
    for(const x of rows){
      const mark=x.skip?reasons[x.skip]:x.full.above?'whole above':x.peak.above?'peak only':'below or equal';
      picks.append(option('P'+(x.id+1)+' · '+x.kind+' · '+x.words+' w · '+mark,String(x.id)));
    }
    const first=rows.find(x=>x.id===paragraphId)||rows.find(x=>x.full?.above)||rows.find(x=>x.peak?.above)||rows.find(x=>!x.skip)||rows[0];
    const card=el('div','paraCard');
    const nav=button('Next alert','link',()=>{
      const pos=rows.findIndex(r=>r.id===paragraphId);
      const next=rows.slice(pos+1).concat(rows.slice(0,pos+1)).find(x=>x.full?.above||x.peak?.above);
      if(next)present(next,true);
    });
    nav.disabled=!alerts&&!result.peakAlerts;
    function present(x,jump){
      paragraphId=x.id;picks.value=String(x.id);
      card.replaceChildren();
      const controls=row(button('Locate P'+(x.id+1),'softButton',()=>goto(x)),spacer(),nav);
      controls.classList.add('paraButtons');
      card.append(controls);
      para(card,short(snapshot.paragraphSources[picks.selectedIndex]?.text||sourceText(x),162),'paraExcerpt');
      if(x.full){
        const grid=el('table','subjectTable');
        const top=grid.createTHead().insertRow();
        for(const name of ['Reading','Raw','Cutoff','Rank']){
          const th=el('th','',name);th.scope='col';top.append(th);
        }
        const body=grid.createTBody();
        for(const [k,name] of [['full','Whole'],['peak','Peak']]){
          const r=x[k],tr=body.insertRow(),th=el('th','',name+(r.above?' ↑':''));
          th.scope='row';tr.append(th);if(r.above)tr.className='above';
          for(const v of [r.raw,r.threshold]){
            const td=tr.insertCell();td.textContent=v.toFixed(3);td.title=String(v);
          }
          tr.insertCell().textContent=r.percentile==null?'–':r.percentile.toFixed(1)+'%';
        }
        card.append(grid);
        if(!x.skip){
          const y=x.pieces[x.strongest];
          const locate=button('Locate peak · '+words(y.words)+' in window '+(x.strongest+1)+' of '+x.pieces.length,'link',()=>goto(y));
          card.append(locate);
          if(x.sameInput)para(card,'Identical input. Any difference comes from the cutoffs alone.','caution');
          if(x.pieces.length===1&&!x.sameInput)para(card,'One window. Boundary symbols differ from the full paragraph.');
          const label=(x.full.above&&x.peak.above)?'Both above.':x.full.above?'Only the whole paragraph is above.':x.peak.above?'Only the peak is above.':'Both at or below.';
          para(card,label+' Compare the passage with your notes and earlier wording. Brief edits can be missed.');
        }
      }
      if(x.skip)para(card,'Unevaluated · '+reasons[x.skip]+'.','caution');
      if(jump)goto(x);
    }
    picks.onchange=()=>present(rows[picks.selectedIndex],true);
    view.append(picks,card);present(first,false);
    const details=el('details');
    details.append(el('summary','','How to read these cutoffs'));
    para(details,'Rank is the percentage of '+result.calibration+' reference originals with lower raw scores. The peak uses windows cut within this paragraph. Both cutoffs are independent of the primary scan and the Physics setting.');
    const counts=a=>a[0].toLocaleString('en-US')+'/'+a[1].toLocaleString('en-US');
    const resultText=k=>'whole '+counts(history[k].full)+', peak '+counts(history[k].peak);
    para(details,'SciDet-Bench · original alerts, '+resultText('original')+'. Rewritten or drafted from notes, '+resultText('source')+'.');
    para(details,'When both versions needed multiple windows, '+resultText('bothSplit')+'.');
    para(details,'Crossing a cutoff does not identify an author. No change to primary highlights.');
    para(view,result.budget==='p05'?'Short passages drive most of the 5% gain. Splitting longer passages sometimes catches more.':
      'In the 1% test, the peak caught more rewrites and drafts from notes. Whole paragraphs flagged one fewer original.','caution');
    view.append(details);
  }
  function renderSubject(hasAbstract){
    const control=$('subjectControl'),view=$('subjectView');
    view.replaceChildren();view.hidden=true;
    control.hidden=!hasAbstract||$('rawOnly').checked||$('domain').value!=='physics';
    if(control.hidden){$('subject').value='off';return;}
    const item=compareSubject(snapshot.doc,snapshot.blocks,settings());
    if(!item)return;
    view.hidden=false;
    if(item.state==='unassessed'){para(view,item.reason);return;}
    const number=x=>Number(x.toFixed(4));
    const tag=v=>v?'Above':'At or below';
    const locate=button(item.label+' · '+item.words+' words','softButton',()=>inspect(item.window));
    locate.title='Inspect the abstract in the primary scan';
    view.append(row(locate,spacer(),el('strong',item.state==='above'?'draftAbove':'',tag(item.state==='above')+' cutoff')));
    para(view,'Rank + phrasing · '+number(item.raw)+'. Field cutoff '+number(item.cutoff)+' · Physics cutoff '+number(item.physicsCutoff)+'.');
    para(view,(item.changed?'The two cutoffs give different readings. ':'')+'Separate comparison. Primary scores and highlights are unchanged.','caution');
    const showRate=(x,k=2)=>(100*x[k]).toFixed(1)+'%';
    const table=(set,title)=>{
      const from=String(set.dates[0]).slice(0,4),to=String(set.dates[1]).slice(0,4);
      const box=el('table','subjectTable');
      box.append(el('caption','',title+' · '+from+(from===to?'':'–'+to)));
      const header=box.createTHead().insertRow();
      for(const col of ['Abstracts','Physics','Field','Total']){
        const th=el('th','',col);
        th.scope='col';header.append(th);
      }
      const body=box.createTBody();
      for(const [k,label] of [['original','Originals'],['write','Drafted'],['complete','Continued'],['polish','Polished']]){
        const data=set[k],tr=body.insertRow();
        const th=el('th','',label);th.scope='row';tr.append(th);
        for(const key of ['physics','field']){
          const z=data[key],cell=tr.insertCell();
          cell.textContent=showRate(z);
          cell.title=z[0]+' / '+z[1]+' · 95% interval '+showRate(z,3)+'–'+showRate(z,4);
        }
        tr.insertCell().textContent=data.field[1];
      }
      return box;
    };
    const study=el('details','fieldReading');
    study.append(el('summary','','Observed alerts · originals '+showRate(item.test.original.physics)+' → '+showRate(item.test.original.field)));
    study.append(table(item.test,'Primary test'),table(item.later,'Later papers'));
    para(study,'GPABench2 · '+item.calibration.n+' other papers set the field cutoff. Each percentage counts abstracts above that cutoff. More alerts on originals mean more false alarms. The continuation test joins an original opening to a generated ending. Recent tools and human revisions may behave differently.');
    view.append(study);
  }
  function renderNoteComparison(){
    const box=$('noteView');
    $('noteControl').hidden=$('rawOnly').checked||$('domain').value!=='physics';
    const panel=noteComparison(snapshot.noteSources,settings());
    box.replaceChildren();box.hidden=!panel;
    if(!panel)return;
    box.append(el('strong','','Writing from notes'));
    para(box,'This offline comparison uses function words in drafts from one writing session. Transfer to other generators was weak (AUC 0.51–0.59 on scientific body text). The main scan is unchanged.','caution');
    const reason={length:'Outside the tested length.',interrupted:'The passage is interrupted or overlaps a proof.',language:'Too little usable English prose.'};
    const roles={abstract:'Abstract',introduction:'Introduction'};
    const pair=a=>a[0]+'/'+a[1];
    const signed=x=>x>0?'+'+displayN(x):displayN(x);
    const rate=a=>pair(a)+' ('+pct(100*a[2])+', 95% interval '+pct(100*a[3])+'–'+pct(100*a[4])+')';
    for(const x of panel.items){
      const title=roles[x.role];
      if(!x.historical){para(box,title+' · No comparison. '+reason[x.state]);continue;}
      const card=el('section','draftCard'),above=x.state==='above',ref=x.historical;
      const jump=button(title+' · '+words(x.words),'softButton',()=>goto({...x,noteTarget:true}));
      jump.title='Locate the complete comparison in the draft';
      card.append(row(jump,spacer(),el('strong',above?'draftAbove':'',above?'Above cutoff':'At or below')));
      para(card,'Raw '+displayN(x.raw)+' · cutoff '+displayN(x.threshold)+' · '+x.rank.toFixed(1)+'% of '+x.n+' reference originals scored lower.');
      para(card,'Above this cutoff in new pairs · '+pair(ref.draft)+' drafts and '+pair(ref.original)+' published originals.');
      const why=el('details','draftTerms');
      why.append(el('summary','','What contributed to the score?'));
      para(why,'The six largest effects include missing words. Rates are per 100 usable words, compared with the reference center. A positive effect raises similarity. A single word cannot identify its writer.');
      for(const e of x.effects){
        const item=el('div','draftTerm');
        item.append(el('span','',e.label),el('span','fine',e.perHundred.toFixed(2)+' vs '+e.typical.toFixed(2)),el('strong','',signed(e.contribution)));
        why.append(item);
      }
      para(why,'All other effects combined · '+signed(x.otherContribution)+'. Review the phrasing in context or compare versions. Keep necessary scientific terms.');
      const study=el('details','draftTerms');
      study.append(el('summary','','False alerts and uncertainty'));
      para(study,'New pairs · '+rate(ref.original)+' originals and '+rate(ref.draft)+' drafts above the cutoff.');
      if(x.lengthMatched){
        const m=x.lengthMatched;
        para(study,'Abstracts within the tested 120–260 words · '+rate(m.extra)+' in the additional sample and '+rate(m.later)+' in the later sample.');
        para(study,'Cutoffs use a wider 80–360 word range. Across that range, '+rate(ref.controls)+' additional originals and '+rate(ref.later)+' later originals exceeded the cutoff.');
      }else para(study,'Other published originals · '+rate(ref.controls)+'. Later originals · '+rate(ref.later)+'.');
      if([ref.original,ref.controls,ref.later].some(x=>x[2]>(panel.budget==='p05'?.05:.01)))
        para(study,'At least one group exceeded the selected false-alert budget.','caution');
      card.append(why,study);box.append(card);
    }
    if(panel.jointControls){
      const j=panel.jointControls;
      const both=el('details','draftTerms');
      both.append(el('summary','','Two sections, one paper · false alerts'));
      para(both,'Among papers with both sections, at least one alert appeared in '+rate(j.extra.either)+' of the additional originals and '+rate(j.later.either)+' of the later originals. Both sections triggered in '+pair(j.extra.both)+' and '+pair(j.later.both)+' respectively.');
      para(both,'Each role has its own reference cutoff. Looking at two sections gives more chances for a false alert.');
      para(box,'The '+(panel.budget==='p05'?'5%':'1%')+' target is per section. At least one section was flagged in '+pair(j.later.either)+' later originals ('+pct(100*j.later.either[2])+').','caution');
      box.append(both);
    }
    para(box,'Uses a whole 120–260 word abstract or the first 120 introduction words. For an unlabelled excerpt, choose its role above. Figure passages did not pass the false-alert check.');
  }

  function clearThree(close=false){
    threeStart=0;
    $('threeView').replaceChildren();
    $('threeClear').hidden=true;
    if(close){
      $('threeIndex').value='1';
      $('threeTool').open=false;
      $('threeTool').hidden=true;
    }
  }
  function renderThree(){
    const panel=$('threeTool'),view=$('threeView');
    if(!snapshot||source!==draft.value||$('rawOnly').checked||snapshot.standalone||snapshot.doc.paragraphs.length<3){
      clearThree(true);return;
    }
    panel.hidden=false;
    $('threeIndex').max=String(snapshot.doc.paragraphs.length-2);
    view.replaceChildren();
    if(!threeStart)return;
    $('threeClear').hidden=false;
    const q=inspectThree(source,snapshot,settings());
    if(!q.available){
      para(view,(q.at?'Paragraph '+q.at+' · ':'')+q.reason);
      return;
    }
    const m=q.sample;
    const count=q.rows.filter(z=>z.marked).length;
    view.append(el('strong','threeTotal',count+' of 3 above '+displayN(m.cut)+' · '+(q.budget==='p05'?'5%':'1%')+' group budget'));
    para(view,'The highest score exceeds '+q.less+' of '+q.referenceCount+' original group maxima. This comparison cannot establish authorship.');
    for(const r of q.rows){
      const line=el('div','threeItem');
      const label=button('P'+r.number+' · '+words(r.words),'link',()=>goto(r.location));
      const score=el('strong','',displayN(r.score)+(r.marked?' · above':''));
      line.append(row(label,spacer(),score));
      const terms=el('div','threeTerms');
      for(const t of r.terms){
        const b=button(t.key+' '+(t.effect>=0?'+':'')+displayN(t.effect),'link',()=>goto(t.pieces[0]));
        b.title='Jump to the first word. Effect at fixed length. Word pairs may span masked material.';
        terms.append(b);
        const second=t.pieces[1];
        if(second&&second.start-t.pieces[0].end>1)
          terms.append(button('↳ '+t.key.split(' ')[1],'link',()=>goto(second)));
      }
      line.append(terms);
      view.append(line);
    }
    para(view,'Select a term to check the wording in context. Signs show up to five feature effects at fixed length. Familiar technical language can also raise the score.');
    const more=el('details','threeLimits');
    more.append(el('summary','','Evidence and limits'));
    para(more,'In '+m.papers+' computer science papers, this check flagged '+m.false+' original groups and located '+m.found+' of '+m.papers+' generated replacements. It also marked an unchanged neighbor in '+m.spill+' groups.');
    para(more,'Checking several groups per paper raised original alerts to '+q.repeated.false+'/'+q.repeated.papers+' at the 5% setting. Avoid repeated searches.');
    para(more,'In physics, '+m.physicalOriginal.join('/')+' original groups crossed this cutoff. In an earlier small trial it located '+m.physicalFigure.join('/')+' figure readings, compared with '+m.physicalLuca+' for Lukkinen. Independent physics recall is unknown.');
    view.append(more);
  }
  $('threeIndex').oninput=()=>clearThree();
  $('threeCaret').onclick=()=>{
    if(!snapshot||source!==draft.value)return;
    const i=snapshot.doc.paragraphs.findIndex(p=>p.end>=draft.selectionStart);
    $('threeIndex').value=String(i<0?snapshot.doc.paragraphs.length:i+1);
    clearThree();
  };
  $('threeRun').onclick=()=>{
    clearThree();
    const n=$('threeIndex').valueAsNumber;
    if(!Number.isSafeInteger(n)||n<1||n>Number($('threeIndex').max)){
      para($('threeView'),'Choose a starting paragraph from 1 to '+$('threeIndex').max+'.');
      return;
    }
    threeStart=n;
    renderThree();
  };
  $('threeClear').onclick=()=>clearThree();
  $('threeIndex').onkeydown=e=>{if(e.key==='Enter'){e.preventDefault();$('threeRun').click();}};
  function renderTargets(){
    const box=$('targetView');
    box.replaceChildren();
    targetMap=$('withTargets').checked?targetsView(snapshot.targetStudy,$('budget').value):null;
    box.hidden=!targetMap;
    if(!targetMap)return;
    const v=targetMap;
    if(v.state==='too-short'){
      para(box,'Needs '+v.minimum+' full 120-word body windows in the draft. Found '+v.windows+'. No comparison was made.');
      return;
    }
    const p=x=>(100*x).toFixed(1)+'%';
    const ref=v.validation,items=v.targets;
    const title=row(el('strong','','Body · contrast + phrasing'),spacer(),el('strong','',v.above+' / '+items.length));
    const info=el('details','fieldReading');
    info.append(el('summary','','Evidence and limits'));
    para(info,'Each target averages up to four 120-word contexts. The inner two quarters get three times the weight of the outer ones. No context crosses a section. Calibration used one target in each of '+v.calibration+' DAGPap24 originals.');
    para(info,'In '+ref.mixed+' mixed papers, '+p(ref.precision[0])+' of marked words were in altered spans. Recall was '+p(ref.recall[0])+' overall and '+p(ref.figureRecall[0])+' in figure passages. Synonym changes were excluded. No separate introduction estimate.');
    para(info,v.windows+' full windows · '+v.contexts.length+' contexts · '+v.evaluated+' newly scored in '+v.elapsed.toFixed(1)+' ms. Main window results, detector and Physics settings are separate.');
    box.append(title);
    para(box,words(v.aboveWords)+' above the cutoff among '+v.total+' checked · '+v.body.toLocaleString('en-US')+' eligible body words. Selecting a target highlights its source.');
    para(box,'Earlier quantum papers · '+ref.original[0]+'/'+ref.original[1]+' flagged at one sampled target, '+ref.any[0]+'/'+ref.any[1]+' anywhere in the paper. A flag cannot identify the author.','caution');
    box.append(info);
    const slider=el('input','targetSlider');
    slider.type='range';slider.min='0';slider.max=String(items.length-1);slider.step='1';
    slider.setAttribute('aria-label','30-word target position');
    const stage=el('div','targetDetail'),counter=el('span','fine');
    function jump(r){
      detail.hidden=true;
      $('openWindows').textContent='Inspect windows';
      goto(r);
    }
    function visit(i,reveal=true){
      targetIndex=(i+items.length)%items.length;
      slider.value=String(targetIndex);
      const t=items[targetIndex],id=t.slot+1;
      counter.textContent='W'+id+' · '+(t.quarter+1)+'/4 · '+(targetIndex+1)+' of '+items.length;
      slider.setAttribute('aria-valuetext',counter.textContent);
      stage.replaceChildren();
      const score=el('strong',t.above?'targetAbove':'',(t.above?'Above':'Within')+' · '+displayN(t.raw)+' vs '+displayN(v.cutoff));
      stage.append(score,button(snippet(t,230),'quotation',()=>jump(t)));
      const samples=el('div','badges');
      for(const [at,w] of t.contexts){
        const c=v.contexts[at];
        const chip=button('W'+(c.slot+1)+(c.offset?' +'+c.offset:'')+' · '+displayN(c.raw)+' ×'+w,'smallTag',()=>jump(c));
        chip.title='Show 120 words starting '+c.offset+' words into window '+(c.slot+1)+'. Weight '+w+'.';
        samples.append(chip);
      }
      para(stage,'Single window '+displayN(t.single)+' vs '+displayN(v.single)+'.'+(t.near?' Near the target cutoff. Small edits can change the result.':'')+' Select a context to inspect its words.');
      stage.append(samples);
      if(reveal)jump(t);
    }
    const prev=button('‹','softButton',()=>visit(targetIndex-1)),next=button('›','softButton',()=>visit(targetIndex+1));
    prev.setAttribute('aria-label','Previous target');next.setAttribute('aria-label','Next target');
    const above=button('Next above','link',()=>{
      const i=items.findIndex((t,j)=>t.above&&j>targetIndex);
      visit(i>=0?i:items.findIndex(t=>t.above));
    });
    above.disabled=!v.above;
    slider.oninput=()=>visit(Number(slider.value),false);
    slider.onchange=()=>visit(Number(slider.value));
    const controls=row(prev,counter,next,spacer(),above);
    controls.classList.add('targetNav');
    box.append(controls,slider,stage);
    visit(targetIndex>=0&&targetIndex<items.length?targetIndex:Math.max(0,items.findIndex(t=>t.above)),false);
  }
  function adjacent(group){
    const box=el('details','exposure nearby');
    box.append(el('summary','','Mixed writing · neighboring windows'));
    overview.append(box);
    if(group.state==='too-short'){
      para(box,'Needs 5 complete Desklib body windows of 90–149 words. This draft has '+group.size+'.');
      return;
    }
    const pct=n=>(100*n).toFixed(1)+'%';
    const m=group.observed,prior=m.historical;
    para(box,'Separate experiment · '+group.above+' of '+group.size+' marked ('+group.aboveWords+' of '+words(group.total)+'). The average gives the target double weight and each adjacent window in the same section and text type one weight. Coverage counts each target word once.');
    para(box,'DAGPap24 · '+group.calibration+' original controls. Cutoff '+displayN(group.cutoff)+'. The Physics setting does not change it. Main totals stay separate.');
    para(box,'Of '+prior.any[1]+' earlier quantum-topic papers, '+pct(prior.control[2])+' raised an alert in one sampled window and '+pct(prior.any[2])+' had at least one across the paper. One flag cannot establish authorship.','caution');
    para(box,'In '+m.articles+' mixed articles, '+pct(m.precision[0])+' of marked words were in modified spans and '+pct(m.recall[0])+' of modified words were found. This excludes synonym replacements. Recall was '+pct(m.paraphrase[0])+' for paraphrases and '+pct(m.summary[0])+' for automated summaries.');
    const choice=el('select','sectionChoice');choice.id='adjacentPick';
    choice.setAttribute('aria-label','Adjacent body windows');
    for(const r of group.rows)choice.append(option((r.above?'Above':'Within')+' · W'+(r.id+1)+' · '+displayN(r.raw)+' · '+short(blocks[r.id].text,44),r.id));
    const results=el('div','adjacentView');
    function visit(){
      const r=group.rows.find(x=>x.id===Number(choice.value));
      results.replaceChildren();
      para(results,'Single '+displayN(blocks[r.id].raw)+' vs '+displayN(group.single)+' · with neighbors '+displayN(r.raw)+' vs '+displayN(group.cutoff)+'.'+(r.neighbors.length?'':' No adjacent block. Two different reference cutoffs.')+(r.near?' Close to cutoff. Small changes can flip this reading.':''));
      const tools=el('div','badges');
      tools.append(button('Inspect W'+(r.id+1),'softButton',()=>inspect(r.id)));
      for(const id of r.neighbors)tools.append(button('W'+(id+1)+' · '+displayN(blocks[id].raw),'smallTag',()=>goto(blocks[id])));
      results.append(button(short(blocks[r.id].text,165),'quotation',()=>goto(blocks[r.id])),tools);
    }
    choice.onchange=visit;
    choice.value=String((group.rows.find(x=>x.above)||group.rows[0]).id);
    box.append(choice,results);visit();
  }
  function exposure(){
    const groups=grouped(blocks,settings());
    if(!groups.some(r=>!['too-short','no-windows'].includes(r.state)))return;
    const view=el('details','sectionScores exposure');
    view.open=!!snapshot.showExposure;
    view.ontoggle=()=>{if(snapshot&&view.isConnected)snapshot.showExposure=view.open;};
    view.append(el('summary','','How many alerts are unusual?'));
    para(view,'Experimental comparison with older papers. Each group counts words in distinct windows. Figure and introduction groups can be part of the whole paper.');
    for(const r of groups){
      const note=coverageNote(r,settings().budget);
      if(!note)continue;
      const block=el('div','exposureRow');
      block.dataset.group=r.role;
      const jump=button('','sectionJump',()=>inspect(r.focus));
      jump.append(el('span','',note.title+' · '+words(r.words)),el('strong','',note.fraction+' flagged'));
      block.append(jump);
      para(block,note.counts+' '+note.line);
      if(note.history)para(block,note.history);
      if(note.caution)para(block,note.caution,'caution');
      view.append(block);
    }
    para(view,'Incomplete drafts, small sections and other fields can behave differently. A coverage cutoff cannot identify the author.');
    overview.append(view);
  }
  function renderFlagged(){
    const all=blocks.filter(b=>b.check?.above);
    const sections=new Map();
    for(const b of all)sections.set(b.section,(sections.get(b.section)||0)+1);
    if(sections.size<2||!sections.has(alertSection))alertSection=-1;
    flagged=alertSection<0?all:all.filter(b=>b.section===alertSection);
    if(!all.length){alertPage=0;alertOpen=false;return;}
    const panel=el('details','reviewPassages'),batch=alertBatch;
    panel.open=alertOpen;
    panel.ontoggle=()=>{if(panel.isConnected)alertOpen=panel.open;};
    panel.append(el('summary','',all.length===1?'Review 1 flagged passage':'Review '+all.length+' flagged passages'));
    if(sections.size>1){
      const picker=el('select','reviewScope');
      picker.setAttribute('aria-label','Filter flagged passages by section');
      picker.append(option('All sections · '+all.length,'-1'));
      for(const [id,n] of sections){
        const title=short(snapshot.doc.sections[id].title,54)||'Untitled';
        picker.append(option((id+1)+'. '+title+' · '+n,''+id));
      }
      picker.value=String(alertSection);
      picker.onchange=()=>{
        alertSection=Number(picker.value);alertPage=0;alertOpen=true;
        renderOverview();
        overview.querySelector('.reviewScope')?.focus({preventScroll:true});
      };
      panel.append(picker);
    }
    alertPage=Math.max(0,Math.min(alertPage,Math.floor((flagged.length-1)/batch)));
    const start=alertPage*batch;
    for(const b of flagged.slice(start,start+batch)){
      const entry=button('','reviewEntry',()=>inspect(b.id));
      if(!detail.hidden&&index===b.id)entry.setAttribute('aria-current','true');
      const name=short(snapshot.doc.sections[b.section]?.title||'Untitled',34);
      entry.append(row(el('strong','',name+' · ¶'+(b.paragraph+1)),spacer(),el('span','fine',words(b.n))),
        el('span','reviewSample',short(b.text,128)),
        el('span','fine',engines[b.engine]+' · '+displayN(b.raw)+' · cutoff '+displayN(b.check.threshold)));
      panel.append(entry);
    }
    if(flagged.length>batch){
      const page=(dir,label)=>{
        const btn=button(label,'link',()=>{
          alertPage+=dir;alertOpen=true;renderOverview();
          const head=overview.querySelector('.reviewPassages summary');
          head?.focus({preventScroll:true});head?.scrollIntoView({block:'nearest'});
        });
        btn.disabled=dir<0?start===0:start+batch>=flagged.length;
        return btn;
      };
      const shown=(start+1)+'–'+Math.min(flagged.length,start+batch)+' of '+flagged.length;
      panel.append(row(page(-1,'Previous'),spacer(),el('span','fine',shown),spacer(),page(1,'More')));
    }
    para(panel,'In draft order. Each score applies to a whole window. Review the surrounding sentences before editing.');
    overview.append(panel);
  }
  function flaggedSteps(){
    if(!flagged.length)return;
    const active=flagged.findIndex(b=>b.id===index);
    const firstAfter=flagged.findIndex(b=>b.id>index);
    const next=firstAfter<0?0:firstAfter;
    const prev=((active<0?next:active)+flagged.length-1)%flagged.length;
    const navigate=(label,n)=>{
      const b=button(label,'link',()=>inspect(flagged[n].id));
      b.disabled=flagged[n].id===index;
      return b;
    };
    const label=(alertSection<0?'Flagged':'Flagged in section')+' · '+(active<0?'':(active+1)+' / ')+flagged.length;
    const strip=row(el('strong','',label),spacer());
    strip.classList.add('flaggedSteps');
    if(flagged.length>1)strip.append(navigate('‹ Previous flagged',prev));
    strip.append(navigate('Next flagged ›',next));
    if(flagged.length===1&&active===0)return;
    detail.append(strip);
  }
  function bySection(){
    const view=el('details','sectionScores');
    view.open=!!snapshot.showSections;
    view.ontoggle=()=>{if(snapshot&&view.isConnected)snapshot.showSections=view.open;};
    const grouped=new Map();
    for(const b of blocks){
      if(!grouped.has(b.section))grouped.set(b.section,[]);
      grouped.get(b.section).push(b);
    }
    view.append(el('summary','','Sections & coverage'));
    for(const s of snapshot.doc.sections){
      const bs=grouped.get(s.id)||[],sum=summarize(bs,s.n);
      const focus=bs.find(b=>b.check?.above)||bs[0];
      const jump=button('','sectionJump',()=>inspect(focus.id));
      jump.disabled=!focus;
      jump.append(el('span','',short(s.title,34)+' · '+sum.checked+'/'+s.n+' words'),
        el('strong','',sum.compared?sum.above+'/'+sum.compared+' above':'Uncompared'));
      jump.title=sum.compared?pct(sum.coverage)+' of compared words above cutoff. Select to inspect.':'No comparable window.';
      view.append(jump);
    }
    para(view,'A budget applies to one window. The chance of any false alert grows with the number of checks.');
    overview.append(view);
  }
  function locate(offset){
    if(!snapshot||source!==draft.value||!$('highlights').checked)return;
    if(detail.hidden&&targetMap?.state==='experimental'&&$('withTargets').checked)return;
    const selected=blocks.find(b=>b.check?.above&&b.start<=offset&&offset<b.end);
    if(selected)inspect(selected.id,false);
  }
  function inspect(n,select=true){
    if(!snapshot||!blocks.length)return;
    index=(n+blocks.length)%blocks.length;
    const hit=flagged.findIndex(b=>b.id===index);
    if(hit>=0)alertPage=Math.floor(hit/alertBatch);
    detail.hidden=false;
    anchor=null;
    renderOverview();
    if(select)goto(blocks[index]);
    else{$('goSource').hidden=true;paint();}
    detail.scrollIntoView({block:'nearest'});
  }
  function validation(box,ref,transferred=false){
    if(!ref)return;
    const group=ref.role.startsWith('abstract')?'abstracts':(ref.role.endsWith('120')?'120':'60')+'-word '+(ref.role.startsWith('figure')?'figure mentions':'introduction openings');
    const format=n=>(100*n).toFixed(1)+'%';
    const body=el('details','fieldReading');
    body.append(el('summary','','Historical alerts · '+ref.alerts+'/'+ref.n+' ('+format(ref.fraction)+')'));
    para(body,'On a separate set of pre-2022 papers found by a quantum-topic search, this setting flagged '+ref.alerts+' of '+ref.n+' '+group+'. 95% Wilson interval '+format(ref.low)+'–'+format(ref.high)+'.');
    para(body,'A check for false alarms. This rate cannot tell who wrote a new passage.'+(transferred?' This window also differs in length.':''));
    box.append(body);
  }
  function matchedComparison(box,item){
    if(!item)return;
    const body=el('details','fieldReading matchedStudy');
    const names={abstract0:'whole abstracts',introduction120:'introduction openings',figure120:'figure discussions'};
    const rate=r=>r[0]+'/'+r[1]+' ('+(100*r[2]).toFixed(1)+'%, 95% interval '+
      (100*r[3]).toFixed(1)+'–'+(100*r[4]).toFixed(1)+'%)';
    body.append(el('summary','','Drafts from research notes · '+item.draft[0]+'/'+item.draft[1]+' flagged'));
    para(body,'With this Physics cutoff, flags on '+names[item.role]+' from published papers reached '+
      rate(item.original)+'. Flags on new drafts about the same research reached '+rate(item.draft)+'.');
    para(body,'One GPT-6.3 Astra session wrote these examples from each title, a separate note, a figure and its caption.'+
      (item.role==='abstract0'?'':' The test used the first 120 words.')+' Small sample from a quantum-topic search.');
    para(body,'A low score can miss AI drafting. Use version history and check the paper’s claims directly.','caution');
    box.append(body);
  }
  function temporalComparison(box,item){
    if(!item)return;
    const body=el('details','fieldReading temporal');
    const headline={'unchanged':'Same cutoff','above-both':'Above both cutoffs','only-primary':'Below or at the stricter cutoff'}[item.state];
    body.append(el('summary','','2022 check · '+headline));
    const format=x=>(100*x).toFixed(1)+'%';
    const counts=r=>r[0]+'/'+r[1]+' ('+format(r[2])+')';
    para(body,'A second comparison uses '+item.n+' earlier quantum-topic papers. The primary cutoff is '+displayN(item.baseline)+
      (item.state==='unchanged'?'. The additional bound is no higher.':'. The stricter cutoff is '+displayN(item.threshold)+'.'));
    const rate=item.augmented;
    para(body,'Alerts on Jan–Oct 2022 originals · '+counts(item.current)+' → '+counts(rate)+
      '. 95% Wilson interval for the second rate '+format(rate[3])+'–'+format(rate[4])+'.');
    if(item.stressOriginal)para(body,'Previously examined revisions flagged · '+counts(item.stressOriginal)+' → '+counts(item.stressAugmented)+'.');
    else para(body,'The time comparison uses earlier papers as negative controls. It has no paired figure rewrites from this field.');
    if(rate[2]>(item.budget==='p01' ? .01 : .05))para(body,'The observed rate still exceeded the target.','caution');
    para(body,'The additional check keeps the original alerts and totals. It can miss more revisions. Neither comparison identifies the author.');
    box.append(body);
  }
  function figureStudy(box,item){
    if(!item)return;
    const body=el('details','fieldReading figureStudy');
    const format=x=>(100*x).toFixed(1)+'%';
    const rate=r=>r[0]+'/'+r[1]+' ('+format(r[2])+', 95% Wilson '+format(r[3])+'–'+format(r[4])+')';
    body.append(el('summary','','How often did figure rewrites trigger an alert?'));
    para(body,'DAGPap24 · '+item.original[1]+' papers across fields. One original passage and a different, AI-paraphrased passage per paper. Both contained a figure number and 120 words.');
    para(body,'With this Physics cutoff, alerts on original passages reached '+rate(item.original)+'. Alerts on paraphrases reached '+rate(item.revised)+'.');
    para(body,'Removing extra spaces around punctuation changed '+item.changedOriginal+' original and '+item.changedRevised+' paraphrase decisions. Rates after spacing cleanup were '+format(item.normalizedOriginal[2])+' and '+format(item.normalizedRevised[2])+'.');
    if(item.original[2]>(item.budget==='p01' ? .01 : .05))para(body,'Original alerts exceeded the reference target.','caution');
    para(body,'Some passages just name a figure. This test covers writing patterns across fields. It cannot tell whether a claim matches your graph.');
    box.append(body);
  }
  function renderWindow(){
    const b=blocks[index];
    detail.replaceChildren();
    if(!b)return;
    const sec=snapshot.doc.sections[b.section];
    const prev=button('‹','step',()=>inspect(index-1)),next=button('›','step',()=>inspect(index+1));
    prev.disabled=next.disabled=blocks.length<2;
    prev.setAttribute('aria-label','Previous research window');
    next.setAttribute('aria-label','Next research window');
    detail.append(row(el('strong','',short(sec.title,32)+' · ¶'+(b.paragraph+1)),spacer(),prev,el('span','fine',(index+1)+' / '+blocks.length),next));
    flaggedSteps();
    const box=el('article','research-card '+(b.check?.above?'review':''));
    const label=!b.eligible?'Language unsupported':b.clipped?'Truncated · no comparison':!b.check?'No reference':b.check.above?'Above cutoff':'Below or at cutoff';
    box.append(row(el('b','',label),spacer(),el('span','fine',words(b.n))));
    box.append(button(short(b.text,255),'quotation',()=>goto(b)));
    const guide=lengthGuide(blocks,settings(),index);
    if(guide&&guide.n!==snapshot.doc.words&&index>=guide.first)showLength(box,guide);
    if(b.typeset||b.joined)para(box,'TeX spacing · '+(b.typeset?'Removed markup gaps before punctuation. ':'')+
      (b.joined?'Rejoined adjacent word parts. ':'')+'Select the excerpt to check the source.','fine');
    if(b.eligible){
      para(box,engines[b.engine]+' · raw '+displayN(b.raw)+(b.engine==='rank'?' · margin '+displayN(b.margin):''));
      if(b.unmatched)para(box,b.unmatched==='proof'?'Proof text · no reliable prose threshold.':'Raw scores only · no cutoff or passage decision.','caution');
      if(!extra&&$('bodyMetric').value==='cross'&&b.engine==='contrast')para(box,'Revision wording needs exactly 120 words. This window uses Body contrast.');
      if(b.channels)para(box,'Member logits '+b.channels.map(displayN).join(' / ')+'. Scores are independent of the evidence review.');
      if(b.check){
        const ref=b.check;
        const cohort=ref.role?ref.role==='abstract0'?'Physics abstracts':'Physics '+(ref.role.startsWith('figure')?'figure discussions':'introductions')+' · '+(ref.kind==='short'?60:120)+' words':panels[ref.kind];
        para(box,cohort+' · '+ref.n+' originals · approximate percentile '+ref.centile+' · cutoff '+displayN(ref.threshold)+'.');
        if(ref.role)para(box,'Higher of general '+displayN(ref.base)+' and role '+displayN(ref.roleCutoff)+'. Role reference from published quantum and single-photon literature.'+(ref.budget==='p01'?' The 1% tail has very few samples.':''));
        if(b.expertStudy){
          const [hits,n,rate,lo,hi]=b.expertStudy.rate;
          para(box,'The same cutoff flagged '+hits+' of '+n+' standalone expert summaries in AnaFig ('+(100*rate).toFixed(1)+'%, 95% Wilson '+(100*lo).toFixed(1)+'–'+(100*hi).toFixed(1)+'%). Compare body prose separately.','caution expertWarning');
        }else if(b.role?.startsWith('figure'))para(box,'This reference uses body paragraphs that mention figures. Expert-written summaries can exceed the cutoff.','caution');
        validation(box,b.validation,b.transferred);
        matchedComparison(box,b.matchedStudy);
        temporalComparison(box,b.temporal);
        figureStudy(box,b.figureStudy);
        if(Math.abs(ref.raw-ref.threshold)<(ref.engine==='rank'?2:.1))para(box,'Near the cutoff. Rounding, device precision or small edits may change this flag.','caution');
        if(!b.validation)para(box,'False alerts can exceed the target in other fields or lengths. Polishing may go undetected.');
      }
      if(b.effects?.length){
        para(box,(b.influence!=null?'Top passage (rank '+b.influence.toFixed(1)+')':'Main contributions')+' · '+b.effects.slice(0,3).map(x=>x.name+' '+(x.value>=0?'+':'')+x.value.toFixed(2)).join(' · '));
      }
      if(b.phrasing)phrasing(box,b);
      para(box,'Check this passage in context. Keep necessary technical terms, claims and uncertainty.');
    }
    box.append(button('Select wording','link',()=>goto(b)));
    if(b.neighborhood)neighborhood(box,b);
    if(b.eligible)wording(box,b);
    detail.append(box);
  }
  function phrasing(box,b){
    const p=b.phrasing,menu=el('details','wording phraseEffects');
    menu.append(el('summary','','Phrasing · '+p.items.length+' matched terms'));
    if(b.engine==='cross'){
      para(menu,'Abstract revision statistic '+displayN(p.components.abstract)+' · paraphrase '+displayN(p.components.paraphrase)+' · summary '+displayN(p.components.summary)+'.');
      para(menu,'Weights on the standardized components are ½, ¼ and ¼. Score = centering term '+displayN(p.intercept)+' + the signed contributions below. Select a term to see its first occurrence.');
      para(menu,'The three contrasts use separate archives of writing changes. Technical terms can affect the score. Keep necessary terminology. An individual term cannot identify its author.','caution');
    }else if(b.engine==='edits'){
      para(menu,'Body contrast '+displayN(p.baseline)+' · paraphrase statistic '+displayN(p.components.paraphrase)+' · summary statistic '+displayN(p.components.summary)+'.');
      para(menu,'Score = standardized contrast component '+displayN(p.contrastPart)+' + centering term '+displayN(p.intercept)+' + the signed contributions below. Each term counts once. Select its first occurrence.');
      para(menu,'Estimated from different passages within the same papers. Topic and section also affect wording. The mix of signals cannot identify an editing operation or the author of a term.','caution');
    }else{
      para(menu,'Phrasing '+displayN(p.value)+' · archive rank '+displayN(b.rank)+'. Each distinct term counts once. Select a term to see its first use.');
      if(b.engine==='combined')para(menu,'Score = rank component '+displayN(p.rankPart)+' + centering term '+displayN(p.intercept)+' + the signed contributions below.');
      para(menu,'These are common words from paired abstract revisions. A positive weight raises the statistic. No word alone identifies who wrote it.','caution');
    }
    const list=el('div','badges');
    for(const x of p.items){
      const signed=(x.contribution>=0?'+':'')+x.contribution.toFixed(3);
      const link=button(x.term+' '+signed,'smallTag',()=>goto(x));
      link.title='Go to first match in this window';
      list.append(link);
    }
    menu.append(list);
    box.append(menu);
  }
  function neighborhood(box,b){
    const info=b.neighborhood;
    const menu=el('details','wording neighborhoods');
    menu.open=true;
    menu.append(el('summary','','Abstract contexts · '+(info.complete?info.count+' of '+info.rows.length+' above':'incomplete')));
    if(!info.complete)para(menu,'A local input was shortened. No cutoffs are applied to these contexts.','caution');
    else{
      para(menu,engines[info.method]+' · maximum '+displayN(info.max)+' · cutoff '+displayN(info.cutoff)+' per abstract. '+info.generalN+' original abstracts'+(info.domain==='physics'?' with a conservative check on '+info.physicsN+' physics-related abstracts.':'.'));
      validation(menu,info.validation);
      para(menu,'Each score uses 60 words. The middle targets share no words. '+info.words+' of '+b.n+' words lie in targets above this separate cutoff. The main scan is unchanged.');
    }
    para(menu,'Small edits often escape detection. A target cannot identify the writer or exact edit. Use Versions when you have the earlier draft.','caution');
    for(const r of info.rows){
      const x=el('div','contextRow'+(r.above?' flagged':''));
      const range={start:r.contextStart,end:r.contextEnd};
      const target=button('Words '+(r.lo+1)+'–'+r.hi+'  ·  '+snippet(r,68),'sentenceJump',()=>goto(r));
      target.title=snippet(r,320);
      x.append(target,button('Full context','smallTag',()=>goto(range)),el('span','fine','Raw '+displayN(r.raw)+(r.clipped?' · clipped':r.above?' · above':'')));
      menu.append(x);
    }
    box.append(menu);
  }
  function sentenceEffects(menu,b,explain){
    const data=extra?measured(extra,b):omissions(b,snapshot.doc,undefined,source);
    if(!data)return;
    const table=el('div','scoreChanges');
    table.setAttribute('aria-label','Score changes for complete sentences in this window');
    table.setAttribute('role','group');
    table.append(el('b','','If one sentence were left out'));
    para(table,'Full window '+displayN(data.baseline)+' · '+data.evaluated+' of '+data.rows.length+' checked. Values show the remaining score and its change.','fine');
    const max=Math.max(0,...data.rows.filter(x=>!x.reason).map(x=>Math.abs(x.change)));
    const missing={part:'Partial sentence',short:'Under 6 words',remaining:'Under 30 left',unavailable:'Unavailable',
      'base-clipped':'Window truncated',clipped:'Remainder truncated'};
    const fmt=n=>Math.abs(n)<.0005&&n!==0?(n<0?'−':'+')+'<0.0005':(n>0?'+':'')+displayN(n);
    for(const x of data.rows){
      const item=button('','oneChange',()=>explain(x));
      const name='S'+(x.sentence+1);
      const msg=x.reason?missing[x.reason]:'after '+displayN(x.after)+', change '+fmt(x.change);
      item.title=snippet(x,136);
      item.setAttribute('aria-label',name+', '+words(x.words)+', '+msg+'. Select sentence in draft.');
      item.append(el('strong','',name),el('span','changeWords',String(x.words)+'w'));
      if(x.reason)item.append(el('span','skippedChange',msg));
      else{
        const track=el('span','changeTrack'),bar=el('i',x.change>0?'right':'left');
        track.setAttribute('aria-hidden','true');
        bar.style.width=(max?50*Math.abs(x.change)/max:0)+'%';
        track.append(bar);
        item.append(track,el('span','remainingScore',displayN(x.after)),el('span','changeValue',fmt(x.change)));
      }
      table.append(item);
    }
    para(table,'Select a row to locate the text. Shortening a window can change its score on its own. These changes cannot identify an author or tell you what to delete.','fine');
    menu.append(table);
  }
  function wording(box,b){
    const menu=el('details','wording'),stat=el('p','cue');
    menu.classList.add('sentenceMenu');
    stat.setAttribute('role','status');
    const quick=b.engine==='contrast'||b.engine==='rank'||!!b.phrasing;
    menu.append(el('summary','','Sentence & wording'));
    const explain=range=>{
      stat.hidden=false;
      if(range.start<b.start||range.end>b.end||range.end<=range.start){
        stat.textContent='Select a phrase inside this window in the editor.';
        return;
      }
      if(range.reason){
        stat.textContent='This sentence was skipped in the table. Check the full sentence and its context in the draft.';
        goto(range);
        return;
      }
      const effect=quick?omit(b,range,source):Number.isFinite(range.after)?{raw:range.after,words:range.remaining}:null;
      const label='“'+snippet(range,54)+'”';
      stat.textContent=effect?label+' · raw '+displayN(b.raw)+' → '+displayN(effect.raw)+' with this selection omitted. '+effect.words+' words remain.':
        label+(quick?' · Select visible prose and leave at least 30 words.':' · Source location only. Use a measured sentence row for a score change.');
      goto(range);
    };
    stat.hidden=true;
    if(quick){
      para(menu,'Select a sentence, clause, word or your own phrase. This checks how length and wording affect the statistic. The paper stays unchanged.');
      menu.append(button('Test my selection','softButton',()=>explain({start:draft.selectionStart,end:draft.selectionEnd})));
    }else if(measured(extra,b))para(menu,engines[b.engine]+' scored each shortened window separately. Changes include length, context and numerical precision. No cutoff is applied to these readings.');
    else para(menu,'Inspect the source and scientific roles. The neural score has no word-level explanation. Choose Compare sentence changes in Detector options to measure whole-sentence effects.');
    menu.append(stat);
    let filled=false;
    menu.ontoggle=()=>{
      if(!menu.open||filled||!menu.isConnected||!snapshot||source!==draft.value)return;
      filled=true;
      sentenceEffects(menu,b,explain);
      for(const line of context(b,snapshot.doc)){
        const row=el('div','lineItem');
        row.append(button('S'+(line.sentence+1)+(line.clipped?' (part)':'')+'  '+snippet(line,140),'sentenceJump',()=>explain(line)));
        if(line.roles.length)para(row,line.roles.join(' · '));
        const tags=el('div','badges');
        if(line.clauses.length>1)line.clauses.forEach((c,i)=>tags.append(button('Clause '+(i+1),'smallTag',()=>explain(c))));
        const list=el('details','tokenList');
        list.append(el('summary','',line.words.length+' words'));
        list.ontoggle=()=>{
          if(!list.open||list.children.length>1)return;
          const options=el('div','badges');
          for(const w of line.words)options.append(button(snippet(w,30),'smallTag',()=>explain(w)));
          list.append(options);
        };
        row.append(tags,list);
        menu.append(row);
      }
    };
    box.append(menu);
  }

  function showSet(items,draw,pageSize=16,container=state){
    let cursor=0;
    const more=button('','softButton more',add);
    function add(){
      more.remove();
      const end=Math.min(cursor+pageSize,items.length);
      for(;cursor<end;cursor++)container.append(draw(items[cursor],cursor));
      if(cursor<items.length){
        more.textContent='Show more · '+(items.length-cursor)+' remaining';
        container.append(more);
      }
    }
    add();
  }
  function displaySection(){
    if(snapshot.doc.sections.length<2)return;
    const pick=el('select','sectionChoice');
    pick.setAttribute('aria-label','Filter by section');
    pick.append(option('All sections',-1));
    for(const x of snapshot.doc.sections)pick.append(option((x.id+1)+' · '+short(x.title,54)+'  ('+x.n+')',x.id));
    pick.value=section;
    pick.onchange=()=>{section=Number(pick.value);anchor=null;filter='';renderScience();paint();};
    state.append(pick);
  }
  function pairView(pair){
    const panel=el('details','pairView');
    panel.append(el('summary','','Compare both statements'));
    function build(){
      if(!panel.open||!snapshot)return;
      panel.removeEventListener('toggle',build);
      const names={condition:'Condition',statistic:'Statistic',comparison:'Comparison',
        method:'Evidence or method',object:'Object',term:'Term',identifier:'Possible label',quantity:'Quantity'};
      for(const [key,title] of [['abstract','Abstract'],['body','Body']]){
        const x=pair[key],box=el('div','pairSide');
        const line=button(title+' · S'+(x.sentence+1),'pairOrigin',()=>goto(x));
        line.title='Select the entire sentence';
        const body=el('p','pairLine');
        const stops=[{...x.focus,focus:true},...x.cues,...x.omitted.map(v=>({...v,hidden:true}))]
          .sort((a,b)=>a.start-b.start);
        let at=x.start;
        for(const part of stops){
          body.append(source.slice(at,part.start));
          if(part.hidden)body.append(' … ');
          else{
            const word=button(sourceText(part),part.focus?'pairNumber':part.shared?'pairCue shared':'pairCue',()=>goto(part));
            word.title=part.focus?'Select this value in the manuscript':
              (names[part.kind]||'Context')+(part.shared?' · related wording also occurs in the other sentence':' · inspect in this sentence');
            word.setAttribute('aria-label',title+' · '+word.title+' · '+sourceText(part));
            body.append(word);
          }
          at=part.end;
        }
        body.append(source.slice(at,x.end));
        box.append(line,body);panel.append(box);
      }
      if(pair.abstract.cues.length+pair.body.cues.length){
        para(panel,'Underlined words are possible clues. Dotted lines mark related wording in both sentences. It can describe different objects. Select a word to see it in context.');
        const study=el('details','pairMethod');
        study.append(el('summary','','How often did the clues help?'));
        para(study,'One developer marked a key word in each statement before seeing the results. Both words were located in 77 of 112 pairs. Selecting the eight nearest words located both in 61 pairs. The new cues gained 35 cases and lost 19.');
        para(study,'For possible discrepancies alone, both words were found in 10 of 22 pairs, down from 11. Read the two full statements. This study did not measure reader comprehension.');
        panel.append(study);
      }
      para(panel,'Same sample and setting? Same statistic, units and reference? Check the surrounding paragraphs before changing either value.','pairAsk');
    }
    panel.addEventListener('toggle',build);
    return panel;
  }
  function panelMentions(){
    const mentions=(snapshot.panelMentions||[]).filter(r=>section<0||r.section===section);
    if(!mentions.length)return;
    const groups=new Map();
    for(const r of mentions){
      if(!groups.has(r.group))groups.set(r.group,[]);
      groups.get(r.group).push(r);
    }
    const heading=r=>(r.supplement?'Supplementary ':'')+'Fig. '+r.number+(r.panel?'('+r.panel+')':'');
    const box=el('details','fieldReading panelMentions');
    box.append(el('summary','','Find a figure or panel · '+groups.size));
    state.append(box);
    let ready=false;
    box.ontoggle=()=>{
      if(ready||!box.open||!box.isConnected)return;
      ready=true;
      const pick=el('select','sectionChoice panelPicker');
      pick.setAttribute('aria-label','Find a figure or panel');
      for(const [id,rows] of groups)
        pick.append(option(heading(rows[0])+' · '+rows.length+(rows.length===1?' mention':' mentions'),id));
      const list=el('div','panelMatches');
      const note=el('details','figureValidation');
      note.append(el('summary','','Why check the surrounding text?'));
      para(note,'In a text-only review of 64 physics papers, extending a figure link to the next sentence also linked 9 of 10 unrelated sentences. The reviewer could not decide 15 cases. Here you can read nearby sentences without treating them as evidence.');
      box.append(pick,list,note);
      const visit=()=>{
        list.replaceChildren();
        showSet(groups.get(pick.value),r=>{
          const line=el('article','figureItem');
          line.append(el('b','',heading(r)+' · ¶'+(r.paragraph+1)+' · S'+(r.sentence+1)));
          const reason=r.numberSource?'Only the panel letter appears here. Check the number in the preceding sentence.':
            r.origin==='range'?'The panel falls inside a range. Confirm that the range includes this letter.':
            r.origin==='listed'?'Listed with other panels. Check which observation belongs to this one.':
            r.check?'Numbering follows this file’s label order. Check the compiled figure number.':
            'The reference identifies a place to read. Check the plotted quantity and conditions.';
          para(line,reason,'fine');
          const excerpt=snapshot.figureExcerpts[r.sentence];
          line.append(button(short(excerpt,230),'quotation panelQuote',()=>goto(r)));
          const actions=el('div','figurePrompt');
          actions.append(button('Reference','softButton panelAt',()=>goto(r.reference)));
          if(r.numberSource)actions.append(button('Check number','softButton panelSource',()=>goto(r.numberSource)));
          if(r.caption)actions.append(button('Caption','softButton panelCaption',()=>goto(r.caption)));
          line.append(actions);
          if(!r.caption&&!r.numberSource)para(line,'No unique caption matched this reference.','fine');
          const neighbors=el('div','figurePrompt');
          if(r.before)neighbors.append(button('Read before','link panelBefore',()=>goto(r.before)));
          if(r.after)neighbors.append(button('Read after','link panelAfter',()=>goto(r.after)));
          if(r.before||r.after)line.append(neighbors);
          return line;
        },4,list);
      };
      pick.onchange=visit;visit();
    };
  }
  function figureStatements(){
    const groups=(snapshot.figureReadings||[]).filter(x=>section<0||x.section===section);
    if(!groups.length)return;
    const books=el('details','fieldReading figureStatements');
    books.append(el('summary','','Read figure interpretations · '+groups.length+' paragraph'+(groups.length===1?'':'s')));
    let ready=false;
    books.ontoggle=()=>{
      if(!books.open||ready||!books.isConnected)return;
      ready=true;
      para(books,'Possible readings near a figure reference. Check each link against the panel. Images have not been analyzed.');
      const study=figureReadingStudy;
      const note=el('details','figureValidation');
      note.append(el('summary','','How reliable are these links?'));
      para(note,'In a developer review of '+study.papers+' held-out papers, these clues found '+study.hits+' of '+study.positives+
        ' interpretations and suggested '+study.false+' of '+study.negatives+' other paragraphs. Up to two sentences reached the first conclusion in '+
        study.located+' of '+study.positives+' cases. One ambiguous passage was excluded.');
      books.append(note);
      showSet(groups,group=>{
        const box=el('article','figureItem');
        const name=snapshot.doc.sections[group.section]?.title;
        box.append(el('h4','',short(name||'Text',50)+' · ¶'+(group.paragraph+1)));
        for(const choice of group.choices){
          const refs=choice.references,kind=choice.role;
          const lead=el('div','figurePrompt');
          lead.append(el('b','',kind[0].toUpperCase()+kind.slice(1)+' · S'+(choice.sentence+1)));
          if(choice.focus)lead.append(button(short(sourceText(choice.focus),40),'smallTag figureTerm',()=>goto(choice.focus)));
          box.append(lead);
          const quote=snapshot.figureExcerpts[choice.sentence];
          box.append(button(short(quote,215),'quotation figureStatement',()=>goto(choice)));
          const links=el('div','figurePrompt');
          for(const r of refs.slice(0,6)){
            const name=r.number?'Fig. '+r.number+(r.panel||''):short(r.key,32);
            links.append(button(name+' · S'+(r.sentence+1),'link sourceFigure',()=>goto(r)));
            if(r.caption)links.append(button('Caption','link sourceCaption',()=>goto(r.caption)));
          }
          box.append(links);
          const status=refs.some(r=>r.ambiguous)?'Ambiguous figure number. ':
            refs.every(r=>!r.caption)?'No unique caption linked. ':'';
          para(box,status+choice.review);
        }
        return box;
      },5,books);
    };
    state.append(books);
  }
  function findings(){
    const doc=snapshot.doc;
    const rows=snapshot.checks.findings.filter(r=>r.channel===mode&&(section<0||r.section===section));
    const statuses=mode==='argument'?['review']:['conflict','insufficient','review','supported'];
    const legend=el('div','badges');
    for(const status of statuses){
      const n=rows.filter(r=>r.status===status).length;
      if(!n&&status==='review'&&mode==='evidence')continue;
      const b=button(n+' '+labels[status].toLowerCase(),'badge '+status,()=>{
        filter=filter===status?'':status;anchor=null;renderScience();paint();
      });
      b.disabled=!n;b.setAttribute('aria-pressed',String(filter===status));
      legend.append(b);
    }
    state.append(legend);
    if(mode==='evidence'&&!filter){figureStatements();panelMentions();}
    para(state,mode==='evidence'?'Checks cover explicit comparisons in the text and linked data. Support applies only to the tested relation.':'Review prompts for missing premises and ambiguous links. Necessary repetition can be appropriate.');
    if(rows.some(r=>r.arithmetic)){
      const note=el('details','outlineSection');
      note.append(el('summary','','Check numerical links by hand'));
      para(note,'An equal number can refer to a different experiment. In an earlier developer review of 102 published sentence pairs, 26 of 31 suggested matches were supported. Only 1 of 10 possible conflicts was confirmed. Check the quantity, conditions and comparison in both passages.');
      para(note,'In a second set of 112 papers, 42 of 45 suggested matches had support. All 22 possible discrepancies needed more context. The one conflict identified in that review was missed. Both sets deliberately sampled by outcome.');
      para(note,'In a further 164 pairs, checking the observation moved 23 of 39 alerts to insufficient evidence. All 16 remaining alerts needed more context. Of 57 simulated changes, 27 were flagged, down from 31. A single developer reviewed the pairs. Recall for real contradictions is unknown.');
      para(note,'Open the body statement, check the units and conditions, and inspect nearby sentences before revising a claim.');
      state.append(note);
    }
    const matches=rows.filter(r=>!filter||r.status===filter);
    const comparisons=new Map((snapshot.inspection||[]).map(p=>[p.finding,p]));
    if(!matches.length){
      const empty=el('div','blankState');
      empty.append(el('h3','','No checks to show'));
      para(empty,mode==='evidence'?'Provide headings, numbered captions or a linked data series. Unmatched claims have no verification.':'Open the outline to look for a missing question, mechanism or condition.');
      empty.append(button('Read outline','link',()=>switchMode('outline')));
      if(!host)empty.append(button('Try a sample paper','link',()=>$('study').click()));
      state.append(empty);
    }
    showSet(matches,r=>{
      const card=el('article','research-card '+r.status);
      const s=doc.sentences[r.sentence];
      const name=doc.sections[r.section].title+' · ¶'+(r.paragraph+1)+' · S'+(r.sentence+1);
      const badge=r.arithmetic&&r.status==='supported'?'Numerical match':
        r.arithmetic&&r.status==='conflict'?'Check comparability':labels[r.status];
      const top=row(el('span','badgeText',badge),spacer(),el('span','fine',short(name,43)));
      card.dataset.rule=r.rule;
      const title=button(r.title,'claimTitle',()=>goto(r.anchor));
      const context=button(snippet(s,240),'quotation',()=>goto(s));
      context.title=sourceText(s);
      card.append(top,title,context);
      if(r.arithmetic)para(card,'Numbers only · '+r.arithmetic,'scope');
      if(r.contextReview){
        const review=el('details','contextReview');
        review.append(el('summary','','Why a possible conflict was set aside'));
        para(review,'The numbers triggered a possible conflict. A second check could not establish that they describe one observation. A genuine error can still be present.');
        if(r.contextReview.shared.length){
          para(review,'Shared terms near the readings · compare each occurrence');
          for(const term of r.contextReview.shared){
            const a=term.abstract,b=term.body;
            review.append(row(button('Abstract · '+short(sourceText(a),35),'link',()=>goto(a)),
              button('Body · '+short(sourceText(b),35),'link',()=>goto(b))));
          }
        }
        card.append(review);
      }
      if(r.arithmetic&&r.status==='conflict')
        para(card,'This link may join different measurements. A developer could not confirm any of 16 remaining alerts in 164 pairs. Compare the object and conditions before treating this as a conflict.','caution');
      if(comparisons.has(r.id))card.append(pairView(comparisons.get(r.id)));
      para(card,r.why,'why');
      para(card,r.scope+(r.panel?' · panel '+r.panel:''),'scope');
      const actions=el('div','badges');
      const origin=button('Show claim','softButton',()=>goto(r.anchor));
      actions.append(origin);
      for(const link of r.evidence){
        const b=button(link.label,'softButton evidenceLink',()=>goto(link));
        if(link.external==null)b.title=snippet(link,300);
        actions.append(b);
      }
      if(image&&r.figure&&(image.label===r.figure||image.label===doc.figures.find(x=>x.key===r.figure)?.number))
        actions.append(button('View image','softButton',()=>openData()));
      card.append(actions);
      para(card,r.action,'cue');
      return card;
    });
  }
  function relatedParagraphs(){
    const d=snapshot.doc,study=snapshot.checks.trace;
    const routes=study.routes.filter(r=>section<0||d.paragraphs[r.source].section===section);
    if(!routes.length)return;
    const box=el('details','traceBox');
    box.append(el('summary','','Trace a paragraph across sections'));
    const choose=el('select','sectionChoice');choose.id='tracePick';
    choose.setAttribute('aria-label','Paragraph to trace');
    const view=el('div','routeView');
    const tag=p=>d.sections[p.section].title+' · ¶'+(p.id+1);
    for(const route of routes){
      const p=d.paragraphs[route.source];
      choose.append(option(tag(p)+' · '+snippet(p,55),p.id));
    }
    function load(){
      const route=routes.find(x=>x.source===Number(choose.value));
      const p=d.paragraphs[route.source];
      view.replaceChildren(button('Locate ¶'+(p.id+1),'softButton',()=>goto(p)));
      if(route.unresolved.length)para(view,'Caption missing or ambiguous for '+route.unresolved.join(', ')+'. Check the figure number or label.');
      if(!route.matches.length)para(view,'No clear reference or shared wording in other sections. Try another paragraph or inspect the source.');
      for(const item of route.matches){
        const dest=d.paragraphs[item.target],f=d.figures[item.figure];
        const desc=f?f.kind+' '+f.number+' · ¶'+(dest.id+1):tag(dest);
        const line=el('div','routeLine');
        const how=item.how==='reference'?'Cited '+item.key+(item.panel?' ('+item.panel+')':''):
          item.how==='caption candidate'?'Possible caption · verify figure identity':'Shared wording';
        const link=button(desc+' ↗','link',()=>goto(dest));
        line.append(el('span','fine',how),link,button(snippet(dest,155),'quotation',()=>goto(dest)));
        if(item.words.length)para(line,'Shared terms · '+item.words.join(', '));
        if(item.how==='caption candidate')para(line,'A masked-reference study found 103 correct out of 105 suggestions in 442 papers. With the right caption removed, 36 papers still had a suggestion. This is a search result only.');
        view.append(line);
      }
    }
    choose.onchange=load;
    box.append(choose);
    para(box,'Check the object, conditions and evidence type. Shared terms help find passages and cannot verify a claim.');
    if(study.omitted)para(box,'Showing up to 96 lead paragraphs. '+study.omitted+' others remain in the outline below.');
    box.append(view);
    load();
    state.append(box);
  }
  function readingHistory(){
    const book=readingReference,all=book.overall;
    const count=v=>v[1]?v[0]+'/'+v[1]:'–';
    const wrap=el('details','fieldReading readerStudy');
    wrap.append(el('summary','','How often did the sentence answer the question?'));
    para(wrap,'One developer marked acceptable sentences in '+book.papers+' published papers before running the comparison. A person may read a section differently. No reader comprehension was measured.');
    para(wrap,'First suggestion correct · '+count(all.first)+'. At least one correct among the first three · '+count(all.top3)+'. No suggestion when the excerpt lacked an answer · '+count(all.abstain)+'.');
    const table=el('table','readerOutcomes');
    const heading=el('tr');
    for(const name of ['Question','First','Top 3','Left blank']){
      const th=el('th','',name);th.scope='col';heading.append(th);
    }
    const thead=el('thead'),tbody=el('tbody');thead.append(heading);
    for(const [label,v] of Object.entries(book.prompts)){
      const line=el('tr'),title=el('th','',label);
      title.scope='row';
      line.append(title,el('td','',count(v.first)),el('td','',count(v.top3)),el('td','',count(v.abstain)));
      tbody.append(line);
    }
    table.append(thead,tbody);wrap.append(table);
    para(wrap,'First and Top 3 use answerable questions. Left blank uses unanswered questions. A dash means the test had no such case.');
    para(wrap,'Review proposed causes, baselines and research questions in context. A device name alone cannot explain its operation.','caution');
    state.append(wrap);
  }
  function outline(){
    const d=snapshot.doc;
    if(!d.sections.length){para(state,'Add some prose to create the reading outline.');return;}
    const take=d.sections.filter(s=>section<0||s.id===section);
    const head=el('div','metrics outlineMetrics');
    head.append(quantity('Sections',d.sections.length),quantity('Paragraphs',d.paragraphs.length),quantity('Figures / tables',d.figures.length));
    state.append(head);
    const reader=button('Reader check','softButton',()=>openReader({
      source,prior,section:section<0?null:d.sections[section],el,button,option,spacer,row}));
    reader.id='runReader';
    state.append(row(reader,el('span','fine','Five questions · manual review')));
    figureStatements();
    relatedParagraphs();
    para(state,'Select a question to locate its sentence, or select the clue beneath it. A clue can be misleading. Unlocated questions may still have answers.');
    readingHistory();
    if(d.citations.length)para(state,d.citations.length+' citation links. Source papers were not checked.');
    for(const sec of take){
      const box=el('details','outlineSection');
      box.open=take.length===1||take.length<6&&['abstract','introduction'].includes(sec.kind);
      box.append(el('summary','',sec.title+' · '+words(sec.n)));
      const view=snapshot.checks.map.find(x=>x.section===sec.id);
      const list=el('div','outlineList');
      let loaded=false;
      function fill(){
        if(loaded)return;
        loaded=true;
        const seq=snapshot.sequences?.find(x=>x.section===sec.id);
        if(seq)list.append(sequencePanel(seq,{el,button,para,goto,snippet}));
        if(view)for(const q of view.questions){
          const target=q.ids[0]==null?null:d.sentences[q.ids[0]];
          const b=button('','question',()=>goto(target));
          b.append(el('span','',q.prompt),el('strong','',target?'S'+(target.id+1):'Unlocated'));
          b.disabled=!target;
          if(target)b.title=q.basis[0]+' · '+snippet(target);
          list.append(b);
          const clue=q.clues?.[0];
          if(target&&clue){
            const cue=clue.focus==='cue'?button(q.basis[0],'readingClue',()=>goto(clue)):el('span','readingClue',clue.reason);
            cue.dataset.role=q.role;
            cue.title='Review the complete sentence · '+snippet(target,250);
            if(clue.focus==='cue')cue.setAttribute('aria-label',q.role+' clue · '+q.basis[0]);
            list.append(cue);
          }
          if(q.ids.length>1){
            const alternates=el('div','alternateLines');
            alternates.append(el('span','fine','Also check'));
            for(const id of q.ids.slice(1,3)){
              const s=d.sentences[id],link=button('S'+(id+1),'smallTag',()=>goto(s));
              link.title=q.basis[q.ids.indexOf(id)]+' · '+snippet(s,320);
              link.setAttribute('aria-label',q.role+' · alternative sentence '+(id+1));
              alternates.append(link);
            }
            if(q.ids.length>3){
              const pick=el('select','furtherLines');
              pick.setAttribute('aria-label','More sentences for '+q.role);
              pick.append(option('+'+(q.ids.length-3)+' more',''));
              pick.onfocus=()=>{
                if(pick.options.length>1)return;
                for(const id of q.ids.slice(3))pick.append(option('S'+(id+1)+' · '+snippet(d.sentences[id],52),id));
              };
              pick.onchange=()=>{if(pick.value!=='')goto(d.sentences[Number(pick.value)]);};
              alternates.append(pick);
            }
            list.append(alternates);
          }
        }
        let at=0;
        const more=button('More paragraphs','link',grow);
        function grow(){
          more.remove();
          const end=Math.min(at+24,sec.paragraphs.length);
          for(;at<end;at++){
            const p=d.paragraphs[sec.paragraphs[at]];
            const sub=el('details','outlineParagraph');
            const name=(p.kind==='caption'?'Caption':'¶'+(p.id+1))+' · '+snippet(p,64);
            sub.append(el('summary','',name));
            sub.ontoggle=()=>{
              if(!sub.open||sub.children.length>1)return;
              sub.append(button('Select paragraph','link',()=>goto(p)));
              for(const idx of p.sentences){
                const s=d.sentences[idx],line=el('div','lineItem');
                line.append(button('S'+(idx+1)+'  '+snippet(s,165),'sentenceJump',()=>goto(s)));
                if(s.roles.length)para(line,s.roles.join(' · '));
                const tools=el('div','badges');
                function chip(text,r){
                  const b=button(text,'smallTag',()=>goto(r));b.title=snippet(r,200);tools.append(b);
                }
                for(const q of s.quantities.slice(0,12))chip(snippet(q,22),q);
                for(const c of s.conditions.slice(0,4))chip(snippet(c,36),c);
                if(s.clauses.length>1)s.clauses.forEach((x,i)=>chip('Clause '+(i+1),x));
                for(const id of s.links||[])chip('Related S'+(id+1),d.sentences[id]);
                for(const ref of [...s.refs,...s.citations])chip(ref.key,d.labels.find(x=>x.value===ref.key)||ref);
                line.append(tools);sub.append(line);
              }
            };
            list.append(sub);
          }
          if(at<sec.paragraphs.length)list.append(more);
        }
        grow();
      }
      box.ontoggle=()=>{if(box.open)fill();};
      box.append(list);if(box.open)fill();state.append(box);
    }
  }
  function earlierSelection(range){
    const a=$('oldText');
    if(a.value!==prior||!range||range.start<0||range.end<=range.start||range.end>a.value.length)return;
    // Measure wrapping at the visible text width, including a possible
    // scrollbar. Setting value temporarily would destroy the undo history.
    const m=document.createElement('div');
    const s=getComputedStyle(a);
    for(const k of ['font','lineHeight','letterSpacing','wordSpacing','tabSize','padding','textIndent'])
      m.style[k]=s[k];
    Object.assign(m.style,{boxSizing:'border-box',whiteSpace:'pre-wrap',overflowWrap:'break-word',
      width:a.clientWidth+'px',position:'fixed',left:'-10000px',top:0,visibility:'hidden'});
    const caret=document.createElement('span');
    caret.textContent=prior.slice(range.start,range.end);
    m.append(prior.slice(0,range.start),caret,prior.slice(range.end,Math.min(prior.length,range.end+256)));
    document.body.append(m);
    const at=caret.offsetTop;
    m.remove();
    a.focus({preventScroll:true});
    a.setSelectionRange(range.start,range.end);
    a.scrollTop=Math.max(0,at-a.clientHeight*.3);
    a.scrollIntoView({block:'nearest'});
  }
  function literalChanges(v,event){
    const detail=el('details','revisionPair'),view=snapshot,rev=revision;
    const ready=()=>view===snapshot&&rev===revision&&prior===$('oldText').value&&source===draft.value;
    const n=v.edits.length;
    detail.append(el('summary','',v.skip?'Word comparison unavailable':n+' aligned '+(n===1?'change':'changes')+' · both drafts'));
    if(v.skip){
      para(detail,'This pair exceeds the word comparison limit. Read the full sentences.');
    }else if(!n){
      para(detail,'No separate token difference was found. Check whitespace or formatting.');
    }else{
      if(v.ambiguous)para(detail,'More than one alignment may fit. Check nearby words.','caution');
      para(detail,'Select Earlier or Now to see the exact range. Labels suggest what to verify. They cannot tell who edited the text.');
      showSet(v.edits,e=>{
        const x=el('div','literalChange');
        const type={added:'Added',removed:'Removed',replaced:'Replaced'}[e.type];
        x.append(el('b','',type));
        if(e.prior){
          const words=event.old.slice(e.prior.start-v.previous.start,e.prior.end-v.previous.start);
          x.append(button('Earlier · '+short(words,120),'literalPrior',()=>{if(ready())earlierSelection(e.prior);}));
        }
        if(e.now)x.append(button('Now · '+snippet(e.now,120),'literalNow',()=>{if(ready())goto(e.now);}));
        if(e.checks.length)para(x,'Review '+e.checks.join(' · ').toLowerCase()+'.','scope');
        return x;
      },6,detail);
    }
    return detail;
  }
  function versionComparison(){
    const v=versionView(snapshot.versionPair,settings());
    if(!v)return;
    const card=el('article','research-card versionCheck');
    state.append(card);
    card.append(el('b','','Physics abstracts · Archive only'));
    if(!v.available){
      const message={prior:'Paste a previous draft and choose Compare drafts.',
        missing:'No abstract found. Label each Abstract, or choose Abstract as the document type for two excerpts.',
        multiple:'Choose one complete abstract per draft, up to 360 words each.',
        language:'Choose English prose in both versions.',
        length:'Use 80–360 visible prose words in each complete abstract.',
        scope:'Separate the abstract from other material before comparing.',
        unchanged:'No change to the visible sequence of words. This comparison needs a revised abstract.'};
      para(card,(v.side?(v.side==='prior'?'Earlier':'Current')+' draft · ':'')+message[v.skip],'scope');
      return;
    }
    const view=snapshot,id=revision;
    const ready=()=>snapshot===view&&revision===id&&prior===$('oldText').value&&source===draft.value;
    const inspect=(text,p,old)=>button(text,old?'priorTerm':'currentTerm',()=>{
      if(ready()){if(old)earlierSelection(p);else goto(p);}
    });
    const history=v.history;
    const ratio=x=>x[0]+'/'+x[1]+' ('+(100*x[2]).toFixed(2)+'%)';
    const budget=v.budget==='p05'?'5%':'1%';
    const risk=versionTransfer[v.budget],t=risk.half;
    const cases=a=>a[0]+'/'+a[1];
    const caution=el('div','versionCaution');
    caution.append(el('strong','','Unreliable for newer revisions'));
    para(caution,'At the '+budget+' target, this two-draft score flagged '+cases(t.control)+' natural revisions, '+cases(t.light)+' light AI edits and '+cases(t.rewrite)+' AI rewrites. One developer edited the same quantum physics abstracts both ways.');
    para(caution,'Use the word links to review changes. This score cannot establish AI use.');
    card.append(caution);
    para(card,'Check that both drafts describe the same work. These figures compare your wording with a historical sample.','scope');
    const stats=el('div','versionStats');
    for(const [name,score] of [['With earlier draft',v.paired],['Current only',v.final]]){
      const item=el('div',score.above?'versionAbove':'');
      item.append(el('span','',name),el('strong','',score.above?'Above archive cutoff':'At or below cutoff'));
      item.append(el('span','',displayN(score.raw)+' vs '+displayN(score.cutoff)));
      stats.append(item);
    }
    card.append(stats);
    const change=v.paired.above!==v.final.above?'The earlier draft changes which side of the cutoff you fall on. ':'';
    para(card,change+'Shown separately from the main scan.','scope');
    para(card,'In the older GPABench2 test, '+ratio(history.half.human)+' natural revisions and '+ratio(history.half.polish)+' archived abstracts polished by AI crossed this cutoff.','why');
    const navigation=row(inspect('Earlier · '+v.prior.words+' words',v.prior,true),inspect('Current · '+v.current.words+' words',v.current,false));
    navigation.classList.add('versionLinks');
    card.append(navigation);
    const clues=el('details','revisionPair versionTerms');
    clues.append(el('summary','','Which words affected the score? · '+v.terms.length));
    para(clues,'Each word or pair counts once per draft. Added and removed refer to its presence, regardless of order. Select a word to read its first use. The sign gives its contribution to the two-draft score.','scope');
    if(!v.terms.length)para(clues,'No terms matched this historical word list. A zero score is inconclusive.');
    showSet(v.terms,t=>{
      const box=el('div','versionTerm');
      const head=row(el('b','',t.term),spacer(),el('span','scope',t.status),el('b','',(t.effect>0?'+':'')+t.effect.toFixed(4)));
      box.append(head);
      for(const [old,pieces] of [[true,t.prior],[false,t.current]]){
        if(!pieces.length)continue;
        const links=row(el('span','scope',old?'Earlier':'Current'));
        links.classList.add('versionLinks');
        for(const p of pieces)links.append(inspect((old?prior:source).slice(p.start,p.end),p,old));
        box.append(links);
      }
      return box;
    },6,clues);
    card.append(clues);
    const study=el('details','revisionPair versionHistory');
    study.append(el('summary','','How the comparison works'));
    para(study,'Of the two word sequences, '+v.retained+' words stay in order. '+v.added+' were added and '+v.removed+' removed. Movement can count twice. The fraction changed is '+(v.amount*100).toFixed(1)+'%.');
    para(study,'Current score '+displayN(v.final.raw)+' minus half the earlier score ('+displayN(v.prior.raw)+'). Each version divides its total term weight by the square root of its word count. Each method has its own cutoff.');
    para(study,v.paired.less+' of '+v.paired.referenceCount+' calibration revisions scored strictly lower in the two-draft comparison. This count is not a probability of AI use.');
    para(study,'GPABench2 physics · using only the current abstract, '+ratio(history.final.human)+' revision controls and '+ratio(history.final.polish)+' abstracts polished by AI crossed the cutoff.');
    para(study,'Adding the earlier version gained '+history.gain.tp.gained+' detections and lost '+history.gain.tp.lost+'. It added '+history.gain.fp.gained+' original alerts and removed '+history.gain.fp.lost+'.');
    if(v.budget==='p05')para(study,'When the natural and AI revisions changed similar amounts of text, 7 of 29 natural revisions raised an alert. This small subset may differ from your drafts.','scope');
    para(study,'In the newer quantum sample, using only the current text flagged '+cases(risk.final.control)+' natural revisions, '+cases(risk.final.light)+' light edits and '+cases(risk.final.rewrite)+' rewrites. In a separate computer science study the two-draft comparison flagged '+cases(risk.humanEdited)+' human revisions of published abstracts.','scope');
    para(study,'Controls come from public arXiv versions before November 2022. Natural revisions may include editorial assistance. Other fields, newer writing tools and lightly edited text may behave differently.','scope');
    card.append(study);
  }
  function claimStrength(){
    const r=snapshot.claimStrength;
    if(!r?.changed)return;
    const view=snapshot,rev=revision;
    const ready=()=>view===snapshot&&rev===revision&&prior===$('oldText').value&&source===draft.value;
    const section=el('details','outlineSection claimStrength');
    const n=r.items.length;
    section.append(el('summary','','Check claim strength · '+n+' '+(n===1?'sentence':'sentences')+' · experimental'));
    para(section,'Verify each match. In a targeted review of 60 physics revisions, 12 of 46 prompts matched both the issue and the words a developer marked. No independent physics review. Many changes were missed.','caution');
    para(section,'Found wording to check in '+r.candidates+' of '+r.changed+' changed or added sentences. Matched '+r.compared+' to earlier wording. These prompts concern evidence, regardless of who edited the text.','scope');
    if(r.skipped||r.unmatched||r.ambiguous)
      para(section,'No comparison for '+r.unmatched+' with too little shared text, '+r.ambiguous+' with close alternatives and '+r.skipped+' over the length limit.','scope');
    if(!n)para(section,'No stronger wording identified by these rules. Read the changed sentences for added assumptions, new quantities and shifts in meaning.');
    if(r.items.some(x=>x.alerts.some(a=>a.key==='cause'||a.key==='certainty')))
      para(section,'Causal language needs particular care. In 563 pairs of abstracts and press releases, this check located 22 of 122 increases in causal strength and flagged 16 of 441 other pairs.','scope');
    showSet(r.items,x=>{
      const box=el('article','research-card strengthPair');
      const earlier=short(prior.slice(x.previous.start,x.previous.end),250);
      const left=button('Earlier S'+(x.oldId+1)+' · '+earlier,'strengthOld',()=>{if(ready())earlierSelection(x.previous);});
      const right=button('Now S'+(x.sentence+1)+' · '+snippet(x.current,250),'strengthNew',()=>{if(ready())goto(x.current);});
      box.append(el('b','',x.alerts.map(a=>a.title).join(' · ')));
      para(box,(x.method==='shared terms'?'Possible match outside the sentence alignment':'Aligned sentences')+' · '+x.shared+' shared content '+(x.shared===1?'term':'terms')+'. Check that both passages refer to the same result.','scope');
      box.append(left,right);
      for(const a of x.alerts){
        const links=el('div','row strengthLinks');
        if(a.earlierCue){
          const t=prior.slice(a.earlierCue.start,a.earlierCue.end);
          links.append(button('Earlier · '+short(t,80),'priorCue',()=>{if(ready())earlierSelection(a.earlierCue);}));
        }
        links.append(button('Check “'+snippet(a.cue,80)+'”','currentCue',()=>{if(ready())goto(a.cue);}));
        box.append(links);
        para(box,a.check);
      }
      return box;
    },5,section);
    state.append(section);
  }
  function unchangedContext(){
    const panel=stability(snapshot.sameContext,blocks,{extra:!!extra});
    if(!panel)return;
    const wrap=el('details','outlineSection sameContext');
    wrap.append(el('summary','',panel.items?.length?
      'Window alerts changed around '+panel.items.length+' unchanged '+(panel.items.length===1?'sentence':'sentences'):
      'Check windows around unchanged sentences'));
    state.append(wrap);
    if(panel.disabled){
      para(wrap,panel.disabled==='raw-only'?'Raw-only mode has no alerts to compare.':
        'The earlier draft has no scores from this classifier. Use the offline statistics for both versions to compare windows.');
      return;
    }
    para(wrap,'Matched '+panel.sameSentences+' unique, identical '+(panel.sameSentences===1?'sentence':'sentences')+
      '. Compared '+panel.compared+' of '+words(panel.sameWords)+' in windows with the same length, role and reference.','scope');
    if(panel.ambiguous)para(wrap,'Excluded repeated or inconsistently parsed sentences. Check both drafts manually.','fine');
    if(!panel.compared){
      para(wrap,'No comparable windows. This check needs an exact sentence match and a usable cutoff in each draft.');
      return;
    }
    if(!panel.items.length){
      para(wrap,'None of the comparable words crossed a window cutoff. Other sentences and scores may have changed.');
      return;
    }
    const direction=(n,added)=>n+' unchanged '+(n===1?'word now falls':'words now fall')+
      (added?' inside a flagged window. ':' outside a previously flagged window. ');
    para(wrap,(panel.entered?direction(panel.entered,true):'')+(panel.left?direction(panel.left,false):'')+
      'Scores apply to the surrounding text. Compare both windows before revising.','scope');
    const ready=()=>$('oldText').value===prior&&source===draft.value;
    showSet(panel.items,item=>{
      const box=el('article','research-card revision');
      box.append(el('b','','Earlier S'+(item.oldId+1)+' · Now S'+(item.sentence+1)));
      box.append(button(snippet(item.current,200),'quotation',()=>{if(ready())goto(item.current);}));
      for(const r of item.changes){
        const info=el('div','windowChange');
        info.append(el('b','',r.direction==='entered'?'New window alert':'Window alert cleared'));
        para(info,engines[r.method]+' · '+words(r.windowWords)+' · cutoff '+displayN(r.cutoff),'fine');
        const controls=el('div','windowLinks');
        controls.append(button('Earlier '+displayN(r.old.raw),'softButton',()=>{if(ready())earlierSelection(r.old.at);}),
          button('Now '+displayN(r.current.raw),'softButton',()=>{if(ready())goto(r.current.at);}),
          button('Locate '+words(r.words),'link',()=>{if(ready())goto(r.at);}));
        info.append(controls);box.append(info);
      }
      return box;
    },5,wrap);
  }
  function versions(){
    const r=snapshot.revisions;
    if(!r)return;
    if($('oldText').value!==prior){para(state,'The earlier text changed. Compare again to refresh.');return;}
    versionComparison();
    const c=r.counts;
    para(state,c.revised+' revised · '+c.moved+' moved · '+c.added+' added · '+c.removed+' removed · '+r.unchanged+' unchanged sentences.');
    claimStrength();
    unchangedContext();
    const areas=snapshot.affected;
    if(areas?.items.length){
      const control=el('div','revisionView');
      const caption=el('p','scope');
      const word=button('Changed words','softButton',()=>choose(false));
      const whole=button('Whole sentences','softButton',()=>choose(true));
      const group=row(word,whole);
      group.setAttribute('role','group');
      group.setAttribute('aria-label','Revision highlights');
      function select(){
        word.setAttribute('aria-pressed',String(!fullChanges));
        whole.setAttribute('aria-pressed',String(fullChanges));
        caption.textContent=fullChanges
          ?words(areas.review)+' in '+areas.items.length+' affected '+(areas.items.length===1?'sentence':'sentences')+'. Includes retained wording.'+(areas.unaligned?' Words with no matched sentence · '+areas.unaligned+'.':'')+' Check the adjoining lines.'
          :words(areas.changed)+' marked in this draft. Try whole sentences to see retained terms and edits that only removed words.';
      }
      function choose(value){
        fullChanges=value;anchor=null;$('goSource').hidden=true;select();paint();
      }
      select();control.append(group,caption);
      const help=el('details','revisionLimits');
      help.append(el('summary','','How much extra text is included?'));
      para(help,'On 208 historical revision pairs from 150 papers, whole sentences covered 99.8% of words in manually linked changed sentences, compared with 41.3% for word marks. They included 0.97% of unchanged words in the comparison, up from 0.25%.');
      para(help,'In unchanged sentences next to a change, 4.84% of words were included. Boundaries and matches can be wrong, especially around splits and merges. These marks cannot tell who edited the draft.');
      control.append(help);state.append(control);
    }
    para(state,'Similarity matches can be ambiguous. Verify the corresponding lines, especially when a sentence was split or merged.');
    if(r.suggestions?.length){
      const extras=el('details','outlineSection');
      extras.append(el('summary','','Possible splits & merges · '+r.suggestions.length));
      para(extras,'These additional links use matching phrases in neighbouring sentences. Counts above refer to primary matches. A link says nothing about who made the change.');
      showSet(r.suggestions,v=>{
        const box=el('article','research-card revision');
        box.append(el('b','',v.type==='split'?'One earlier sentence may now be two':'Two earlier sentences may now be one'));
        const oldLines=[[v.oldId,v.old]];
        if(v.before)oldLines.push([v.neighbor,v.before]);
        for(const [id,line] of oldLines.sort((a,b)=>a[0]-b[0]))box.append(el('blockquote','oldLine','Earlier S'+(id+1)+' · '+short(line,260)));
        const ranges=[[v.sentence,v]];
        if(v.related)ranges.push([v.neighbor,v.related]);
        for(const [id,line] of ranges.sort((a,b)=>a[0]-b[0]))
          box.append(button('Now S'+(id+1)+' · '+snippet(line,180),'quotation',()=>goto(line)));
        return box;
      },8,extras);
      state.append(extras);
    }
    const detail=new Map((snapshot.revisionFocus?.items||[]).map(x=>[x.event,x]));
    if(detail.size){
      const matched=[...detail.values()].filter(x=>!x.skip&&x.edits.length).length;
      para(state,'Both drafts · '+matched+' of '+detail.size+' revised sentence pairs have aligned word changes. Check added and removed sentences separately.','scope');
    }
    showSet(r.events,(event,index)=>{
      const box=el('article','research-card revision');
      box.append(el('b','',event.type.charAt(0).toUpperCase()+event.type.slice(1)+(event.moved&&event.type==='revised'?' · reordered':'')));
      if(event.old)box.append(el('blockquote','oldLine',short(event.old,260)));
      if(event.method&&event.type==='revised')para(box,'Earlier S'+(event.oldId+1)+' · matched by '+event.method+'.','scope');
      if(event.sentence!=null)box.append(button(snippet(event,260),'quotation',()=>goto(event)));
      if(event.checks.length)para(box,'Check '+event.checks.join(' · ').toLowerCase()+'.','caution');
      const tags=el('div','badges');
      for(const range of event.changes.slice(0,10))tags.append(button(snippet(range,40),'smallTag',()=>goto(range)));
      if(detail.has(index))box.append(literalChanges(detail.get(index),event));
      box.append(tags);
      return box;
    });
  }
  function renderScience(){
    if(!snapshot)return;
    for(const b of document.querySelectorAll('[data-science]'))b.setAttribute('aria-pressed',String(b.dataset.science===mode));
    $('scienceTitle').textContent={evidence:'Claim checks',argument:'Argument & flow',outline:'Reading map',versions:'Draft changes'}[mode];
    $('attach').hidden=mode!=='evidence';
    $('exportScience').disabled=!source.trim();
    $('attached').hidden=mode!=='evidence'||(!data.length&&!image);
    $('attached').textContent=data.length+' series linked'+(image?' · '+image.label+' image for manual review':'')+'. Verify that the data match this revision.';
    $('prior').hidden=mode!=='versions';
    state.replaceChildren();
    if(mode!=='versions')displaySection();
    if(mode==='outline')outline();else if(mode==='versions')versions();else findings();
  }
  function switchMode(next){
    mode=next;anchor=null;filter='';
    renderScience();paint();$('scroller').scrollTop=0;
  }

  function openData(seriesId,point){
    $('dataStatus').textContent='';
    const box=$('dataPreview');
    box.replaceChildren();
    const picked=data.find(x=>x.id===seriesId);
    $('seriesControls').open=!picked;
    if(picked){
      const head=el('h3','',picked.figure+' '+picked.panel+' · '+(picked.series||picked.yLabel||'Data'));
      const title=row(head,spacer());
      if(data.length>1)title.append(button('All series','link',()=>openData()));
      box.append(title);
      para(box,'Horizontal axis '+(picked.xLabel||'x')+' '+picked.xUnit+' '+picked.xScale+' · '+(picked.yAxis?picked.yAxis+' y-axis ':'Vertical axis ')+(picked.yLabel||'y')+' '+picked.yUnit+' '+picked.yScale);
      const legend=[picked.color,picked.marker==='none'?'no markers':picked.marker&&picked.marker+' markers',picked.lineStyle&&picked.lineStyle+' line'].filter(Boolean);
      if(legend.length)para(box,'Source legend · '+legend.join(' · '),'sourceLegend');
      if(picked.source||picked.condition)para(box,[picked.source,picked.condition].filter(Boolean).join(' · '));
      plot(box,picked,{el,button},point);
    }else for(const x of data)box.append(button(x.figure+' '+x.panel+' · '+(x.series||x.yLabel||'Values')+(x.yAxis?' · '+x.yAxis+' axis':'')+' · '+x.points.length+' points','link',()=>openData(x.id)));
    if(!dialog.open)dialog.showModal();
    box.scrollTop=0;
    if(picked)box.scrollIntoView({block:'nearest'});
  }
  $('attach').onclick=()=>openData();
  $('selectSeries').onclick=()=>$('seriesFile').click();
  $('demoData').onclick=()=>{$('seriesInput').value=require('figureExample');$('dataStatus').textContent='Fictional data for the example paper. Select Check data to use it.';};
  function inputFile(id,limit,apply,report=toast){
    $(id).onchange=async()=>{
      const file=$(id).files[0];
      if(!file)return;
      const token=++readId;
      $(id).value='';
      try{
        if(file.size>limit)throw Error('This file is too large.');
        const raw=await file.text();
        if(token!==readId)return;
        if(raw.includes('\0'))throw Error('Choose a UTF-8 text file.');
        await apply(raw.replace(/\r\n?/g,'\n'));
      }catch(e){if(token===readId)report(e.message);}
    };
  }
  inputFile('seriesFile',4_000_000,s=>{$('seriesInput').value=s;$('dataStatus').textContent='Ready to check. Choose Check data to replace the active series.';},m=>$('dataStatus').textContent=m);
  $('useSeries').onclick=()=>{
    try{
      data=parseData($('seriesInput').value);
      dialog.close();filter='';section=-1;refresh();
      toast('Linked '+data.length+' local series.');
    }catch(error){$('dataStatus').textContent=error.message+(data.length?' Existing series unchanged.':'');}
  };
  $('attachImage').onclick=()=>$('imageFile').click();
  $('imageFile').onchange=async()=>{
    const file=$('imageFile').files[0],label=$('imageLabel').value.trim();
    $('imageFile').value='';
    if(!file)return;
    if(!label||!['image/png','image/jpeg'].includes(file.type)||file.size>8_000_000){
      $('dataStatus').textContent='Enter a figure label and choose a PNG or JPEG up to 8 MB.';return;
    }
    const reader=new FileReader(),token=++readId;
    reader.onload=()=>{
      if(token!==readId)return;
      const img=el('img','figurePreview');
      img.alt='Manual reference for '+label;
      img.onload=()=>{
        if(token!==readId)return;
        image={label};
        $('imagePreview').replaceChildren(el('strong','',label+' · manual inspection'),img);
        $('dataStatus').textContent='Image attached locally. Verify the link and values visually.';
        renderScience();
      };
      img.onerror=()=>{$('dataStatus').textContent='Could not read this image.';};
      img.src=reader.result;
    };
    reader.readAsDataURL(file);
  };
  $('forgetData').onclick=()=>{
    readId++;image=null;data=[];$('seriesInput').value=$('imageLabel').value='';
    $('dataPreview').replaceChildren();$('imagePreview').replaceChildren();dialog.close();refresh();
    toast('Local evidence removed.');
  };
  $('comparePrior').onclick=()=>{prior=$('oldText').value;refresh();};
  $('withVersions').onchange=()=>{prior=$('oldText').value;refresh();};
  $('clearPrior').onclick=()=>{fullChanges=false;$('withVersions').checked=false;prior=$('oldText').value='';refresh();};
  $('choosePrior').onclick=()=>$('previousFile').click();
  $('oldText').oninput=()=>{
    if(!snapshot)return;
    if(mode==='versions'){
      anchor=null;$('goSource').hidden=true;renderScience();paint();
    }
  };
  inputFile('previousFile',2000000,s=>{$('oldText').value=s;prior=$('oldText').value;refresh();});
  for(const b of document.querySelectorAll('[data-close]'))b.onclick=()=>$(b.dataset.close).close();
  for(const b of document.querySelectorAll('[data-science]'))b.onclick=()=>switchMode(b.dataset.science);
  $('goSource').onclick=()=>{if(host&&anchor&&sourceReady())host.postMessage({action:'revealSource',from:anchor.start,to:anchor.end});};
  for(const [id,value] of [['asAbstract','abstract'],['asIntro','introduction']]){
    $(id).onclick=()=>{
      $('profile').value=value;
      $('profile').onchange();
      $('profile').focus({preventScroll:true});
    };
  }
  $('profile').onchange=()=>{
    const lock=$('profile').value==='figure-summary';
    if(!$('rawOnly').disabled)rawPreference=$('rawOnly').checked;
    $('rawOnly').checked=lock||rawPreference;
    $('rawOnly').disabled=lock;
    section=-1;
    $('rawOnly').onchange();
  };
  $('rawOnly').onchange=()=>{
    discard();
    if($('rawOnly').checked){
      $('withVersions').checked=$('withParagraphs').checked=$('withContext').checked=$('withNotes').checked=$('withTargets').checked=false;
      targetMap=null;targetIndex=-1;
    }
    refresh();
  };
  $('subject').onchange=$('withNotes').onchange=$('bodyMetric').onchange=$('abstractMetric').onchange=$('domain').onchange=$('budget').onchange=()=>{
    if(anchor?.noteTarget){anchor=null;$('goSource').hidden=true;}
    if($('domain').value==='general')$('withVersions').checked=$('withNotes').checked=false;
    renderOverview();
    markUp();
  };
  $('withTargets').onchange=()=>{
    anchor=null;targetIndex=-1;
    if($('withTargets').checked)detail.hidden=true;
    refresh();
  };
  $('withContext').onchange=()=>{
    const outdated=!!(task||extra);
    discard();
    status(outdated?'Context settings changed. Recompute local classifier scores for these windows.':'');
    const focus=snapshot?.blocks.find(b=>b.ref==='abstract');
    if(focus)inspect(focus.id);else renderOverview();
  };
  $('openWindows').onclick=()=>{
    if(detail.hidden){inspect(flagged[0]?.id??index);return;}
    detail.hidden=true;anchor=null;$('goSource').hidden=true;renderOverview();show('detector');
  };

  const requestParagraphs=()=>$('localEngine').value==='desklib'&&$('withParagraphs').checked&&!$('rawOnly').checked;
  const requestPlan=()=>prepareLocal(snapshot,source,{
    neighborhood:$('withContext').checked,paragraphs:requestParagraphs(),flow:$('withFlow').checked,sentenceEffects:$('withSentenceScores').checked});
  function describeSentences(){
    const hint=$('sentenceHint');
    if(!($('withSentenceScores').checked||$('withFlow').checked)||!snapshot||source!==draft.value){
      hint.textContent='Run extra local checks with each eligible sentence left out. No sentence verdicts.';
      return;
    }
    const plan=requestPlan();
    try{localPayload(plan);}catch(e){hint.textContent=e.message;return;}
    const n=plan.texts.length-plan.original;
    hint.textContent=plan.original+' original '+(plan.original===1?'input':'inputs')+' + '+n+
      ' extra. '+(plan.tables?'Omissions require 6 words per sentence and 30 left. ':'')+'Only the original windows affect highlights.';
  }
  const sentenceWindow=()=>!extra&&!detail.hidden&&detail.querySelector('.sentenceMenu[open] .scoreChanges')?blocks[index]?.id:undefined;
  let reportEpoch=0;
  const resetPreview=()=>{
    reportEpoch++;
    $('textPreview').open=false;
    $('reviewPreview').textContent='';
  };
  $('reviewExport').addEventListener('close',resetPreview);
  function openReport(){
    if(!snapshot||source!==draft.value||task)return toast('Wait for this revision to finish.');
    if($('oldText').value!==prior)return toast('Compare or clear the earlier draft in Versions before exporting.');
    const tag=extra?engines[extra.engine]:'Offline statistics';
    $('exportSummary').textContent=tag+' · '+snapshot.doc.words+' words · '+snapshot.checks.findings.length+' scientific review items.'+(sourceMap()?' Includes relative project filenames and positions.':'');
    if(sentenceWindow()!=null)$('exportSummary').textContent+=' Includes sentence changes for window '+(index+1)+'.';
    if(extra?.comparisons)$('exportSummary').textContent+=' Includes all measured sentence changes and skipped rows.';
    resetPreview();
    $('reviewExport').showModal();
  }
  $('exportScience').onclick=openReport;
  $('saveReview').onclick=()=>exportReview('json');
  $('saveTextReview').onclick=()=>exportReview('text');
  $('textPreview').ontoggle=()=>{
    if($('textPreview').open&&$('reviewExport').open){
      $('reviewPreview').textContent='Preparing the review…';
      exportReview('preview');
    }
  };
  async function exportReview(kind){
    const dialog=$('reviewExport'),token=revision,view=snapshot,selection=blocks;
    if(!dialog.open||!view||source!==draft.value||task||$('oldText').value!==prior)return;
    const epoch=reportEpoch,preview=kind==='preview',plain=kind==='text';
    if(!preview)$('saveReview').disabled=$('saveTextReview').disabled=true;
    try{
      const fingerprints=await inputDigests(source,prior,data);
      if(epoch!==reportEpoch||!dialog.open||revision!==token||view!==snapshot||blocks!==selection||source!==draft.value||$('oldText').value!==prior)return;
      const report=createReport({source,result:snapshot,data,blocks,options:{...settings(),prior,profile:$('profile').value,sentenceWindow:sentenceWindow()},
          fingerprints,extra,imported:!host&&!!extra,project:sourceMap()});
      if(preview){
        if($('textPreview').open)$('reviewPreview').textContent=textReview(report);
        return;
      }
      dialog.close();
      const json=host||!plain?JSON.stringify(report,null,2)+'\n':null;
      if(host){
        if(json.length>16_000_000)return toast('Use the CLI to export reports over 16 MB.');
        host.postMessage(plain?{action:'saveReview',json,format:'text'}:{action:'saveReview',json});
        return;
      }
      const link=el('a');
      link.download='paper-lens-review-'+fingerprints.draft.slice(0,10)+(plain?'.txt':'.json');
      link.href=URL.createObjectURL(new Blob([plain?textReview(report):json],{type:plain?'text/plain;charset=utf-8':'application/json'}));
      link.click();
      setTimeout(()=>URL.revokeObjectURL(link.href),1500);
      toast('Review exported. Keep the file private.');
    }catch{
      dialog.close();
      toast('Report unavailable. Check local fingerprint support or use the CLI.');
    }finally{if(!preview)$('saveReview').disabled=$('saveTextReview').disabled=false;}
  }
  function localResult(input,plan,engine){
    if(!snapshot||source!==draft.value)return;
    const result=readLocal(plan,input,engine);
    const {paragraphs}=plan;
    scan(snapshot.blocks,result,{...settings(),paragraphs});
    extra={...result,paragraphs};
    paragraphId=-1;
    if(paragraphs)detail.hidden=true;
    const timing=Number.isFinite(result.seconds)?' · '+result.seconds.toFixed(2)+' s inference':'';
    status('Local scores · '+result.device.toUpperCase()+' '+result.precision+timing+'. Archive highlights remain separate.');
    renderOverview();
    localDialog.close();
    if(paragraphs){$('paragraphView').scrollIntoView({block:'start'});return;}
    inspect(blocks.find(b=>b.neighborhood)?.id??blocks.find(b=>b.check?.above)?.id??0);
  }
  $('hostLocal').hidden=!host;
  $('fileLocal').hidden=!!host;
  $('openLocal').onclick=()=>{status(statusMessage);describeSentences();localDialog.showModal();};
  $('withFlow').onchange=$('withSentenceScores').onchange=$('withParagraphs').onchange=describeSentences;
  $('localEngine').onchange=()=>{
    paragraphControl();
    describeSentences();
    $('fileCommand').textContent='python scripts/score_file.py '+$('localEngine').value+' draft.paper-lens-input.json';
  };
  $('runDeep').onclick=()=>{
    if(!host||task||paused||source!==draft.value)return;
    const plan=requestPlan();
    try{localPayload(plan);}catch(e){return status(e.message);}
    task={id:++sequence,revision,plan,engine:$('localEngine').value};
    status('Checking '+plan.texts.length+' inputs locally. First use can take around 20 seconds.');
    host.postMessage({action:'scoreLocal',id:task.id,texts:plan.texts,primary:plan.primary,engine:task.engine});
    renderOverview();
  };
  $('stopDeep').onclick=()=>{cancel();status('Local check cancelled.');renderOverview();};
  $('clearScores').onclick=()=>{cancel();extra=null;status('');renderOverview();paint();localDialog.close();};
  $('exportWindows').onclick=()=>{
    if(source!==draft.value)return;
    let payload;
    try{payload=localPayload(requestPlan());}catch(e){return status(e.message);}
    const blob=new Blob([JSON.stringify(payload)],{type:'application/json'});
    const link=el('a');
    link.download='draft.paper-lens-input.json';
    link.href=URL.createObjectURL(blob);link.click();setTimeout(()=>URL.revokeObjectURL(link.href),1500);
    status('Exported prose for local scoring. Delete that file when you finish.');
  };
  inputFile('scoreFile',1500000,async raw=>{
    if(!snapshot||source!==draft.value)throw Error('Wait for the current draft to finish.');
    const token=revision,plan=requestPlan(),engine=$('localEngine').value;
    const {texts}=localPayload(plan);
    let obj;
    try{obj=JSON.parse(raw);}catch{throw Error('Select a valid Paper Lens score file.');}
    if(!globalThis.crypto?.subtle)throw Error('This browser cannot validate score files.');
    const hash=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(JSON.stringify(texts)))),b=>b.toString(16).padStart(2,'0')).join('');
    if(token!==revision||!!plan.flow!==$('withFlow').checked||plan.paragraphs!==requestParagraphs()||!!plan.tables!==$('withSentenceScores').checked||
       engine!==$('localEngine').value||obj?.schema!=='paper-lens-scores/2'||hash!==obj.fingerprint||!['cpu','cuda'].includes(obj.device)||!['fp16','fp32'].includes(obj.precision))
      throw Error('These scores do not match the current windows. Export and score the latest draft.');
    localResult(obj,plan,engine);
    status('Imported local result · '+obj.device.toUpperCase()+' '+obj.precision+'. Window text matched. File origin is unverified.');
  },status);
  $('loadScores').onclick=()=>$('scoreFile').click();
  function message(msg){
    if(msg.action==='stale'){paused=true;discard();$('goSource').hidden=true;return;}
    if(!task||msg.id!==task.id||task.revision!==revision||source!==draft.value)return;
    const {plan,engine}=task;
    task=null;
    if(msg.action==='localError'){status(msg.error);renderOverview();return;}
    try{localResult(msg.result,plan,engine);}catch(e){status(e.message);renderOverview();}
  }
  function pageChanged(){
    anchor=null;$('goSource').hidden=true;
    if(activePage()==='science')renderScience();
  }
  return {options,apply,message,paint,pageChanged,discard,reset,locate,inspecting:()=>!$('researchPanel').hidden};
}
module.exports={create};
