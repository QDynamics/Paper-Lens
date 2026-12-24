'use strict';
// Independently verify every setting against the paired paper-level tables.
const {chromium}=require('playwright');
const {readFileSync,writeFileSync,mkdirSync}=require('node:fs');
const {createHash}=require('node:crypto');
const {join,resolve}=require('node:path');
const {pathToFileURL}=require('node:url');
const assert=require('node:assert/strict');

const home=resolve(__dirname,'..'),html='docs/Sections.html',out=join(home,'test-output','sections');
const sha=p=>createHash('sha256').update(readFileSync(join(home,p))).digest('hex');
const data=require('../research/v2/whole-analysis.json');
const notes=require('../research/v2/second-read.json');
const digestPaths=[html,'scripts/section_page.py','test/section-page.cjs','ui/scope.js','ui/scope.css','ui/scope.html',
  'research/v2/whole-analysis.json','research/v2/second-read.json'];
const pct=x=>(100*x).toFixed(1)+'%';
const digits=n=>n.toLocaleString('en-US');
const expectedPoints=r=>[pct(r[2]),r[2]*100,pct(r[3]),pct(r[4]),digits(r[0])+' / '+digits(r[1])];
const radios=['p05','p01'];
const widths=[1360,1024,768,600,390,320];
const methods=['quick','desklib','luca'];
const modes={
  firstToAny:['first','any','any'],
  anyToSection:['any','section','group'],
  fixedToFirst:['fixed','first','first']
};
const boxes=x=>[3,2,1,0].map(i=>x[i]+x[4+i]);
const val=s=>Number(s.replaceAll(',',''));
mkdirSync(out,{recursive:true});
(async()=>{
  const browser=await chromium.launch({headless:true,executablePath:process.env.EDGE_EXE||undefined,
    args:['--disable-background-networking','--disable-sync','--no-first-run']});
  const errors=[],external=[];
  try{
    const ctx=await browser.newContext({offline:true,viewport:{width:1360,height:940}});
    await ctx.route(/^https?:/,r=>{external.push(r.request().url());return r.abort();});
    const page=await ctx.newPage();
    page.setDefaultTimeout(10000);
    page.on('pageerror',e=>errors.push(e.message));
    page.on('console',c=>{if(c.type()==='error')errors.push(c.text());});
    await page.goto(pathToFileURL(join(home,html)).href);
    await page.locator('.point').first().waitFor();
    const choose=async(sel,val)=>page.selectOption('#'+sel,val);
    const layout=async width=>{
      await page.setViewportSize({width,height:960});
      const metrics=await page.evaluate(()=>[
        document.documentElement.scrollWidth,innerWidth,...[...document.querySelectorAll('article,.box,.point')].map(x=>x.scrollWidth-x.clientWidth)]);
      assert(metrics[0]<=metrics[1]&&metrics.slice(2).every(v=>v<=1),JSON.stringify(metrics));
    };
    const capture=async width=>{
      await page.evaluate(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r))));
      await page.screenshot({path:join(out,'section-'+width+'.png'),fullPage:true,timeout:20000});
    };
    await choose('method','desklib');
    for(const width of widths){
      await layout(width);
      if([1360,390].includes(width))await capture(width);
    }
    await layout(1360);
    await page.locator('#ranges summary').press('Enter');
    assert.equal(await page.locator('#ranges').getAttribute('open'),'');
    let seen=0;
    for(const budget of radios){
      await page.check('[name=budget][value='+budget+']');
      for(const [key,group] of Object.entries(data.panels)){
        await choose('panel',key);
        const abstract=key.startsWith('abstract');
        const native=await page.locator('#route option[value=anyToSection]').evaluate(n=>
          [n.disabled,n.matches(':disabled'),n.hasAttribute('disabled')]);
        assert.deepEqual(native,[abstract,abstract,abstract]);
        if(abstract)assert.notEqual(await page.inputValue('#route'),'anyToSection');
        for(const [mode,[a,b,finish]] of Object.entries(modes)){
          if(abstract&&mode==='anyToSection')continue;
          await choose('route',mode);
          for(const k of methods){
            await choose('method',k);
            const report=group[budget],obs=mode==='anyToSection'?report[k].aggregate:report[k];
            const n=obs[a].ref[1];
            const expected=[obs[a].ref,obs[b].ref,obs[a].edit,obs[b].edit].map(expectedPoints);
            const marks=await page.locator('.point').evaluateAll(nodes=>nodes.map(x=>({
              percent:x.querySelector('strong').textContent,width:parseFloat(x.querySelector('.bar-value').getAttribute('width')),
              desc:x.querySelector('svg').getAttribute('aria-label'),count:x.querySelector('strong').parentElement.firstChild.textContent,
              whisker:[...x.querySelectorAll('.bar-ci')].map(y=>[parseFloat(y.getAttribute('x1')),parseFloat(y.getAttribute('x2'))])
            })));
            assert.equal(marks.length,4);
            for(const [i,[p,w,l,r,c]] of expected.entries()){
              assert.equal(marks[i].percent,p);
              assert(Math.abs(marks[i].width-w)<1e-10);
              assert.equal(marks[i].count,c);
              assert(marks[i].desc.includes(l)&&marks[i].desc.includes(r));
              const t=[obs[a].ref,obs[b].ref,obs[a].edit,obs[b].edit][i];
              assert.deepEqual(marks[i].whisker,[[100*t[3],100*t[4]],[100*t[3],100*t[3]],[100*t[4],100*t[4]]]);
            }
            assert((await page.innerText('#cohort')).includes(digits(n)+' 对'));
            const details=await page.innerText('#flow');
            for(const arm of ['ref','edit']){
              const m=obs[mode][arm];
              assert(details.includes('新增 '+digits(m.added)+' 份，取消 '+digits(m.lost)+' 份'));
            }
            const codes=report.triple;
            const x=boxes(codes.ref[finish]),y=boxes(codes.edit[finish]);
            assert.deepEqual((await page.locator('#pairs b').allTextContents()).map(val),x.flatMap((v,i)=>[v,y[i]]));
            const samples=['abstract0','introduction120','figure120'].flatMap(role=>{
              const t=notes.experiments['matched-'+role][budget];
              return [t.measurements.localNeither.variant[0],t.measurements.localEither.reference[0]];
            });
            assert.deepEqual((await page.locator('#transfer b').allTextContents()).map(val),samples);
            const text=await page.innerText('main');
            assert(!/NaN|undefined|Infinity|null/.test(text));
            seen++;
          }
        }
      }
    }
    await choose('panel','introduction-all');
    await choose('route','anyToSection');
    await choose('panel','abstract-all');
    assert.equal(await page.inputValue('#route'),'fixedToFirst');
    await choose('route','firstToAny');
    await page.locator('#route').press('ArrowDown');
    assert.equal(await page.inputValue('#route'),'fixedToFirst');
    await choose('panel','introduction-quant');
    await page.locator('#route').press('ArrowUp');
    assert.equal(await page.inputValue('#route'),'anyToSection');
    for(const width of widths)await layout(width);
    assert.equal(seen,60);
    assert.deepEqual(errors,[]);assert.deepEqual(external,[]);
    const receipt={version:require('../package.json').version,edge:browser.version(),views:seen,
      charts:seen*4,jointCounts:seen*8,stressCounts:seen*6,widths,files:Object.fromEntries(digestPaths.map(k=>[k,sha(k)])),errors,external};
    writeFileSync(join(out,'results.json'),JSON.stringify(receipt,null,2)+'\n');
    console.log('Offline section comparison verified',seen,'settings',seen*4,'rates and intervals');
  }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
