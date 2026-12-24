'use strict';
const {studyInfo}=require('../lib/abstract-roles');
const prompts={
  Background:'What was already known? Separate the prior observation from the problem that remains.',
  Objective:'What question is this study designed to answer? Check whether the results return to it.',
  Method:'What was done, and on which system? A description of an apparatus may also contain a result.',
  Result:'What changed, relative to what, and under which conditions? Locate the supporting measurement or argument.',
  Other:'Is this an outlook, a resource statement or a fragment of a reference? Check the sentence boundary.'
};
const explain={wording:'Words and phrases',tags:'Local cues',position:'Position',neighbours:'Nearby sentences',prior:'Role frequency'};
function sequencePanel(group,{el,button,para,goto,snippet}){
  const box=el('details','abstractRoles');
  const label=group.skip?'Outside reference':group.offered+' of '+group.total+' labelled';
  box.append(el('summary','','Sentence roles · '+label));
  if(group.skip){para(box,group.skip);return box;}
  para(box,'Compare the order of ideas with computer science abstracts. Select a sentence to see a second reading. A low margin leaves the role open.','scope');
  const rail=el('div','roleRail');
  rail.setAttribute('role','group');
  rail.setAttribute('aria-label','Sentence order');
  const detail=el('article','roleDetail');
  const controls=group.items.map((t,i)=>{
    const title='S'+(t.sentence+1)+' · '+(t.role||'Open');
    const b=button('','roleMark '+(t.role?'role'+t.role:'roleOpen'),()=>select(i));
    b.append(el('span','','S'+(t.sentence+1)),el('b','',t.role||'Open'));
    b.title=title+' · '+snippet(t,165);
    b.setAttribute('aria-label',title);
    rail.append(b);
    return b;
  });
  function select(i){
    const t=group.items[i];
    for(const [j,ctrl] of controls.entries())ctrl.setAttribute('aria-pressed',String(i===j));
    const title=t.role?t.role+' · also check '+t.alternative.toLowerCase():'Open · '+t.leading+' or '+t.alternative.toLowerCase();
    detail.replaceChildren(el('strong','',title));
    const quote=button(snippet(t,280),'quotation roleSentence',()=>goto(t));
    quote.title='Select sentence '+(t.sentence+1)+' in the draft';
    detail.append(quote);
    if(t.role)para(detail,prompts[t.role]);
    else para(detail,'There is little separation between these readings. A sentence may do both jobs.');
    const why=el('details','roleWhy');
    why.append(el('summary','','Why these roles?'));
    if(t.clue){
      why.append(button('Wording · “'+snippet(t.clue,55)+'”','rolePhrase',()=>goto(t.clue)));
      para(why,'This expression contributed to the comparison. Frequent words can be misleading.','scope');
    }
    para(why,'Position alone suggests '+t.positionOnly.toLowerCase()+'. The table compares '+t.leading.toLowerCase()+' with '+t.alternative.toLowerCase()+'. Positive values favour the first reading. No value is a probability.');
    const table=el('dl','roleTable');
    for(const [k,name] of Object.entries(explain)){
      const v=t.contributions[k];
      table.append(el('dt','',name),el('dd','',(v>0?'+':'')+v.toFixed(2)));
    }
    table.append(el('dt','','Margin'),el('dd','',t.margin.toFixed(2)));
    why.append(table);
    para(why,'Roles below a margin of '+studyInfo.margin+' remain open. The margin uses the best sequence for each candidate. Rounding may affect the sum.','scope');
    if(t.tags.length)para(why,'Local cues · '+t.tags.join(' · '),'scope');
    detail.append(why);
  }
  select(0);
  box.append(rail,detail);
  const q=studyInfo.physics,test=studyInfo.test;
  para(box,'Physics transfer was limited. In '+q.papers+' quantum abstracts, '+q.correct+' of '+q.offered+' labels agreed with one developer. '+(q.sentences-q.offered)+' sentences were left open. Check methods and findings together.','caution');
  const study=el('details','roleWhy');
  study.append(el('summary','','What was tested?'));
  para(study,'Reference · '+studyInfo.training.toLocaleString('en-US')+' computer science abstracts. On '+test.papers+' separate abstracts, '+test.correct+' of '+test.offered+' labels matched the published annotations after mapping the parsed text back to '+test.sentences.toLocaleString('en-US')+' original sentences. One abstract was skipped after its sentences merged.');
  para(study,'In the physics check, forcing a choice for every sentence labelled '+q.forcedResultAsMethod+' of '+q.result+' results as methods. These labels cannot identify an author or establish comprehension. There is no required order.');
  box.append(study);
  return box;
}
module.exports={sequencePanel};
