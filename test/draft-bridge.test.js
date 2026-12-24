'use strict';
const {test}=require('node:test');
const assert=require('node:assert/strict');
const {readFileSync}=require('node:fs');
const {resolve,join}=require('node:path');
const {open,readFile,isTable}=require('../scripts/draft-panel.cjs');
const {scan,csv}=require('../ui/draft-review');
const root=resolve(__dirname,'..');
const texts=['a','b','c'].map(s=>readFileSync(join(root,'examples/draft-'+s+'.txt'),'utf8'));
const file=name=>({scheme:'file',fsPath:join(root,'examples',name)});
const sample=require('../examples/compare-demo.json');

test('VS Code accepts the exact position schema from each local reading and no formula, text or missing column',async()=>{
  for(const s of [{texts},{texts:[...texts.slice(0,2),sample.source],report:sample.a},
    {texts:Array(3).fill('Red blue green yellow black white'),length:6}]){
    const r=await scan(s);
    const t=csv(r.view);
    assert.ok(isTable(t),t.slice(0,300));
    const cols=t.split('\r\n');
    for(const x of ['','123',cols[0]+'\r\n',t.replace('match_length','x'),t+'1',t.slice(0,-2)])assert.equal(isTable(x),false);
    for(let i=0;i<14;i++){
      for(const raw of ['=1+1','a\nb','\t','+SUM(A:C)','Power','@Cmd','-1+2','NaN']){
        const bad=cols[1].split(',');bad[i]=raw;
        assert.equal(isTable(cols.with(1,bad.join(',')).join('\r\n')),false);
      }
    }
  }
});
test('draft bridge reads a selected UTF-8 file and refuses non-files and non-local schemes',async()=>{
  assert.equal(await readFile(file('draft-a.txt'),false),texts[0]);
  assert.deepEqual(JSON.parse(await readFile(file('compare-demo.json'),true)),sample);
  for(const p of [{scheme:'file',fsPath:'relative.md'},{scheme:'https',fsPath:'/paper.md'},
    {scheme:'file',authority:'remote',fsPath:join(root,'examples','draft-a.txt')},file('.')]){
    await assert.rejects(readFile(p,false));
  }
});

function fake(){
  const sent=[],written=[],events={},subscriptions=[];
  const watch=key=>fn=>{events[key]=fn;return {dispose:()=>delete events[key]};};
  const panel={webview:{onDidReceiveMessage:watch('message'),postMessage:async msg=>sent.push(msg)},
    onDidDispose:watch('close')};
  const src='\ufeffα🧪\r\nA current version.\r\nNext.';
  const doc={isClosed:false,getText:()=>src,version:7,positionAt:i=>i,offsetAt:i=>i};
  const range={start:0,end:src.length};
  const ed={selections:[range],document:doc,revealRange:()=>{}};
  const ctx={extensionPath:root,subscriptions};
  let uri;
  const vscode={window:{activeTextEditor:ed,visibleTextEditors:[ed],createWebviewPanel:()=>panel,
      showInformationMessage:()=>{},showOpenDialog:async()=>uri?[uri]:undefined},
    workspace:{onDidChangeTextDocument:watch('change'),onDidCloseTextDocument:watch('closed')},
    ViewColumn:{Active:1,Beside:2},TextEditorRevealType:{InCenterIfOutsideViewport:5},
    Selection:class {constructor(a,b){this.start=a;this.end=b;}},
    env:{clipboard:{writeText:async data=>written.push(data)}}};
  const start=async()=>{
    const p=open(vscode,ctx,ed,range,false);
    while(!events.message)await new Promise(r=>setImmediate(r));
    await events.message({action:'ready'});
    await events.message({action:'loaded',characters:sent[0].text.length});
    return p;
  };
  return {ed,doc,sent,written,events,panel,start,src,setFile:f=>{uri=f;}};
}
test('draft bridge never interpolates a manuscript into the page, applies text or accepts an arbitrary clipboard string',async()=>{
  const f=fake();
  assert.equal(await f.start(),true);
  try{
    const msg=f.events.message;
    assert.equal(f.panel.webview.html.includes('α🧪'),false);
    assert.deepEqual(f.sent,[{action:'init',text:'α🧪\nA current version.\nNext.',tex:false}]);
    await msg({action:'ready'});assert.equal(f.sent.length,1);
    await msg({action:'apply',text:'Replace text'});
    await msg({action:'copy',content:f.src});
    assert.deepEqual(f.written,[]);
    assert.equal(f.sent.at(-1).action,'copyError');
    const t=csv((await scan({texts})).view);
    await msg({action:'copy',content:t});assert.deepEqual(f.written,[t]);
    assert.equal(f.sent.at(-1).action,'copied');
    f.setFile(file('draft-b.txt'));
    await msg({action:'pick',key:'b',id:8,path:file('draft-c.txt').fsPath});
    assert.deepEqual(f.sent.at(-1),{action:'file',text:texts[1],key:'b',id:8});
    await msg({action:'pick',key:'a',id:8});
    await msg({action:'pick',key:'unrelated',id:9});
    assert.equal(f.sent.at(-1).key,'b');
  }finally{f.events.close();}
  assert.equal(f.events.message,undefined);
});
test('draft bridge accounts for BOM and CRLF. Expired and forgotten snapshots cannot jump',async()=>{
  for(const type of ['change','closed','forget']){
    const f=fake();assert.ok(await f.start());
    try{
      const msg=f.events.message;
      const start=f.sent[0].text.indexOf('current');
      const jump={action:'jump',start,end:start+7};
      await msg({...jump,start:-1});assert.equal(f.ed.selection,undefined);
      await msg({...jump,end:3e8});assert.equal(f.ed.selection,undefined);
      await msg(jump);
      assert.equal(f.src.slice(f.ed.selection.start,f.ed.selection.end),'current');
      f.ed.selection=null;
      if(type==='change'){f.doc.version++;f.events.change({document:f.doc});}
      else if(type==='closed'){f.doc.isClosed=true;f.events.closed(f.doc);}
      else await msg({action:'forget'});
      await msg(jump);
      assert.equal(f.ed.selection,null);
      assert.equal(f.sent.filter(s=>s.action==='stale').length,type==='forget'?0:1);
    }finally{f.events.close();}
  }
});
