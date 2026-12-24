'use strict';
// Offline browser QA for the comparison page. No classifier or inference API.
const {chromium}=require('playwright');
const {readFileSync,mkdirSync}=require('node:fs');
const {join,resolve}=require('node:path');
const {pathToFileURL}=require('node:url');
const assert=require('node:assert/strict');
const out=resolve('test-output/benchmarks');
const audit=require('../research/v2/cutoff-audit.json').panels;
const fresh=require('../research/v2/results/matched-evaluation.json').all;
const versions=require('../research/v2/quantum-revisions/evaluation.json');
const budgets=['p05','p01'];
const pct=x=>(x*100).toFixed(2)+'%';
const diff=x=>(Math.abs(x)<.00005?'':x<0?'−':'+')+Math.abs(100*x).toFixed(2);
const exact=(values,fn)=>fn(values[0])+' ['+fn(values[1])+', '+fn(values[2])+']';
const num=x=>x.toLocaleString('en-US');
const url=pathToFileURL(resolve('docs/Benchmarks.html')).href;
mkdirSync(out,{recursive:true});
(async()=>{
  const browser=await chromium.launch({headless:true,executablePath:process.env.EDGE_EXE||undefined,
    args:['--disable-background-networking','--disable-sync','--no-first-run']});
  const errors=[],external=[];
  try {
    const ctx=await browser.newContext({offline:true,viewport:{width:1430,height:960}});
    await ctx.route(/^https?:/,route=>{external.push(route.request().url());return route.abort();});
    const page=await ctx.newPage();
    page.setDefaultTimeout(3200);
    page.on('pageerror',e=>errors.push(e.message));
    page.on('console',c=>{if(c.type()==='error')errors.push(c.text());});
    await page.goto(url);
    async function capture(name){
      await page.evaluate(()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(()=>resolve()))));
      return page.screenshot({path:join(out,name+'.png'),fullPage:true,timeout:10000});
    }
    const switchTo=(key,value)=>page.locator('[data-'+key+'="'+value+'"]').click();
    const mobile=async width=>{
      await page.setViewportSize({width,height:820});
      const size=await page.evaluate(()=>[document.documentElement.scrollWidth,innerWidth]);
      assert.ok(size[0]<=size[1],size.join(' > '));
    };
    assert.deepEqual(errors,[]);
    assert.equal(await page.locator('#rows button').count(),5);
    await capture('archive');
    await page.locator('button[data-method="rank"]').press('Enter');
    assert.match(await page.locator('#dtitle').innerText(),/比较基准/);
    await page.locator('button[data-method="combined"]').press('Space');
    assert.match(await page.locator('.big').innerText(),/\+22\.17/);
    await page.locator('#other').press('Enter');
    assert.match(await page.locator('.big').innerText(),/3 \/ 58/);
    assert.match(await page.locator('#scope').innerText(),/长度不足/);
    await capture('revision');
    await switchTo('role','introduction');
    assert.match(await page.locator('.interpret').innerText(),/38 份/);
    await mobile(390);
    await capture('introduction-mobile');
    await page.locator('#other').click();
    await switchTo('role','figure');
    await page.selectOption('#cohort','cue');
    assert.match(await page.locator('.bounds').innerText(),/含零/);
    await capture('figure-mobile');
    await page.locator('#precision summary').click();
    await page.locator('#files summary').click();
    for (const width of [320,360,390,412,550,572,620,740,768,800,960,970,1024,1160,1280,1430]) {
      await mobile(width);
    }
    await capture('subgroup');
    assert.deepEqual(errors,[]);
    assert.deepEqual(external,[]);


    const groups=[];
    for (const [name,z] of Object.entries(audit)) {
      const [role,group,phase,task]=name.split('/');
      groups.push({name,family:'archive',role,cohort:task?group+'/'+phase:group,task,
        n:z.originals,m:z.variants,first:z.first,records:b=>z.budgets[b]});
    }
    for (const role of ['abstract','introduction','figure']) {
      const raw=fresh[role==='abstract'?'app':'equal'].roles[role];
      const records=b=>Object.fromEntries(Object.entries(raw.methods).map(([k,v])=>{
        const {fpr,tpr}=v[b];
        return [k,{historicalCounts:[fpr[0],tpr[0]],joint:{fpr:fpr.slice(2),tpr:tpr.slice(2)},auc:v.auc}];
      }));
      groups.push({name:'draft/'+role,family:'fresh',role,cohort:'draft',n:raw.compared,m:raw.compared,records});
    }
    for (const key of ['light','rewrite']) {
      const {n,methods}=versions.edits[key].main;
      const records=b=>Object.fromEntries(Object.entries(methods).map(([k,v])=>{
        const fpr=v[b].old.rate,tpr=v[b].detected.rate;
        return [k,{historicalCounts:[fpr[0],tpr[0]],joint:{fpr:fpr.slice(2),tpr:tpr.slice(2)},auc:[v.auc,...v.interval]}];
      }));
      groups.push({name:'revision/'+key,family:'fresh',role:'abstract',cohort:key,n,m:n,records});
    }
    let checked=0,downloads=0,measures=0;
    for (const g of groups) {
      await switchTo('family',g.family);
      await switchTo('role',g.role);
      if (await page.locator('#cohort').isEnabled()) await page.selectOption('#cohort',g.cohort);
      if(g.task) await page.selectOption('#task',g.task);
      for (const b of budgets) {
        await switchTo('budget',b);
        const src=g.records(b);
        const file=await Promise.all([page.waitForEvent('download'),page.locator('#export').click()]).then(a=>a[0]);
        assert.equal(file.suggestedFilename(),'PaperLens-'+g.name.replaceAll('/','-')+'-'+b+'.csv');
        const csv=readFileSync(await file.path(),'utf8');
        await file.delete();
        const [head,...data]=csv.trim().split(/\r?\n/).map(line=>line.split(','));
        assert.equal(head.length,40);
        assert.equal(new Set(head).size,head.length);
        assert.equal(data.length,Object.keys(src).length);
        const charts=await page.evaluate(()=>[...document.querySelectorAll('#rows button')].map(el=>({
          name:el.dataset.method,
          points:[...el.querySelectorAll('.metric')].map(m=>({
            count:m.querySelector('.counts').textContent,rate:m.querySelector('.rate').textContent,
            center:parseFloat(m.querySelector('circle').getAttribute('cx')),
            ends:[...m.querySelectorAll('line[stroke="currentColor"]')].slice(1).map(n=>parseFloat(n.getAttribute('x1'))),
          })),
        })));
        assert.equal(data.length,charts.length);
        const tables=await page.evaluate(()=>[...document.querySelectorAll('#values table')].map(
          t=>[...t.tBodies[0].rows].map(tr=>[...tr.cells].slice(1).map(cell=>cell.textContent))));
        assert.equal(tables.length,g.first?2:1);
        const place=await page.locator('#provenance').innerText();
        assert.ok(place.includes(b));
        for(const [i,{name,points}] of charts.entries()){
          const v=src[name];
          assert.ok(v,name);
          await page.locator('button[data-method="'+name+'"]').press('Enter');
          const value=await page.locator('.big').textContent();
          const target=b==='p05'?.05:.01;
          if (g.first) {
            assert.equal(value,v.delta?diff(v.delta.rocAt[0])+'个百分点':pct(v.joint.rocAt[0]));
            assert.deepEqual(tables[1][i],[exact(v.joint.rocAt,pct),exact(v.joint.meanLowRoc,pct),
              ...(v.delta?[exact(v.delta.rocAt,diff),exact(v.delta.meanLowRoc,diff)]:['基准','基准'])]);
          } else {
            assert.equal(value,v.historicalCounts[1]+' / '+g.m);
          }
          assert.deepEqual(tables[0][i],[exact(v.joint.fpr,pct),exact(v.joint.tpr,pct),...(g.first?
            [exact(v.cut,a=>a.toFixed(4)),v.thresholdSensitive.map(num).join(' / ')]:[exact(v.auc,a=>a.toFixed(3))])]);
          assert.equal(points.length,2);
          for(const [j,p] of points.entries()){
            const a=j?v.joint.tpr:v.joint.fpr,max=j?1:g.first?.12:.30;
            assert.equal(p.rate,pct(a[0]));
            assert.equal(p.count,num(v.historicalCounts[j])+' / '+num(j?g.m:g.n));
            assert.equal(p.ends.length,2);
            [p.center,...p.ends].forEach((x,h)=>assert.ok(Math.abs(x*max/100-a[h])<1e-10));
          }
          const e=[g.name,target,name,g.first||'',g.n,g.m,...v.historicalCounts,...(v.thresholdSensitive||['',''])];
          for(const series of [v.joint,v.delta]){
            for(const k of ['fpr','tpr','rocAt','meanLowRoc'])e.push(...(series?.[k]||['','','']));
          }
          e.push(...(v.cut||['','','']),...(v.auc||['','','']));
          assert.deepEqual(data[i],e.map(String));
          measures+=e.length;
          checked++;
        }
        await mobile(375);
        await mobile(1430);
        downloads++;
      }
    }
    assert.deepEqual(errors,[]);
    assert.deepEqual(external,[]);
    assert.deepEqual([groups.length,downloads,checked],[21,42,192]);
    console.log(groups.length,'panels,',downloads,'CSV exports,',checked,'methods with intervals,',measures,'fields verified.');
    console.log('Offline visual checks passed. No external requests or errors.');
  } finally {await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
