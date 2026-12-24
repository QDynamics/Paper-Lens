'use strict';
// No answers or individual reading times are sent to a host, serialized, or
// reused by the engines. The user can record an aggregate result separately.
const audiences={
  field:['Specialist','Which physical process links the method to the measured or predicted signal?'],
  neighbor:['Scientist in a related field','How does the method work? Explain technical terms that matter to the explanation.'],
  learner:['New to this field','What changes in the system, and why would that change help answer the question?']
};
function questions(audience,kind){
  const why=audiences[audience][1];
  if(kind==='figure'||kind==='caption')return [
    'What do the two axes represent? Give the units if they are stated.',
    'Which panel, series or control defines the comparison?',
    'What trend or difference is visible? Include a magnitude and uncertainty if available.',
    'Which interpretation is proposed? What else could account for the trend?',
    'Which conditions limit the comparison?'];
  if(kind==='introduction')return [
    'What could earlier work establish?', 'Which question or ambiguity remains?',
    'What is the new physical idea?',why,'Which constraint or assumption makes the difference?'];
  return ['What question does the study address?','What method or comparison did the authors use?',why,
    'What is the main result? Name the baseline and a magnitude if given.',
    'Under what conditions does the result hold? What remains unresolved?'];
}
function openReader({source,prior,section,el,button,option,spacer,row}){
  if(!source.trim()||document.getElementById('readerCheck'))return;
  const scope=section?source.slice(section.start,section.end):source;
  const dialog=el('dialog');
  dialog.id='readerCheck';
  dialog.setAttribute('aria-labelledby','checkTitle');
  const heading=el('h2','','Reader check');heading.id='checkTitle';
  const quit=button('End & clear','link',()=>dialog.close());
  const body=el('div','readerBody');
  dialog.append(row(heading,spacer(),quit),body);
  const info=s=>el('p','fine',s);
  const audience=el('select');audience.id='readerAudience';
  audience.setAttribute('aria-label','Reader background');
  for(const [key,labels] of Object.entries(audiences))audience.append(option(labels[0],key));
  const random=el('input');random.type='checkbox';random.id='assignReader';
  const compare=!section&&!!prior.trim()&&prior.trim()!==source.trim();
  const label=el('label','readerOption');
  label.append(random,el('span','','Randomly choose the current or earlier draft. Reveal the version after review.'));
  const note=compare?label:info(section?'Select all sections to compare two complete versions.':'For a two-version trial, load a different draft in Versions first.');
  body.append(el('p','',section?'Read the selected section · '+section.title:'Read the full draft.'),
    info('After reading, answer five questions without the text. The timer records elapsed time, including breaks. No time limit.'),
    audience,note,info('Use one version per reader. Keep the screen private. Closing clears answers and timings from the app. Reports do not include them.'),
    button('Start reading','primary',begin));
  let selection,started,answered,part,assigned,readingTime,items=[],prompts=[];
  function startOver(){
    dialog.scrollTop=0;
    body.replaceChildren();
  }
  function seconds(t){return (t/1000).toFixed(1)+' s';}
  function excerpt(){
    const page=el('div','readerText',selection);
    page.tabIndex=0;
    return page;
  }
  function begin(){
    assigned=compare&&random.checked;
    part=assigned?(crypto.getRandomValues(new Uint8Array(1))[0]&1):0;
    selection=part?prior:scope;
    prompts=questions(audience.value,section?.kind);
    startOver();
    const page=excerpt();
    const ready=button('Hide text & answer','primary',()=>{
      readingTime=performance.now()-started;
      ask();
    });
    body.append(info(audiences[audience.value][0]+' · Read until you are ready to explain the passage.'),page,ready);
    page.focus();
    started=performance.now();
  }
  function ask(){
    startOver();
    const prompt=prompts[items.length];
    const input=el('textarea');input.id='readerAnswer';input.maxLength=2400;
    input.autocomplete='off';input.spellcheck=false;input.rows=5;
    const label=el('label','',prompt);label.htmlFor=input.id;
    const submit=button(items.length<4?'Next question':'Review answers','primary',()=>record(input.value.trim()));
    submit.disabled=true;
    input.oninput=()=>{submit.disabled=!input.value.trim();};
    function record(answer){
      items.push({prompt,answer,elapsed:performance.now()-answered});
      if(items.length<prompts.length)ask();else review();
    }
    body.append(info('Question '+(items.length+1)+' of '+prompts.length),label,input,
      row(button('Could not tell','softButton',()=>record('')),spacer(),submit));
    input.focus();
    answered=performance.now();
  }
  function review(){
    startOver();
    const total=items.reduce((t,x)=>t+x.elapsed,0);
    const warning=el('div','readerTotals');
    const picks=[];
    const update=()=>{
      const rated=picks.filter(x=>x.value!=='');
      warning.textContent=rated.length+' of 5 reviewed · '+rated.reduce((n,x)=>n+Number(x.value),0)+' points'+(rated.length===5?' out of 10':' so far');
    };
    const source=el('details');source.append(el('summary','','Reopen the text for review'),excerpt());
    body.append(el('p','',audiences[audience.value][0]+' · '+seconds(readingTime)+' reading · '+seconds(total)+' answering'),
      info('A person familiar with the study should compare each answer with a prepared key. Mark missing information separately from a misunderstanding. There is no automatic grade.'),source);
    for(const [i,item] of items.entries()){
      const pick=el('select');pick.setAttribute('aria-label','Human rating for question '+(i+1));
      for(const [v,tag] of [['','Unrated'],['0','0 · Incorrect or missing'],['1','1 · Partial'],['2','2 · Complete']])pick.append(option(tag,v));
      pick.onchange=update;
      picks.push(pick);
      const entry=el('div','readerEntry');
      entry.append(el('strong','',item.prompt),el('p','readerResponse',item.answer||'Could not tell'),
        row(info(seconds(item.elapsed)),spacer(),pick));
      body.append(entry);
    }
    body.append(warning);
    update();
    if(assigned){
      const reveal=button('Reveal version','softButton',()=>reveal.replaceWith(el('strong','',part?'Earlier draft':'Current draft')));
      body.append(reveal);
    }
    body.append(info('Record any aggregate totals you need before closing. One attempt cannot establish a readability improvement.'));
  }
  dialog.addEventListener('close',()=>{
    items.length=0;selection='';source='';prior='';
    body.replaceChildren();dialog.remove();
  },{once:true});
  document.body.append(dialog);
  dialog.showModal();
}
module.exports={openReader,questions};
