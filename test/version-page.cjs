'use strict';
// Read independent structured study output, not the CSV parser used by the page.
const assert=require('node:assert/strict');
const {chromium}=require('playwright');
const {readFileSync,writeFileSync,mkdirSync}=require('node:fs');
const {createHash}=require('node:crypto');
const {join,resolve}=require('node:path');
const {pathToFileURL}=require('node:url');
const root=resolve(__dirname,'..'),html='docs/DetectorVersions.html';
const out=join(root,'test-output','version-page');
const get=p=>readFileSync(join(root,p));
const sha=p=>createHash('sha256').update(get(p)).digest('hex');
const panels=JSON.parse(get('research/v2/version-results.json')).panels;
const choices=[
  ['cc-introduction-quant','reworded'],['cc-equal-quant','reworded'],
  ['cc-introduction-all','reworded'],['cc-equal-all','reworded'],
  ['cc-abstract-quant','reworded'],['cc-abstract-all','reworded'],
  ...['mixed','reworded'].flatMap(s=>['aig','aig-equal','field/Astrophysics and Astronomy'].map(g=>[g,s])),
  ['idm','generated'],['pmc-early',null],['pmc-later',null]
];
const paths=[html,'test/version-page.cjs','scripts/version_page.py','ui/version-view.html','ui/version-view.css',
  'ui/version-view.js','research/v2/version-results.json','research/v2/version-rates.csv','research/v2/version-order.csv'];
const digits=n=>n.toLocaleString('en-US');
const pct=n=>(100*n).toFixed(1)+'%';
const delta=(n,auc)=> (n<0?'−':n>0?'+':'')+(Math.abs(n)*(auc?1:100)).toFixed(auc?3:1);
const widths=[1440,1100,980,960,768,720,600,500,390,320];
const engines=['legacy','quick','desklib','luca'];
mkdirSync(out,{recursive:true});
(async()=>{
  const browser=await chromium.launch({headless:true,executablePath:process.env.EDGE_EXE||undefined,
    args:['--disable-background-networking','--disable-sync','--no-first-run']});
  try{
    const ctx=await browser.newContext({offline:true,viewport:{width:1440,height:990},acceptDownloads:true});
    const errors=[],requests=[];
    await ctx.route(/^https?:/,r=>{requests.push(r.request().url());return r.abort();});
    const page=await ctx.newPage();
    page.setDefaultTimeout(7000);
    page.on('pageerror',e=>errors.push(e.message));
    page.on('console',m=>{if(m.type()==='error')errors.push(m.text());});
    await page.goto(pathToFileURL(join(root,html)).href);
    assert.deepEqual(errors,[]);
    assert.equal(await page.locator('#group option').count(),15);
    const screen=async key=>{
      for(const width of widths){
        await page.setViewportSize({width,height:990});
        const spill=await page.evaluate(()=>Array.from(document.querySelectorAll('html,main,.line,.trace,.values,.switch,.matrix,.filters,.plate,button,.pair'))
          .filter(el=>el.clientWidth>0&&el.scrollWidth>el.clientWidth+1).map(el=>[el.tagName,el.id,el.className,el.scrollWidth,el.clientWidth]));
        assert.deepEqual(spill,[],key+' '+width+': '+JSON.stringify(spill));
        if([1440,390].includes(width)){
          await page.evaluate(()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve))));
          await page.screenshot({path:join(out,key+'-'+width+'.png'),fullPage:true,timeout:17000});
        }
      }
      await page.setViewportSize({width:1360,height:1000});
    };
    assert.match(await page.innerText('#headline'),/少提示 30 份.*少检出 44 份/);
    await screen('actual');
    await page.locator('[data-pick=desklib]').press('Enter');
    assert.equal(await page.locator('#focus').inputValue(),'desklib');
    assert.equal(await page.evaluate(()=>document.activeElement.dataset.pick),'desklib');
    assert.match(await page.innerText('#headline'),/少提示 24 份.*多检出 43 份/);
    await page.locator('[data-pick=quick]').click();
    await page.locator('#ordered').press('Enter');
    assert.match(await page.innerText('#headline'),/15.6%.*56.0%/);
    await screen('ordered');
    await page.locator('#actual').press('Space');
    await page.locator('summary').press('Enter');
    const apply=async obj=>page.evaluate(args=>{
      for(const [id,value] of Object.entries(args)){
        const el=document.getElementById(id);
        if(!el||el.disabled||!el.offsetWidth)throw Error('Invalid active control '+id);
        el.value=value;
        if(!el.selectedOptions.length||el.selectedOptions[0].disabled)throw Error('Unavailable value '+id+' '+value);
        el.dispatchEvent(new Event('change',{bubbles:true}));
      }
      return {head:document.querySelector('#headline').innerText,cohort:document.querySelector('#cohort').innerText,
        note:document.querySelector('#interpret').innerText,
        order:document.querySelector('#ordered').disabled,focus:document.querySelector('.line.focus').dataset.engine,
        denominator:document.querySelector('#denominator').innerText,
        rows:[...document.querySelectorAll('#chart [data-engine]')].map(node=>({
          engine:node.dataset.engine,meters:[...node.querySelectorAll('.reading')].map(box=>({
            p:box.querySelector('b').textContent,ci:box.querySelector('em').textContent,
            count:box.querySelector('.count')?.textContent,
            point:parseFloat(box.querySelector('.mark').getAttribute('x1'))/100,
            low:parseFloat(box.querySelector('.interval').getAttribute('x'))/100,
            extent:parseFloat(box.querySelector('.interval').getAttribute('width'))/100
          })),effect:node.querySelector('.effect')?.textContent})),
        cells:[...document.querySelectorAll('.matrix')].map(box=>({
          amounts:[...box.querySelectorAll('.plate b')].map(el=>Number(el.textContent.replaceAll(',',''))),
          detail:box.querySelector('p').textContent
        }))};
    },obj);
    let settings=0,actualRates=0,matrices=0,rankings=0,contrasts=0;
    function check(box,[p,l,h],auc=false){
      const show=auc?v=>v.toFixed(3):pct;
      assert.equal(box.p,show(p));
      assert.equal(box.ci,'['+show(l)+'，'+show(h)+']');
      for(const [x,y] of [[p,box.point],[l,box.low],[h-l,box.extent]])
        assert.ok(Math.abs(x-y)<1e-8,'Incorrect plotted interval');
    }
    function verifyDifference(text,[d,l,h],auc=false){
      assert.ok(text.includes(delta(d,auc)+(auc?'':' 个百分点')),text);
      assert.ok(text.includes('['+delta(l,auc)+'，'+delta(h,auc)+']'),text);
    }
    for(const [i,[key,side]] of choices.entries()){
      const p=panels[key], sides=side?['original',side]:['original'];
      await page.locator('#actual').press('Enter');
      const init=await apply({group:String(i)});
      assert.equal(init.order,!side);
      assert.ok(init.cohort.includes(digits(p.arms.original.n)));
      for(const s of sides){
        const a=p.arms[s];
        for(const field of ['oldTokens','newTokens','available','same','n'])assert.ok(init.denominator.includes(digits(a[field])));
      }
      for(const budget of ['p05','p01'])for(const focus of engines.slice(1)){
        const v=await apply({budget,focus});
        assert.equal(v.focus,focus);
        assert.equal(v.cells.length,sides.length);
        assert.deepEqual(v.rows.map(r=>r.engine),engines);
        for(const r of v.rows){
          assert.equal(r.meters.length,sides.length);
          for(const [j,s] of sides.entries()){
            const a=p.arms[s], rate=r.engine==='legacy'?a.old:a.checks[r.engine][budget].rate;
            check(r.meters[j],rate.slice(2));
            assert.equal(r.meters[j].count,digits(rate[0])+' / '+digits(rate[1]));
            actualRates++;
          }
        }
        for(const [j,s] of sides.entries()){
          const t=p.arms[s].checks[focus][budget].change;
          assert.deepEqual(v.cells[j].amounts,[t.both,t.lost,t.added,t.neither]);
          verifyDifference(v.cells[j].detail,t.difference);
          matrices++;
        }
        settings++;
      }
      if(!side)continue;
      await page.locator('#ordered').press('Enter');
      const abstract=p.section==='abstract';
      assert.equal(await page.locator('#method').isDisabled(),abstract);
      for(const method of (abstract?['raw']:['mean','p05','p01']))
      for(const baseline of ['legacy','rank'])
      for(const metric of ['auc','roc05','roc01','mean05','mean01']){
        const focus=engines[1+settings%3];
        const v=await apply({baseline,metric,focus,...(abstract?{}:{method})});
        const comp=p.comparisons[side],auc=metric==='auc';
        const key=baseline==='legacy'?'minusOldCoverage':'minusOldRank';
        assert.equal(v.focus,focus);
        assert.equal(v.note.includes('一份原稿已超过'),!auc&&comp.nRef*(metric.endsWith('01')?0.01:0.05)<1);
        assert.deepEqual(v.rows.map(r=>r.engine),engines);
        for(const r of v.rows){
          const id=r.engine==='legacy'?baseline:r.engine+'-'+method;
          const obj=comp.methods[id];
          assert.equal(r.meters.length,1);
          check(r.meters[0],obj.observed[metric],auc);
          rankings++;
          if(r.engine!=='legacy'){
            verifyDifference(r.effect,obj[key][metric],auc);
            if(r.engine===focus)verifyDifference(v.cells[0].detail,obj[key][metric],auc);
            contrasts++;
          }
        }
        settings++;
      }
    }
    assert.equal(settings,440);
    await page.locator('#group').selectOption('4');
    await page.locator('#ordered').press('Enter');
    await page.locator('#metric').selectOption('roc01');
    await screen('small');
    await page.locator('#group').selectOption('14');
    assert.equal(await page.locator('#actual').getAttribute('aria-pressed'),'true');
    assert.equal(await page.locator('#ordered').isDisabled(),true);
    assert.equal(await page.locator('#orders').isVisible(),false);
    await screen('original');
    for(const key of ['rates','order']){
      const download=page.waitForEvent('download');
      await page.locator('#'+key+'File').press('Enter');
      const file=await download;
      assert.equal(file.suggestedFilename(),'version-'+key+'.csv');
      assert.deepEqual(readFileSync(await file.path()),get('research/v2/'+file.suggestedFilename()));
    }
    assert.deepEqual(errors,[]);assert.deepEqual(requests,[]);
    const doc={version:require('../package.json').version,edge:browser.version(),widths,settings,actualRates,
      matrices,rankings,contrasts,downloads:2,files:Object.fromEntries(paths.map(f=>[f,sha(f)])),errors,requests};
    writeFileSync(join(out,'results.json'),JSON.stringify(doc,null,2)+'\n');
    console.log('Offline version page passed',settings,actualRates,matrices,rankings,contrasts);
  }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
