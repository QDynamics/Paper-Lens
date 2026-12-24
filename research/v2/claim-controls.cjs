'use strict';
// Generated from independent integer conversions. Include all templates even
// when the parser fails to locate the observation or picks the wrong device.
const {createHash}=require('node:crypto');
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {structure}=require('../../lib/structure');
const initial=process.argv.includes('--snapshot');
if(initial)require('./context-claims/snapshot.cjs');
const {science}=require('../../lib/science');
const pairs=[
  ['transition frequency','MHz','GHz'],['relaxation time','ns','µs'],
  ['coherence length','nm','µm'],['bias field','mT','T'],
  ['gate voltage','mV','V'],['laser power','mW','W'],['binding energy','meV','eV'],
  ['bath temperature','mK','K']
];
function* controls(){
  for(const [name,small,big] of pairs){
    const choices=new Set();
    for(let i=0;choices.size<4;i++)choices.add(130+createHash('sha256').update('scope-a1|'+name+'|'+i).digest().readUInt32BE()%670);
    for(const n of choices){
      // Retain the first run's missing leading zero separately (93 → 0.93).
      const value=k=>'0.'+(process.argv.includes('--original-fixture')?k:String(k).padStart(3,'0'))+' '+big;
      const q=n+' '+small,same=value(n),high=value(n+71),low=value(n-40);
      const test=(caseName,status,a,b,match)=>({key:[name,n,caseName].join('/'),caseName,status,a,b,q,match});
      const basic='The measured '+name+' was '+q+'.';
      const subject='For device Q, the '+name+' reached '+q+'.';
      const decoy='Device P had a '+name+' of '+same+'. ';
      const cut='The '+name+' remained below '+q+'.';
      const closed='With the probe blocked, the '+name+' was '+q+'.';
      yield test('same','supported',basic,'Our measurements give a '+name+' of '+same+'.',same);
      yield test('lower','supported',cut,'The measured '+name+' was '+low+'.',low);
      yield test('right sample','supported',subject,decoy+'Device Q had a '+name+' of '+same+'.',same);
      yield test('same setting','supported',closed,'We measured a '+name+' of '+same+' with the probe blocked.',same);
      yield test('different','conflict',basic,'Our measurements give a '+name+' of '+high+'.',high);
      yield test('above limit','conflict',cut,'The measured '+name+' was '+high+'.',high);
      yield test('wrong sample agrees','conflict',subject,decoy+'Device Q had a '+name+' of '+low+'.',low);
      yield test('setting conflict','conflict',closed,'We measured a '+name+' of '+high+' with the probe blocked.',high);
      yield test('different setting','insufficient',closed,'We measured a '+name+' of '+high+' with the probe unblocked.',high);
      yield test('model only','insufficient',basic,'Our predicted '+name+' was '+same+'.',same);
      yield test('limit only','insufficient',basic,'The apparatus operates at a '+name+' of up to '+high+'.',high);
      yield test('unnamed sample','insufficient',subject,'The '+name+' of device D was '+low+'.',low);
    }
  }
}
function run(){
  const rows=[],cases={},status={};
  for(const z of controls()){
    const text='## Abstract\n'+z.a+'\n\n## Results\n'+z.b;
    const a=text.indexOf(z.q),start=text.lastIndexOf(z.match);
    assert(a>=0&&start>text.indexOf('## Results'));
    const res=science(structure(text));
    const hits=res.findings.filter(f=>f.rule==='abstract-value'&&f.anchor.start===a&&f.anchor.end===a+z.q.length);
    const item=hits.length===1?hits[0]:null,actual=item?.status||'none';
    const b=item?.evidence.find(e=>e.label==='Body quantity');
    const linked=b?.start===start&&b.end===start+z.match.length;
    const before=item?.scopeReview?.before||actual;
    const ok=actual===z.status&&linked;
    const row={key:z.key,expected:z.status,before,actual,linked,ok};
    for(const v of [cases[z.caseName]??={},status[z.status]??={}]){
      const add=(k,yes)=>{v[k]=(v[k]||0)+Number(yes);};
      add('n',true);add('initial',before===z.status&&linked);add('exact',ok);add('located',linked);add('state',z.status===actual);
    }
    rows.push(row);
  }
  assert.equal(rows.length,384);
  return {cases,status,rows};
}
if(require.main===module){
  const report=run();
  console.log(report.status);
  for(const [name,v] of Object.entries(report.cases))if(v.n!==v.exact)console.log(name,v);
  const filename=process.argv.includes('--original-fixture')?'controls':initial?'corrected':'shipped';
  if(filename==='controls')assert(initial,'Use --snapshot for the initial input');
  const p=path.join(__dirname,'context-claims',filename+'.json');
  if(process.argv.includes('--check')||fs.existsSync(p))assert.deepEqual(JSON.parse(fs.readFileSync(p)),report);
  else fs.writeFileSync(p,JSON.stringify(report,null,1)+'\n',{flag:'wx'});
}
module.exports={run,controls};
