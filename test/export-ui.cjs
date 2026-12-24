'use strict';
// Exercise only a fresh VS Code profile, its built-in non-native save dialog
// and a fresh offline browser context. The paper is fictional.
const {_electron:electron,chromium}=require('playwright');
const fs=require('node:fs'),path=require('node:path'),os=require('node:os');
const {createHash}=require('node:crypto');
const {pathToFileURL}=require('node:url');
const assert=require('node:assert/strict');
const {read,combine,matchSource}=require('../ui/pair-core');
const [exe,base,extension]=process.argv.slice(2);
const root=path.resolve(__dirname,'..');
const here=name=>path.join(base,name);
const load=file=>fs.readFileSync(file,'utf8');
const digest=file=>createHash('sha256').update(fs.readFileSync(file)).digest('hex');
const record=k=>JSON.parse(load(here(k)));
const flag=k=>fs.writeFileSync(here(k),'1',{flag:'wx'});
const delay=ms=>new Promise(resolve=>setTimeout(resolve,ms));
const outputs=path.join(root,'test-output','export');
async function run(){
  assert.equal(path.dirname(base),path.resolve(os.tmpdir()));
  assert.match(path.basename(base),/^paper-lens-export-[a-f0-9]+$/);
  assert.equal(path.dirname(extension),here('extensions'));
  for(const d of [base,here('profile'),extension]){
    assert.equal(fs.realpathSync(d).toLowerCase(),d.toLowerCase());
  }
  const tested=['extension.js','dist/Paper Lens.html','lib/editor.js','docs/Compare.html'];
  for(const k of tested)assert.equal(digest(path.join(extension,k)),digest(path.join(root,k)));
  fs.mkdirSync(outputs,{recursive:true});
  fs.writeFileSync(here('profile/User/settings.json'),JSON.stringify({
    'update.mode':'none','extensions.autoUpdate':false,'extensions.autoCheckUpdates':false,
    'telemetry.telemetryLevel':'off','workbench.startupEditor':'none','workbench.tips.enabled':false,
    'workbench.welcomePage.walkthroughs.openOnInstall':false,'workbench.enableExperiments':false,
    'chat.disableAIFeatures':true,'files.autoSave':'off','workbench.colorTheme':'Default Light Modern',
    'editor.minimap.enabled':false,'window.restoreWindows':'none','files.simpleDialog.enable':true
  }),{flag:'wx'});
  const env={...process.env,PAPER_LENS_EXPORT_RUN:base};
  delete env.ELECTRON_RUN_AS_NODE;
  const app=await electron.launch({executablePath:exe,env,timeout:45000,args:[
    '--new-window','--disable-extensions','--disable-telemetry','--disable-updates','--skip-welcome',
    '--skip-release-notes','--locale=en','--user-data-dir='+here('profile'),'--extensions-dir='+here('extensions'),
    '--extensionDevelopmentPath='+extension,'--extensionTestsPath='+path.join(__dirname,'export-host.cjs')
  ]});
  let closed=false,ui,page;
  app.on('close',()=>{closed=true;});
  async function wait(k,ok,time=22000){
    const end=Date.now()+time;
    while(Date.now()<end){
      if(fs.existsSync(here('failure')))throw Error(record('failure').error);
      const got=await ok();
      if(got){console.log('OK',k);return got;}
      if(closed)throw Error('Test host ended at '+k);
      await delay(120);
    }
    throw Error('Test timeout at '+k);
  }
  const files=['general','physics'];
  try{
    page=await app.firstWindow({timeout:35000});
    const win=await app.browserWindow(page);
    await win.evaluate(w=>{w.hide();if(!w.isMaximized())w.setContentSize(1460,970);});
    page.setDefaultTimeout(8000);
    await wait('opened draft',()=>fs.existsSync(here('ready')),42000);
    ui=await wait('webview',async()=>{
      for(const p of app.windows())for(const f of p.frames())
        if(await f.locator('#exportReview').count().catch(()=>0))return f;
    });
    const expected=load(here('Two clocks.md')).replace(/\r\n/g,'\n');
    assert.equal(await ui.locator('#draft').inputValue(),expected);
    for(const name of files){
      const target=here(name+'.json');
      assert.equal(fs.existsSync(target),false);
      await ui.locator('#domain').selectOption(name);
      assert.equal(await ui.locator('#domain').inputValue(),name);
      await ui.locator('#exportReview').press('Enter');
      await ui.locator('#saveReview').press('Enter');
      const dialog=page.locator('.quick-input-widget:visible').filter({hasText:'Save private Paper Lens review'});
      const input=dialog.locator('input:visible');
      await wait('save dialog for '+name,async()=>await input.count()===1&&await input.isEditable());
      // The simple dialog initially restores the last directory asynchronously.
      // Wait for a stable value, then require the unused path to persist. Only the
      // field can be refilled. Never accept a different path or retry the save.
      await wait('initial directory for '+name,async()=>{
        const current=await input.inputValue();
        await delay(250);
        return current.length>0&&await input.inputValue()===current;
      },6000);
      let fills=0;
      await wait('new private path for '+name,async()=>{
        assert.ok(++fills<=4,'Simple dialog keeps replacing the requested path');
        await input.focus();
        await input.fill(target);
        for(let i=0;i<5;i++){
          await delay(120);
          if(await input.inputValue()!==target)return false;
        }
        return true;
      },6000);
      console.log('Confirmed unused path',name,'after',fills,'fill(s)');
      assert.equal(path.dirname(target),base);
      assert.equal(fs.existsSync(target),false);
      assert.equal(await input.inputValue(),target);
      await input.press('Enter');
      await wait('saved '+name,()=>fs.existsSync(target)&&fs.statSync(target).size>0,10000);
      await input.waitFor({state:'hidden'});
      assert.equal(record(name+'.json').settings.domain,name);
      assert.ok(await matchSource(read(record(name+'.json')),expected));
    }
    flag('check');
    await wait('editor and disk unchanged',()=>fs.existsSync(here('done')));
    await wait('host closed',()=>closed);
  }catch(e){
    if(page&&!closed)console.error('Test window only',await page.evaluate(()=>[document.activeElement?.tagName,
      ...Array.from(document.querySelectorAll('.quick-input-widget')).map(o=>[o.hidden,o.querySelectorAll('input').length,o.innerText.slice(0,86)])]).catch(()=>null));
    throw e;
  }finally{if(!closed)await app.close().catch(()=>{});}
  const draft=load(here('Two clocks.md')).replace(/\r\n/g,'\n');
  const a=read(record('general.json')),b=read(record('physics.json'));
  const pair=combine(a,b);
  assert.equal(pair.windows,4);
  assert.equal(pair.shared,256);
  assert.equal(pair.counts.a.words,69);
  assert.equal(pair.counts.b.words,0);
  assert.ok(pair.rows.every(r=>r.left.raw===r.right.raw));
  const edge=await chromium.launch({executablePath:process.env.EDGE_EXE||undefined,headless:true,
    args:['--disable-background-networking','--disable-sync','--no-first-run']});
  try{
    const ctx=await edge.newContext({offline:true,viewport:{width:1300,height:940}});
    const requests=[],errors=[];
    await ctx.route(/^https?:/,route=>{requests.push(route.request().url());return route.abort();});
    const view=await ctx.newPage();
    view.setDefaultTimeout(9000);
    view.on('pageerror',e=>errors.push(e.message));
    view.on('console',m=>{if(m.type()==='error')errors.push(m.text());});
    await view.goto(pathToFileURL(path.join(extension,'docs/Compare.html')).href);
    const has=(sel,s)=>view.waitForFunction(([sel,s])=>document.querySelector(sel).textContent.includes(s),[sel,s]);
    await has('#mode','内置示例');
    await view.setInputFiles('#fileA',here('general.json'));
    await has('#match','仅报告 A');
    await view.setInputFiles('#fileB',here('physics.json'));
    await has('#match','已对齐');
    await view.setInputFiles('#fileText',here('Two clocks.md'));
    await has('#match','原文已核对');
    await view.locator('button[data-key="diff"]').press('Enter');
    assert.equal(await view.locator('.row').count(),1);
    const w=pair.rows.find(x=>x.key==='a').left;
    assert.equal(await view.textContent('blockquote'),draft.slice(w.start,w.end));
    assert.equal(await view.textContent('blockquote'),draft.split('## Introduction')[1].split('## Setup')[0].trim());
    assert.deepEqual(errors,[]);assert.deepEqual(requests,[]);
    const evidence={...record('ready'),...record('done'),browser:edge.version(),
      methods:Object.fromEntries([...tested,'test/export-host.cjs','test/export-ui.cjs','test/export-qa.ps1','ui/pair-core.js']
        .map(k=>[k,digest(path.join(root,k))])),
      dialog:'VS Code simple file dialog',utf16:[w.start,w.end],line:w.line,words:pair.shared,windows:pair.windows,
      generalOnly:pair.counts.a.words,physicsOnly:pair.counts.b.words,draft:a.hash,requests,errors};
    fs.writeFileSync(path.join(outputs,'result.json'),JSON.stringify(evidence,null,2)+'\n');
    console.log('Exported two VS Code reports to the installed comparison page',evidence.utf16,evidence.generalOnly);
  }finally{await edge.close();}
}
run().catch(e=>{console.error(e);process.exitCode=1;});
