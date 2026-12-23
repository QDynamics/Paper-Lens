'use strict';
const test=require('node:test');
const assert=require('node:assert/strict');
const {local,explain,tier,calibration,painted,remote,batches}=require('../lib/detect');
const {shortFeatures,partition}=require('../lib/passages');
const {protect,tokenize}=require('../lib/prose');
const {imported,fromRows,parse}=require('../lib/report');
const {example,check}=require('../lib/grammarly');
const content='Our results highlight the importance of leveraging innovative solutions. Our study offers a comprehensive approach to analyzing diverse data. The results demonstrate a significant improvement in the performance of the proposed method. ';
test('long scan covers every prose word once and preserves offsets',()=>{
  for(const n of [0,29,30,58,59,89,90,119,170,8409]){
    const s='📎 '+Array.from({length:n},(_,i)=>'w'+i+(i%19?'':'.')).join(' ');
    const p=partition(s);
    if(n<30){assert.equal(p.length,0);continue;}
    assert.equal(p.reduce((a,b)=>a+b.n,0),n);
    assert.ok(p.every(({start,end,n},i)=>n>=30&&n<=89&&(!i||p[i-1].end<=start)&&tokenize(s.slice(start,end)).length===n));
  }
  const s=content.repeat(265);
  const a=local(s);
  assert.ok(a.total>8000 && a.score>0 && a.score<=100);
  assert.equal(a.total,tokenize(s).length);
  assert.equal(a.score,100*a.flagged.reduce((n,c)=>n+c.n,0)/a.total);
  assert.equal(local('one two').score,null);
});
test('wrapping leaves the scan unchanged and local highlights skip TeX and comments',()=>{
  const text=content.repeat(4);
  const stats=s=>local(s).chunks.map(c=>[c.n,c.level,c.index]);
  assert.deepEqual(stats(text),stats(text.replaceAll(' ',' \r\n\r\n\t')));
  const s='\\begin{document}\n'+text.replaceAll('importance','importance $a^2$ \\cite{item} % ignored\n')+'\\end{document}';
  const a=local(s,'latex'),f=a.flagged[0];
  assert.ok(f);
  const ranges=painted(a,f,explain(a,f).emphasis);
  assert.ok(ranges.length>0);
  for(const {start,end} of ranges)assert.equal(s.slice(start,end),protect(s,'latex').text.slice(start,end));
});
test('thresholds and held-out counts agree with the fitted short model',()=>{
  assert.deepEqual(calibration.names,Object.keys(shortFeatures(example)));
  assert.deepEqual([0,...calibration.levels].map(tier),['clear','weak','moderate','strong']);
  assert.deepEqual(calibration.validation.lowBands,[374,53,53,54]);
  assert.deepEqual(calibration.validation.highBands,[2177,899,1152,6314]);
});
test('segmentation and aggregation keep exact source text and reject invalid remote ranges',()=>{
  for(const source of ['a'.repeat(39999)+'🔬'+'b'.repeat(41321),('Paragraph. \n\n'+example).repeat(221)]){
    const parts=batches(source);
    assert.ok(parts.length>=2 && parts.every(p=>p.text.length<=40000&&p.text.isWellFormed()));
    assert.equal(parts.map(c=>c.text).join(''),source);
    const answers=parts.map((p,i)=>({ai_score:(i+1)*20,chunks:[{start_offset:0,end_offset:p.text.length,is_ai_generated:!!i,raw_ai_score:.75}]}));
    const r=remote(source,answers);
    assert.equal(r.flagged[0].start,parts[1].start);
    assert.equal(r.score,parts.reduce((sum,p,i)=>sum+p.text.length*answers[i].ai_score,0)/source.length);
    assert.throws(()=>remote(source,answers.slice(1)));
    answers[0].chunks[0].end_offset++;
    assert.throws(()=>remote(source,answers));
  }
  assert.throws(()=>remote('😀ABC',[{ai_score:50,chunks:[{start_offset:1,end_offset:5,is_ai_generated:true}]}]));
});
test('reports do not infer full passage ends, reuse a percentage from prose or accept conflicting counts',()=>{
  const q='We used a second independent field to measure the variance';
  const s='📋 '+q+' of the sample. The result was inconclusive.';
  const summary='We found AI patterns in 120 passages: 84 strong, 24 moderate and 12 weak.\nPossible AI text detected\n68%\nPassages to review\nVery likely AI text\nStrong\n'+q+'…\nLearn more';
  const a=imported(s,summary);
  assert.equal(a.score,68);assert.equal(a.reported,120);
  assert.deepEqual(a.counts,{weak:12,moderate:24,strong:84});
  assert.equal(a.flagged.length,1);assert.equal(s.slice(a.flagged[0].start,a.flagged[0].end),q);
  assert.equal(imported(s+s,summary).flagged.length,0);
  assert.equal(imported(s,summary+'\nStrong | '+q).flagged.length,1);
  assert.throws(()=>parse(summary.replace('84 strong','85 strong')));
  assert.throws(()=>parse('There was an effect in 21% of patients.'));
  assert.equal(parse('Possible AI text detected 0%').score,0);
  assert.equal(parse('AI Detection results\n87% of this text appears to be AI-generated').score,87);
  assert.throws(()=>parse(summary+'\n'+summary.replace('68%','20%')),/one summary/);
  assert.equal(imported(s,'Weak | '+q.replace('independent','indepenaent')).flagged[0].partial,true);
});
test('one approved live web example can be imported without another scan',()=>{
  const report=imported(example,'We found AI patterns in 1 passage: 1 strong, 0 moderate and 0 weak.\nPossible AI text detected\n99%\nVery likely AI text\nStrong\n'+example+'\nLearn more');
  assert.equal(report.score,99);assert.equal(report.flagged.length,1);
  assert.equal(report.flagged[0].start,0);assert.equal(report.flagged[0].level,'strong');
  assert.equal(local(example).score,0);
});
test('sidebar OCR prefers a consistent numeric reading and excludes unrelated document text',()=>{
  const row=(t,x,y,w=160)=>({t,x,y,w});
  const o=fromRows({
    lines:[row('Private text',2,40),row('Possible AI text detected',600,30),row('30 passages 24 strong, 8 moderate, 1 weak',600,10)],
    detail:[row('Possible AI text detected',12,30),row('56 ％',413,31),row('Very likely AI text',12,62),row('Strong',402,64),row(content,12,95),row('Learn more',12,110)],
    summary:[row('30 passages 21 strong, 8 moderate, 1 weak',0,10)]
  });
  assert.doesNotMatch(o,/Private/);
  const result=imported(content,o);
  assert.equal(result.score,56);assert.equal(result.reported,30);assert.equal(result.flagged.length,1);
});
test('short selections do not start sign-in or send any text',async()=>{
  let sent=false;
  await assert.rejects(check('Only five very short words.',{fetcher:()=>{sent=true;}}),/at least 30/);
  assert.equal(sent,false);
});
