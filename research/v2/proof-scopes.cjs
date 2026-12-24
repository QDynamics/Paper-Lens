'use strict';
const path=require('node:path'),fs=require('node:fs');
const {gunzipSync}=require('node:zlib');
const {createHash}=require('node:crypto');
const assert=require('node:assert/strict');
const {structure}=require('../../lib/structure');
const {windows,reference}=require('../../lib/signals');
const {summarizeGroup}=require('../../lib/aggregate');
const read=name=>gunzipSync(fs.readFileSync(path.join(__dirname,'results','paper-'+name+'.jsonl.gz'))).toString().trim().split('\n').map(x=>JSON.parse(x));
const views=read('views'),scores=read('scores');
const target=path.join(__dirname,'context-claims','proof-windows.json');
const digest=t=>createHash('sha256').update(t).digest('hex');
const byId=new Map(scores.map(r=>[r.id,r]));
const base=k=>k.paper+'-'+k.origin;
const lookup=new Map(views.map(v=>[base(v),[]]));
for(const z of scores)lookup.get(base(z)).push(z);
const cut=new Set(views.filter(v=>Object.values(v.overlap).some(Boolean)).map(v=>v.paper));
async function identify(){
  const ret=[];
  for await(const line of require('node:readline').createInterface({input:process.stdin,crlfDelay:Infinity})){
    const r=JSON.parse(line),doc=structure(r.text);
    // Replay the broad title expression from the first release candidate.
    const first=new Set();
    for(const s of doc.sections)if(/^(?:proofs?|mathematical proofs?)\b/i.test(s.title?.trim()||'')||first.has(s.parent))first.add(s.id);
    for(const b of windows(doc)){
      if(!b.eligible||!b.ref||!b.unmatched&&!first.has(b.section))continue;
      const id=base(r)+'-'+b.id,z=byId.get(id);
      assert.ok(z,id);assert.equal(digest(b.text),z.hash);
      assert.equal(z.n,b.n);
      let reason='proof';
      if(!b.unmatched){
        let sec=doc.sections[b.section];
        while(sec&&!/^proofs?[-\s]+of[-\s]+(?:principle|concept)\b/i.test(sec.title?.trim()||''))sec=doc.sections[sec.parent];
        assert.ok(sec,id);
        reason=/\bconcept\b/i.test(sec.title)?'concept':'principle';
      }
      ret.push({id,n:z.n,sha256:z.hash,reason});
    }
  }
  return ret;
}
function summary(records){
  const seen=new Set(),count={},excluded=new Set();
  for(const r of records){
    const z=byId.get(r.id);
    assert.equal(r.sha256,z.hash);assert.equal(r.n,z.n);assert.ok(!seen.has(r.id));seen.add(r.id);
    if(r.reason==='proof')excluded.add(r.id);
    const c=count[r.reason]??={papers:new Set(),n:0,words:0};
    c.papers.add(z.paper);c.n++;c.words+=z.n;
  }
  for(const c of Object.values(count))c.papers=c.papers.size;
  const impact={};
  for(const method of ['quick','desklib','luca'])for(const budget of ['p05','p01'])for(const domain of ['physics','general']){
    const label=[method,budget,domain].join('/');
    for(const v of views){
      if(cut.has(v.paper))continue;
      const items=lookup.get(base(v));
      const key=v.part==='idm'?v.part+'-'+v.origin:v.part;
      const m=(impact[key]??={})[label]??={documents:0,affected:0,oldN:0,newN:0,oldAny:0,newAny:0,oldPaper:0,newPaper:0,
        dropped:0,gained:0,lost:0,oldChecked:0,newChecked:0,oldFlags:0,newFlags:0};
      m.documents++;
      const rows=items.map(x=>{
        const engine=method==='quick'?x.quick:method,raw=method==='quick'?x.raw:x[method];
        const clipped=x[method+'_clip']||false;
        return {...x,engine,raw,clipped,check:clipped?null:reference(raw,x.ref,engine,budget,domain==='physics'?x.role:null)};
      });
      const revised=rows.filter(x=>!excluded.has(x.id));
      if(revised.length!==rows.length)m.affected++;
      const scans=[rows,revised].map((group,i)=>{
        const k=i?'new':'old',s=summarizeGroup(group,'paper',{budget,domain});
        m[k+'Checked']+=s.blocks;m[k+'Flags']+=s.hits||0;
        if(s.state==='experimental'){m[k+'N']++;m[k+'Any']+=Number(s.hits>0);m[k+'Paper']+=Number(s.above);}
        return s;
      });
      const [a,b]=scans;
      if(a.state==='experimental'&&b.state!=='experimental')m.dropped++;
      if(a.state==='experimental'&&b.state==='experimental'&&a.above!==b.above)m[b.above?'gained':'lost']++;
    }
  }
  return {windows:scores.length,views:views.length,records,count,impact};
}
async function main(){
  const saved=fs.existsSync(target)?JSON.parse(fs.readFileSync(target)):null;
  const records=process.argv.includes('--sources')?await identify():saved.records;
  const loc=process.argv.indexOf('--compare');
  if(loc>=0){
    const folder=process.argv[loc+1];
    const expected=JSON.parse(fs.readFileSync(path.join(folder,'papers/proof-windows.json')));
    assert.deepEqual(records.filter(r=>r.reason==='proof'),expected);
    const other=JSON.parse(fs.readFileSync(path.join(folder,'mixed/proof-windows.json')));
    assert.deepEqual(other,[]);
  }
  const result=summary(records);
  if(saved||process.argv.includes('--check'))assert.deepEqual(result,saved);
  else fs.writeFileSync(target,JSON.stringify(result,null,1)+'\n',{flag:'wx'});
  console.log(result.views,result.windows,result.count);
}
main().catch(e=>{console.error(e);process.exitCode=1;});
