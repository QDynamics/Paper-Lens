'use strict';
// Exercise only the installed draft command in a new throwaway VS Code profile.
const {_electron:electron}=require('playwright');
const fs=require('node:fs'),path=require('node:path'),os=require('node:os');
const {createHash}=require('node:crypto');
const assert=require('node:assert/strict');
const example=require('../examples/compare-demo.json');
const [exe,base,extension]=process.argv.slice(2);
const root=path.resolve(__dirname,'..');
const here=name=>path.join(base,name);
const load=file=>fs.readFileSync(file,'utf8');
const digest=file=>createHash('sha256').update(fs.readFileSync(file)).digest('hex');
const record=k=>JSON.parse(load(here(k)));
const flag=k=>fs.writeFileSync(here(k),'1',{flag:'wx'});
const delay=ms=>new Promise(resolve=>setTimeout(resolve,ms));
const outputs=path.join(root,'test-output','draft-host');
async function run(){
  assert.equal(path.dirname(base),path.resolve(os.tmpdir()));
  assert.match(path.basename(base),/^paper-lens-drafts-[a-f0-9]+$/);
  assert.equal(path.dirname(extension),here('extensions'));
  for(const d of [base,here('profile'),extension]){
    assert.equal(fs.realpathSync(d).toLowerCase(),d.toLowerCase());
  }
  const tested=['extension.js','package.json','lib/editor.js','scripts/draft-panel.cjs','scripts/change-csv.cjs','docs/Drafts.html'];
  for(const k of tested){
    if(k!=='package.json')assert.equal(digest(path.join(extension,k)),digest(path.join(root,k)),k);
    else{
      // VS Code reformats the installed manifest and stamps it. The package
      // in the VSIX itself has a separate byte-for-byte check in release.py.
      const {__metadata,...manifest}=JSON.parse(load(path.join(extension,k)));
      if(__metadata){
        assert.deepEqual(Object.keys(__metadata).sort(),['installedTimestamp','size','targetPlatform']);
        assert.ok(__metadata.size>0&&__metadata.installedTimestamp>0);
      }
      assert.deepEqual(manifest,JSON.parse(load(path.join(root,k))));
    }
  }
  fs.mkdirSync(outputs,{recursive:true});
  fs.writeFileSync(here('profile/User/settings.json'),JSON.stringify({
    'update.mode':'none','extensions.autoUpdate':false,'extensions.autoCheckUpdates':false,
    'telemetry.telemetryLevel':'off','workbench.startupEditor':'none','workbench.tips.enabled':false,
    'workbench.welcomePage.walkthroughs.openOnInstall':false,'workbench.enableExperiments':false,
    'chat.disableAIFeatures':true,'files.autoSave':'off','workbench.colorTheme':'Default Light Modern',
    'editor.minimap.enabled':false,'window.restoreWindows':'none','files.simpleDialog.enable':true
  }),{flag:'wx'});
  fs.writeFileSync(here('Windows.json'),JSON.stringify(example.a),{flag:'wx'});
  const b=load(path.join(root,'examples/draft-b.txt'));
  fs.writeFileSync(here('Reference B.txt'),'\ufeff'+b.replace(/\r?\n/g,'\r\n'),{flag:'wx'});
  const env={...process.env,PAPER_LENS_DRAFT_RUN:base};
  delete env.ELECTRON_RUN_AS_NODE;
  const app=await electron.launch({executablePath:exe,env,timeout:45000,args:[
    '--new-window','--disable-extensions','--disable-telemetry','--disable-updates','--skip-welcome',
    '--skip-release-notes','--locale=en','--user-data-dir='+here('profile'),'--extensions-dir='+here('extensions'),
    '--extensionDevelopmentPath='+extension,'--extensionTestsPath='+path.join(__dirname,'draft-host.cjs')
  ]});
  let closed=false,ui,page;
  app.on('close',()=>{closed=true;});
  async function wait(k,ok,time=22000){
    const end=Date.now()+time;
    while(Date.now()<end){
      if(fs.existsSync(here('failure')))throw Error(JSON.stringify(record('failure')));
      const got=await ok();
      if(got){console.log('OK',k);return got;}
      if(closed)throw Error('Test host ended at '+k);
      await delay(120);
    }
    throw Error('Test timeout at '+k);
  }
  try{
    page=await app.firstWindow({timeout:35000});
    const win=await app.browserWindow(page);
    await win.evaluate(w=>{w.hide();if(!w.isMaximized())w.setContentSize(1460,970);});
    page.setDefaultTimeout(8000);
    await wait('opened draft',()=>fs.existsSync(here('ready')),42000);
    ui=await wait('webview',async()=>{
      for(const p of app.windows())for(const f of p.frames())
        if(await f.locator('#editorNote').count().catch(()=>0))return f;
    });

    const source=load(path.join(root,'examples/draft-c.txt')).replace(/\r\n/g,'\n').trim();
    const expected='🔍\n'+source;
    const q=id=>ui.locator('#'+id);
    const press=(id,key='Enter')=>q(id).press(key);
    const has=(id,text)=>wait(id+' contains '+text.slice(0,10),async()=> (await q(id).textContent()).includes(text));
    const choose=async(button,file,done)=>{
      await ui.locator(button).press('Enter');
      const target=here(file);
      const input=page.locator('.quick-input-widget:visible input:visible').first();
      await input.waitFor({state:'visible'});
      await input.fill(target);
      await wait('local input path',async()=>await input.inputValue()===target);
      await delay(460);
      assert.equal(await input.inputValue(),target);
      await input.press('Enter');
      await wait('opened '+file,done,12000);
    };
    const done=key=>()=>fs.existsSync(here(key));
    assert.equal(await q('c').inputValue(),expected);
    assert.equal(await q('b').inputValue(),'');
    assert.equal(await q('a').inputValue(),'');
    assert.ok(await q('editorNote').isVisible());
    assert.ok(await q('jump').isHidden());
    assert.equal(await q('download').textContent(),'复制位置 CSV');
    const values=k=>load(path.join(root,'examples/draft-'+k+'.txt')).replace(/\r\n/g,'\n');
    await q('a').fill(values('a'));
    await choose('[data-pick="b"]','Reference B.txt',async()=>await q('b').inputValue()===values('b'));
    await press('run');
    await q('jump').waitFor({state:'visible'});
    assert.deepEqual(await ui.locator('#tiles strong').allTextContents(),['25','42','14','17','0.0%']);
    assert.deepEqual((await ui.locator('#info mark').allTextContents()).map(s=>s.trim()),['<','>']);
    await press('jump');
    await wait('first word in editor',done('first'));
    await press('text','ArrowRight');
    await has('info','visibility');
    await q('jump').waitFor({state:'visible'});
    assert.equal(await ui.locator('#info .focus strong').textContent(),'visibility');
    await press('jump');await wait('second word in editor',done('second'));
    await press('pair');
    assert.ok(await q('b').isHidden());
    assert.equal(await q('c').inputValue(),expected);
    await q('a').fill(expected);await press('run');
    await q('jump').waitFor({state:'visible'});
    assert.deepEqual(await ui.locator('#tiles strong').allTextContents(),['0','0','0','98','0','0']);
    assert.equal(await ui.locator('#info .focus strong').textContent(),'We');
    await press('jump');await wait('word from two-version view',done('third'));
    await press('triple');
    assert.equal(await q('b').inputValue(),values('b'));
    await q('a').fill(values('a'));await press('run');
    await q('jump').waitFor({state:'visible'});
    await ui.locator('#sources summary').press('Enter');
    await q('c').fill(expected+' One extra sentence.');
    await press('run');await ui.locator('#info .stats').waitFor({state:'visible'});
    assert.ok(await q('jump').isHidden());
    await ui.locator('#sources summary').press('Enter');
    await q('c').fill(expected);await press('run');
    await q('jump').waitFor({state:'visible'});
    flag('change');await wait('outside edit',done('changed'));
    await has('notice','已停用原文定位');
    assert.ok(await q('jump').isHidden());
    await press('text','ArrowRight');
    await q('info').locator('.stats').waitFor({state:'visible'});
    assert.ok(await q('jump').isHidden());
    await press('clear');
    assert.equal(await q('c').inputValue(),'');
    assert.equal(await q('info').textContent(),'');
    await q('a').fill(values('a'));await q('b').fill(values('b'));
    await q('c').fill(example.source);
    await choose('#loadReport','Windows.json',async()=>await q('loaded').isVisible());
    await press('run');await has('setting','已载入报告');
    await q('info').locator('.stats').waitFor({state:'visible'});
    assert.equal(await ui.locator('#text .flag').count(),69);
    assert.ok(await q('jump').isHidden());
    await press('pair');await q('a').fill(example.source);
    await choose('#loadPrior','Windows.json',async()=>await q('removePrior').isVisible());
    await press('loadReport');
    const cancel=page.locator('.quick-input-widget:visible input:visible').first();
    await cancel.waitFor({state:'visible'});
    assert.ok(await q('run').isDisabled());
    await cancel.press('Escape');
    await has('notice','已取消选择');
    assert.ok(await q('run').isEnabled());
    assert.ok(await q('remove').isVisible()&&await q('removePrior').isVisible());
    await press('run');await has('setting','已载入报告');
    await q('info').locator('.stats').waitFor({state:'visible'});
    assert.deepEqual(await ui.locator('#tiles strong').allTextContents(),['0','0','69','187','0','0']);
    assert.equal(await ui.locator('#info .readout').count(),2);
    await press('triple');
    await press('demo');await press('confirmDemo');await has('notice','虚构示例');
    await ui.locator('#info mark').first().waitFor({state:'visible'});
    assert.ok(await q('jump').isHidden());
    flag('finish');
    await wait('editor restored',done('done'));
    await wait('host closed',()=>closed);
    const methods=Object.fromEntries([...tested,'test/draft-host.cjs','test/draft-ui.cjs','test/draft-qa.ps1',
      'examples/draft-a.txt','examples/draft-b.txt','examples/draft-c.txt','examples/compare-demo.json']
      .map(k=>[k,digest(path.join(root,k))]));
    const evidence={...record('ready'),...record('done'),methods,dialog:'VS Code simple file dialog',
      clipboard:'untouched',actions:['selected excerpt, CRLF, BOM and astral code points','local B file',
        'two exact source jumps','changed C disables jump','restored C can jump','stale editor disables jump',
        'clear','open report for replacement C','69 of 256 words flagged','confirm example and forget source',
        'two-version jump to We','switch retains hidden B','two reports for identical drafts with 69 shared alert words',
        'picker blocks early runs and cancellation keeps both reports']};
    fs.writeFileSync(path.join(outputs,'result.json'),JSON.stringify(evidence,null,2)+'\n');
    console.log('Verified',JSON.stringify({...evidence,methods:tested.length}));
  }catch(e){
    if(page&&!closed)console.error('Isolated UI',await page.evaluate(()=>[document.activeElement?.tagName,
      ...Array.from(document.querySelectorAll('.quick-input-widget')).map(o=>[o.hidden,o.querySelectorAll('input').length])]).catch(()=>null));
    if(ui&&!closed)console.error(await ui.locator('#notice').textContent({timeout:1500}).catch(()=>null));
    throw e;
  }finally{if(!closed)await app.close().catch(()=>{});}
}
run().catch(e=>{console.error(e);process.exitCode=1;});
