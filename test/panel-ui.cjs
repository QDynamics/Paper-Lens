'use strict';
// Real, local Electron UI, with no preexisting browser or VS Code profile.
// This driver only controls the ephemeral process created for this test.
const { _electron:electron }=require('playwright');
const fs=require('node:fs'),path=require('node:path'),os=require('node:os');
const {createHash}=require('node:crypto');
const assert=require('node:assert/strict');
const [exe,dir,extension]=process.argv.slice(2);
const pause=ms=>new Promise(resolve=>setTimeout(resolve,ms));
const root=path.resolve(__dirname,'..'),out=path.join(root,'test-output','panel');
const marker=name=>path.join(dir,name);
const flag=name=>fs.writeFileSync(marker(name),'true',{flag:'wx'});
const profile=marker('profile');
const read=k=>fs.readFileSync(k,'utf8');
function requireTestDirectory(){
  assert.equal(path.dirname(dir),path.resolve(os.tmpdir()));
  assert.match(path.basename(dir),/^paper-lens-ui-[a-zA-Z0-9-]+$/);
  assert.equal(path.dirname(extension),marker('extensions'));
  for(const child of [dir,profile,extension])assert.equal(fs.realpathSync(child).toLowerCase(),child.toLowerCase());
  assert.equal(JSON.parse(read(path.join(extension,'package.json'))).name,'paper-lens');
  for(const f of ['extension.js','lib/section-selection.js','dist/Paper Lens.html'])
    assert.ok(fs.readFileSync(path.join(root,f)).equals(fs.readFileSync(path.join(extension,f))));
}
async function run(){
  requireTestDirectory();
  fs.mkdirSync(out,{recursive:true});
  fs.writeFileSync(path.join(profile,'User','settings.json'),JSON.stringify({
    'update.mode':'none','extensions.autoUpdate':false,'extensions.autoCheckUpdates':false,
    'telemetry.telemetryLevel':'off','workbench.startupEditor':'none','workbench.tips.enabled':false,
    'workbench.welcomePage.walkthroughs.openOnInstall':false,'workbench.enableExperiments':false,
    'chat.disableAIFeatures':true,'files.autoSave':'off','workbench.colorTheme':'Default Light Modern',
    'editor.minimap.enabled':false,'window.restoreWindows':'none'
  }),{flag:'wx'});
  const env={...process.env,PAPER_LENS_PANEL_RUN:dir};
  delete env.ELECTRON_RUN_AS_NODE;
  const app=await electron.launch({executablePath:exe,env,timeout:45000,args:[
    '--new-window','--disable-extensions','--disable-telemetry','--disable-updates','--skip-welcome','--skip-release-notes',
    '--user-data-dir='+profile,'--extensions-dir='+marker('extensions'),
    '--extensionDevelopmentPath='+extension,'--extensionTestsPath='+path.join(__dirname,'panel-host.cjs')
  ]});
  let ended=false,frame;
  app.on('close',()=>{ended=true;});
  async function until(name,ready){
    const end=Date.now()+45000;
    while(Date.now()<end){
      if(fs.existsSync(marker('failed')))throw Error(read(marker('failed')));
      const value=await ready();
      if(value){console.log('OK',name);return value;}
      if(ended)throw Error('The test host closed at '+name);
      await pause(120);
    }
    throw Error('Panel timeout at '+name);
  }
  const state=name=>until(name,()=>fs.existsSync(marker(name)));
  try{
    const page=await app.firstWindow({timeout:35000});
    // Keep the temporary test window off the user's desktop.
    const w=await app.browserWindow(page);
    await w.evaluate(win=>{win.hide();if(!win.isMaximized())win.setContentSize(1460,970);});
    await state('loaded');
    frame=await until('Paper Lens webview',async()=>{
      for(const p of app.windows()){
        for(const f of p.frames())if(await f.locator('#sectionOnly').count().catch(()=>0))return f;
      }
    });
    const q=x=>frame.locator('#'+x);
    page.setDefaultTimeout(8500);
    const initial=read(path.join(root,'examples/coincidence.md')).replace(/\r\n/g,'\n').split('## Introduction')[1].split('## Setup')[0].trim();
    assert.equal(await q('profile').inputValue(),'introduction');
    assert.equal(await q('draft').inputValue(),initial);
    assert.ok(await q('sectionOnly').isVisible());
    assert.ok(await q('checkOnline').isHidden());
    const action=async id=>{
      await q(id).waitFor({state:'visible',timeout:5500});
      assert.ok(await q(id).isEnabled(),id);
      await q(id).press('Enter',{timeout:5500});
    };
    await action('openWindows');
    await frame.locator('#windowView .quotation').first().waitFor({state:'visible',timeout:5500});
    await action('goSource');
    await state('located');
    const changed=initial+'\n\nThe two counters share a 10 MHz clock.';
    await q('draft').fill(changed);
    await until('updated word count',async()=>/^77 words/.test((await q('counts').textContent()).trim()));
    assert.ok(await q('goSource').isHidden());
    await action('undo');
    assert.equal(await q('draft').inputValue(),initial);
    await action('redo');
    assert.equal(await q('draft').inputValue(),changed);
    await action('send');
    await state('applied');
    await until('applied response',async()=>await q('send').isDisabled()&&(await q('toast').textContent()).includes('Applied'));
    flag('undo-now');
    await state('undone');
    await until('stale guard',async()=>await q('send').isDisabled()&&(await q('send').textContent())==='Source changed');
    await q('draft').fill(changed+' Another sentence.');
    assert.ok(await q('send').isDisabled());
    flag('blocked');
    await state('passed');
    const report=JSON.parse(read(marker('passed')));
    report.ui=['introduction exact body','direct check hidden','window to Show in editor',
      'edited count','webview undo','webview redo','Apply to VS Code','source changed','disabled after more typing'];
    report.html=createHash('sha256').update(fs.readFileSync(path.join(extension,'dist/Paper Lens.html'))).digest('hex');
    report.playwright=require('playwright/package.json').version;
    report.utc=new Date().toISOString();
    fs.writeFileSync(path.join(out,'result.json'),JSON.stringify(report,null,2)+'\n');
    console.log('Panel passed',JSON.stringify(report));
    flag('finish');
    await until('test host finished',()=>ended);
  }catch(error){
    console.error('Frames on the temporary instance',app.windows().map(p=>p.frames().length));
    if(frame&&!frame.isDetached())console.error(await frame.evaluate(()=>({
      focus:document.activeElement.id,status:document.getElementById('counts').textContent,
      caption:document.getElementById('openWindows').textContent,
      hidden:document.getElementById('windowView').hidden,
      target:document.getElementById('goSource').hidden})).catch(()=>null));
    throw error;
  }finally{
    if(!ended)await app.close().catch(()=>{});
  }
}
run().catch(e=>{console.error(e);process.exitCode=1;});
