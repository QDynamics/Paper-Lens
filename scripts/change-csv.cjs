'use strict';
// The page and the read-only extension bridge share these column names and validation.
// No filenames, excerpts, free text or column formulas may reach the clipboard.
const states=['not_aligned','entered','left','both_above','both_below','not_comparable'];
const reasons=['unmatched','repeat','characters','conflict','missing','section','method','reference','length','context','repeat_score','same_input'];
const header='start_utf16,end_utf16,first_word,after_word,old_start_utf16,old_end_utf16,old_first_word,old_after_word,match_length,change,comparison,current_window,current_engine,current_state,current_raw,current_cutoff,old_window,old_engine,old_state,old_raw,old_cutoff,reference,budget';
const none=['','','no-window','',''];
const number=s=>/^(?:0|[1-9][0-9]{0,6})$/.test(s);
const decimal=s=>s.length<=32&&/^-?\d+(?:\.\d+)?(?:e[+-]?\d+)?$/.test(s)&&Number.isFinite(Number(s));
function range(v){
  return v.every(number)&&+v[0]<+v[1]&&+v[1]<=2000000&&+v[2]<+v[3]&&+v[3]<=100000;
}
function reading([id,method,state,x,t]){
  if(state==='no-window')return id===''&&method===''&&x===''&&t==='';
  if(!number(id)||+id>=100000)return false;
  if(state==='unsupported-language')return method===''&&x===''&&t==='';
  if(!['contrast','rank','edits','cross','combined','shift','luca','desklib'].includes(method)||!decimal(x))return false;
  if(state==='clipped'||state==='no-reference')return t==='';
  return decimal(t)&&state===(Number(x)>Number(t)?'above':'at-or-below');
}
function checkTable(value){
  if(typeof value!=='string'||value.length>32000000||!value.startsWith(header+'\r\n')||!value.endsWith('\r\n'))return false;
  const rows=value.slice(header.length+2,-2).split('\r\n');
  if(!rows.length||rows.length>100000)return false;
  let word=0,last=0;
  for(const line of rows){
    const v=line.split(',');
    if(v.length!==23||!range(v.slice(0,4))||+v[0]<last||+v[2]!==word||
       !['6','10','18'].includes(v[8])||!states.includes(v[9])||!reasons.includes(v[10])||
       !reading(v.slice(11,16))||!reading(v.slice(16,21))||
       !['physics','general'].includes(v[21])||!['p01','p05'].includes(v[22]))return false;
    const old=v.slice(4,8);
    if(v[9]===states[0]){
      if(old.some(Boolean)||v[18]!=='no-window'||reasons.indexOf(v[10])>3)return false;
    }else{
      if(!range(old)||+old[3]-old[2]!==+v[3]-word)return false;
      if(v[9]===states[5]){
        if(!['missing','section','method'].includes(v[10]))return false;
      }else{
        if(reasons.indexOf(v[10])<7||![v[13],v[18]].every(k=>['above','at-or-below'].includes(k)))return false;
        const code=v[13]==='above'?(v[18]==='above'?3:1):(v[18]==='above'?2:4);
        if(states[code]!==v[9])return false;
      }
    }
    word=+v[3];last=+v[1];
  }
  return word>0;
}
function csv(v){
  const rows=[header];
  const data=r=>r?[r.id,r.engine,r.state,r.raw,r.threshold]:none;
  for(const {first,after,state,prior,reason} of v.ranges){
    const before=prior<0?null:prior+after-first;
    const base=[v.words[first][0],v.words[after-1][1],first,after];
    const old=before==null?['','','','']:[v.oldWords[prior][0],v.oldWords[before-1][1],prior,before];
    rows.push([...base,...old,v.k,states[state],reasons[reason],...data(v.readings[v.windows[first]]),
      ...data(v.oldReadings[v.oldWindows[prior]]),v.settings.domain,v.settings.budget].join(','));
  }
  const result=rows.join('\r\n')+'\r\n';
  if(!checkTable(result))throw Error('Position table mismatch');
  return result;
}
module.exports={states,reasons,header,csv,checkTable};
