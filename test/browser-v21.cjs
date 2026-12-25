'use strict';
const {chromium}=require('playwright');
const {join,resolve}=require('node:path');
const {pathToFileURL}=require('node:url');
const fs=require('node:fs');
const {execFileSync}=require('node:child_process');
const {defaultPython}=require('../lib/deep');
const assert=require('node:assert/strict');
const line='The chamber was held at constant pressure during each scan of the reference beam. ';
const text='A resonator can fail at low power. '+line.repeat(6)+'We measured the phase $\\phi$.\n\nHere we introduce a second resonator. '+line.repeat(10)+'The amplitude falls because the two beams interfere.';
const out=resolve('test-output/browser21');
fs.mkdirSync(out,{recursive:true});
(async()=>{
  const browser=await chromium.launch({executablePath:process.env.EDGE_EXE,headless:true,args:['--disable-background-networking']});
  try{
    const ctx=await browser.newContext({offline:true,viewport:{width:1350,height:900}});
    const errors=[];
    await ctx.route(/^https?:/,r=>{errors.push('external');return r.abort();});
    const page=await ctx.newPage();
    page.setDefaultTimeout(9000);
    page.on('pageerror',e=>errors.push(e.message));
    await page.goto(pathToFileURL(resolve('dist/Paper Lens.html')).href);
    await page.click('#tab-detector');
    await page.fill('#draft',text);
    await page.selectOption('#profile','introduction');
    await page.waitForSelector('.flowMean');
    const folds=page.locator('.flowFold');
    assert.equal(await folds.count(),2);
    const first=folds.nth(0),last=folds.nth(1);
    await first.locator('summary').first().click();
    assert.match(await first.innerText(),/Retrospective quantum/);
    await first.locator('.flowTable summary').click();
    await first.locator('.flowScore').first().waitFor();
    await page.locator('.flowReview').screenshot({path:join(out,'reference.png')});
    await first.locator('summary').first().click();
    await last.locator('summary').first().click();
    await last.getByText('$\\phi$',{exact:true}).click();
    assert.equal(await page.locator('#draft').evaluate(n=>n.value.slice(n.selectionStart,n.selectionEnd)),'$\\phi$');
    await last.locator('[aria-label="Next item"]').click();
    assert.match(await last.innerText(),/Across paragraphs/);
    await last.getByText('Contribution',{exact:true}).click();
    assert.match(await page.locator('#draft').evaluate(n=>n.value.slice(n.selectionStart,n.selectionEnd)),/Here we/);
    await page.locator('.flowReview').screenshot({path:join(out,'transition.png')});
    await page.click('#openLocal');
    await page.check('#withFlow');
    const request=join(out,'input-'+Date.now()+'.paper-lens-input.json');
    const response=request.replace('-input','-scores');
    const wait=page.waitForEvent('download');
    await page.click('#exportWindows');
    await (await wait).saveAs(request);
    const plan=JSON.parse(fs.readFileSync(request));
    assert.ok(plan.primary>=2&&plan.texts.length>plan.primary);
    if(process.argv.includes('--local')){
      execFileSync(defaultPython(),['-I','-B','scripts/score_file.py','luca',request,'--output',response],{timeout:210000,windowsHide:true});
      await page.setInputFiles('#scoreFile',response);
      await page.locator('#localDialog').waitFor({state:'hidden'});
    }else await page.keyboard.press('Escape');
    await page.click('#exportReview');
    const save=page.waitForEvent('download');
    await page.click('#saveReview');
    const r=JSON.parse(fs.readFileSync(await (await save).path()));
    assert.equal(r.version,'2.1.0');
    assert.equal(r.research.flow.links.length,1);
    assert.equal(r.research.sectionReview[0].active,'introduction');
    if(process.argv.includes('--local')){
      assert.ok(r.research.flow.rows.some(f=>f.local?.engine==='luca'&&Number.isFinite(f.local.raw)));
      assert.equal(r.settings.flowScores,true);
    }
    for(const width of [1360,720,380]){
      await page.setViewportSize({width,height:840});
      await page.waitForTimeout(150);
      await last.locator('summary').first().evaluate(s=>{s.parentElement.open=true;});
      assert.ok(await page.locator('.flowReview').evaluate(n=>n.scrollWidth<=n.clientWidth+1),'overflow '+width);
    }
    assert.deepEqual(errors,[]);
    console.log('2.1 offline UI passed',r.settings.detector.engine,r.research.flow.rows.length,'context rows, 3 widths');
  }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
