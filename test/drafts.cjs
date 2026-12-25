'use strict';
const {chromium}=require('playwright');
const {resolve,join}=require('node:path');
const {pathToFileURL}=require('node:url');
const {mkdirSync,readFileSync,writeFileSync}=require('node:fs');
const {createHash}=require('node:crypto');
const assert=require('node:assert/strict');
const {parse,run}=require('../scripts/analyze.cjs');
const {scan,csv}=require('../ui/draft-review');
const changes=require('../ui/draft-changes');
const {checkTable}=require('../scripts/change-csv.cjs');
const sample=require('../examples/compare-demo.json');
const drafts=['a','b','c'].map(k=>readFileSync('examples/draft-'+k+'.txt','utf8'));
const url=f=>pathToFileURL(resolve(f)).href;
const output=resolve('test-output/drafts');
mkdirSync(output,{recursive:true});
const sha=p=>createHash('sha256').update(readFileSync(p)).digest('hex');
const flags=process.argv.slice(2);
const local=flags.includes('--local');
const widths=[1440,1120,900,768,500,390,320];
const receiptNames=['docs/Drafts.html','test/drafts.cjs','ui/pair-core.js','ui/overlap-core.js','ui/draft-review.js',
  'ui/draft-worker.js','ui/drafts.html','ui/drafts.css','ui/drafts.js','scripts/drafts_page.py',
  'test/change-review.test.js','ui/draft-detail.js','ui/draft-changes.js','scripts/change-csv.cjs',
  'test/ambiguity.test.js','ui/ambiguity.js',
  'examples/selection-a.md','examples/selection-c.md','test/drafts.test.js',...['a','b','c'].map(k=>'examples/draft-'+k+'.txt')];
(async()=>{
  const browser=await chromium.launch({headless:true,executablePath:process.env.EDGE_EXE||undefined,
    args:['--disable-background-networking','--disable-sync','--no-first-run']});
  const errors=[],requests=[],checked=[],real=[],compared=[],long={};
  let workers=0;
  try{
    const ctx=await browser.newContext({offline:true,viewport:{width:1360,height:920},colorScheme:'light'});
    await ctx.route(/^https?:/,route=>{requests.push(route.request().url());return route.abort();});
    const p=await ctx.newPage();
    p.setDefaultTimeout(12000);
    p.on('pageerror',e=>errors.push(e.message));
    p.on('worker',()=>{workers++;});
    p.on('console',e=>{if(e.type()==='error')errors.push(e.text());});
    const key=(sel,b='Enter')=>p.locator(sel).press(b);
    const wait=async id=>p.locator(id).first().waitFor({state:'visible'});
    const has=(id,t)=>p.waitForFunction(([id,t])=>document.querySelector(id)?.textContent.includes(t),[id,t]);
    const marker=async()=>p.locator('#text .selected').getAttribute('data-i');
    const file=async(sel,name,buffer)=>{
      const picker=p.waitForEvent('filechooser');await p.click(sel);
      await (await picker).setFiles({name,mimeType:name.endsWith('.json')?'application/json':'text/plain',
                                     buffer:Buffer.isBuffer(buffer)?buffer:Buffer.from(buffer)});
    };
    const upload=async d=>{
      await file('#loadReport','review.json',JSON.stringify(d));
      await has('#notice','是否对应当前稿 C');
    };
    const inputs=async()=>{
      if(!await p.locator('#a').isVisible())await key('#sources summary');
    };
    const picture=async name=>{
      await p.evaluate(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r))));
      await p.screenshot({path:join(output,name+'.png'),fullPage:true,timeout:17000});
    };
    const size=async width=>{
      await p.setViewportSize({width,height:930});
      const bounds=await p.evaluate(()=>({page:document.documentElement.scrollWidth,width:innerWidth,
        reader:document.getElementById('text').scrollWidth-document.getElementById('text').clientWidth}));
      assert.ok(bounds.page<=bounds.width&&bounds.reader<=1,JSON.stringify(bounds));
    };
    await p.goto(url('docs/Drafts.html'));
    await wait('#info mark');
    assert.deepEqual(await p.locator('#tiles strong').allTextContents(),['25','42','14','17','0.0%']);
    assert.deepEqual((await p.locator('#info mark').allTextContents()).map(s=>s.trim()),['<','>']);
    assert.equal(await p.locator('#text .flag').count(),0);
    assert.equal(await marker(),'25');
    for(const width of widths)await size(width);
    await picture('narrow');
    await size(1360);await picture('overview');
    checked.push('UTF-16 locations, two opposing signs, four match counts, zero flagged, seven widths');
    await key('#text','ArrowRight');await has('#info .focus','visibility');
    assert.equal(await marker(),'26');
    await key('[data-n="3"]');await wait('#info .source:nth-of-type(3)');
    assert.equal(await p.locator('#info blockquote').count(),2);
    await key('[data-n="0"]');await has('#info','没有包含');
    await p.locator('[data-i="0"]').click();await has('#info .sourcehead','参考稿 A');
    await p.selectOption('#length','6');await has('#info .sourcehead','参考稿 B');
    await p.selectOption('#length','18');await wait('#info mark');
    const fromNode=await scan({texts:drafts,length:18});
    assert.deepEqual((await p.locator('#tiles strong').allTextContents()).slice(0,4).map(Number),
                      [1,2,3,0].map(i=>fromNode.view.counts[i]));
    await p.selectOption('#length','10');await wait('#info mark');
    checked.push('Click, arrow key, shared and unmatched locations, all match lengths');
    await inputs();
    for(const width of widths)await size(width);
    await size(1360);await picture('inputs');
    await p.fill('#b',drafts[1].trimEnd()+'\n\n'+drafts[1]);
    assert.ok(await p.locator('#result').isHidden());assert.ok(await p.locator('#download').isDisabled());
    await key('#run');await has('#info','1/2');
    await key('.sourcehead button');await has('#info','2/2');
    await has('#info .sourcehead','第 9 行');
    checked.push('Edits invalidate analysis and repeated references expose distinct positions');
    await key('#clear');
    for(const k of ['a','b','c']){
      assert.equal(await p.inputValue('#'+k),'');
      const t=(k==='c'?sample.source:drafts[k==='a'?0:1]);
      await file('[data-pick="'+k+'"]','draft-'+k+'.md','\ufeff'+t.replace(/\r?\n/g,'\r\n'));
      await p.waitForFunction(([k,t])=>document.getElementById(k).value===t,[k,t.replace(/\r?\n/g,'\n')]);
    }
    await upload(sample.a);
    await key('#run');await has('#setting','已载入报告');await wait('#info .stats');
    assert.equal(await p.locator('#text .flag').count(),69);
    await key('[data-n="4"]');await has('.stats','超过参考线');
    await has('#setting','通用');await picture('flag');
    const pending=p.waitForEvent('download');await key('#download');
    const download=await pending;
    const a=await scan({texts:[drafts[0],drafts[1],sample.source],report:sample.a});
    const sheet=readFileSync(await download.path(),'utf8');
    assert.equal(sheet,csv(a.view));assert.doesNotMatch(sheet,/Photon|polariz|coincidence|download|\.md|sha256/);
    checked.push('Load three BOM/CRLF drafts, attach genuine general report and export position-only CSV');
    await inputs();await upload(sample.b);await key('#run');await wait('#info .stats');
    assert.equal(await p.locator('#text .flag').count(),0);
    await has('#setting','物理');
    await inputs();await p.fill('#c',sample.source.replace('Photon','Proton'));
    assert.ok(await p.locator('#loaded').isHidden());
    await upload(sample.a);await key('#run');await has('#notice','指纹不同');
    assert.ok(await p.locator('#result').isHidden());
    await p.fill('#c',sample.source);
    const damaged=structuredClone(sample.a);
    damaged.research.windows[0].reference.threshold++;
    await upload(damaged);await key('#run');await has('#notice','阈值');
    assert.ok(await p.locator('#result').isHidden());
    await key('#remove');
    await file('[data-pick="a"]','not-utf8.txt',Buffer.from([0xc3,0x28]));
    await has('#notice','未载入');
    checked.push('Physics report, stale text, modified cutoff, rejection of malformed UTF-8');

    if(local){
      for(const engine of ['desklib','luca']){
        const r=await run(parse(['examples/coincidence.md','--engine',engine,'--cpu']));
        await inputs();await upload(r);await key('#run');await wait('#info .stats');
        await has('#setting',engine==='desklib'?'Desklib':'Lukkinen');
        const o=await scan({texts:[drafts[0],drafts[1],sample.source],report:r});
        const {alertWords,checked:assessed,compared,coverage}=r.research.summary;
        assert.equal(o.view.summary.alertWords,alertWords);
        assert.equal(await p.locator('#tiles strong').last().textContent(),coverage.toFixed(1)+'%');
        await has('#summary','没有重新运行分类器');
        assert.equal(o.view.report,true);
        const {device,precision,revision}=r.settings.detector;
        assert.equal(device,'cpu');assert.equal(precision,'fp32');
        const imported=structuredClone(r);
        imported.settings.detector.source='imported-unverified';
        await inputs();await upload(imported);await key('#run');await has('#summary','来源未经验证');
        real.push({engine,assessed,alertWords,compared,coverage,device,precision,revision});
      }
      checked.push('Reopened real CPU reports for two local classifiers on the same fictional source');
    }
    await inputs();await upload(sample.b);
    await file('#loadReport','broken.json','{}');await has('#notice','未载入');
    assert.ok(await p.locator('#loaded').isHidden());
    assert.ok(await p.locator('#download').isDisabled());
    const set=async texts=>{for(let i=0;i<3;i++)await p.fill('#'+'abc'[i],texts[i]);};
    await key('#clear');await key('#run');await has('#notice','请分别填写');
    await set(Array(3).fill('Red blue green yellow black white'));
    await key('#run');await has('#notice','足够长');
    await p.selectOption('#length','6');await key('#run');await has('#info','没有进入主窗口');
    assert.equal(await p.locator('#tiles strong').last().textContent(),'—');
    assert.ok(await p.locator('[data-n="4"]').isDisabled());
    checked.push('A rejected replacement clears the prior report. Six words match but remain unscored');
    await key('#clear');
    const hostile='<img src=x onerror="window.injected=true"> <script>window.injected=true</script>';
    await set([drafts[0],drafts[1],hostile+'\n\n'+drafts[2]]);
    await key('#run');await wait('#info .stats');await has('#text',hostile);
    assert.equal(await p.locator('#text img,#text script').count(),0);
    assert.equal(await p.evaluate(()=>!!window.injected),false);
    checked.push('Text pasted with markup is displayed literally');
    await key('#clear');
    const longDrafts=drafts.map(v=>(v.trim()+'\n\n').repeat(90));
    await set(longDrafts);
    const start=Date.now();
    await key('#run');await wait('#info .stats');
    long.elapsedMs=Date.now()-start;long.words=8820;long.current=await p.locator('#size').textContent();
    assert.ok(long.current.includes('8,820'),long.current);
    await key('#more');await wait('#info .stats');
    assert.equal(await marker(),'155');
    await key('#text','ArrowLeft');await wait('#info .stats');
    assert.equal(await marker(),'154');
    await key('#more');await key('#back');assert.equal(await marker(),'0');
    await size(390);await size(1360);
    await inputs();
    await p.evaluate(()=>{document.getElementById('run').click();document.getElementById('clear').click();});
    await has('#notice','已清空');
    await p.waitForTimeout(350);
    assert.equal(await p.locator('#text').textContent(),'');
    assert.ok(await p.locator('#result').isHidden());
    assert.ok(await p.locator('#download').isDisabled());
    for(const k of ['a','b','c'])assert.equal(await p.inputValue('#'+k),'');
    assert.deepEqual(await p.evaluate(()=>[localStorage.length,sessionStorage.length]),[0,0]);
    await p.reload();await wait('#info mark');await has('#notice','虚构示例');
    checked.push('8,820-word layout, cross-page keys, cancelling a scan, clear and reload without saved text');
    // The same page must support two drafts alone. The previous three-way
    // reading is invalidated, and a hidden B never participates.
    await key('#pair');await wait('#info table');
    const readCounts=async()=> (await p.locator('#tiles strong').allTextContents()).map(t=>Number(t.replaceAll(',','')));
    const checkPair=async()=>{
      assert.deepEqual(await readCounts(),[88,0,0,0,2,0]);
      assert.equal(await p.locator('#text .flag').count(),90);
      assert.deepEqual(await p.locator('.matrix td span').allTextContents(),['未越线','越线','未越线','越线']);
      assert.equal(await p.locator('.matrix td.actual').count(),2);
    };
    await checkPair();
    for(const width of widths)await size(width);
    await p.mouse.click(3,4);await picture('changes-compact');await size(1360);await picture('changes');
    const pathChange=name=>readFileSync('examples/selection-'+name+'.md','utf8');
    const versions=[pathChange('a'),'',pathChange('c')];
    const same=await changes.scan({texts:versions});
    const outputPair=p.waitForEvent('download');await key('#download');
    const filePair=await outputPair;
    const table=readFileSync(await filePair.path(),'utf8');
    assert.equal(table,changes.csv(same.view));assert.ok(checkTable(table));
    assert.doesNotMatch(table,/Photon|noise|coincidence|sha256/);
    await key('.readout:first-child summary');await has('.readout:first-child blockquote','presence of noise');
    await key('#text','ArrowRight');await has('#info .focus','coincidence');
    await key('[data-n="0"]');await has('#info .focus','background');
    assert.equal(await p.locator('#info table').count(),0);
    await key('#triple');await wait('#info mark');assert.equal(await p.locator('#text .flag').count(),0);
    await key('#pair');await wait('#info table');await checkPair();
    checked.push('Two versions at seven widths, both cross-readings, window text, six counts, switch and CSV bytes');
    await key('#clear');await key('#run');await has('#notice','请填写旧稿');
    await p.fill('#a',versions[0]);await p.fill('#c',versions[2]);
    assert.ok(await p.locator('#b').isHidden());
    await key('#run');await wait('#info table');await checkPair();
    const readPrior=async x=>{
      await file('#loadPrior','earlier.json',JSON.stringify(x));await has('#notice','对应旧稿 A');
    };
    const reports=[];
    for(const file of ['examples/selection-a.md','examples/selection-c.md'])reports.push(await run(parse([file])));
    await inputs();await readPrior(reports[0]);
    await key('#run');await has('#notice','同时提供');
    await upload(reports[1]);await key('#run');await wait('#info table');
    await has('#setting','已载入报告');await checkPair();
    await inputs();await p.fill('#a',versions[0]+' New text.');
    assert.ok(await p.locator('#result').isHidden());assert.ok(await p.locator('#removePrior').isHidden());
    assert.ok(await p.locator('#remove').isVisible());
    await readPrior(reports[0]);await key('#run');await has('#notice','旧稿 A 与对应报告');
    await p.fill('#a',versions[0]);await readPrior(reports[0]);
    await p.fill('#c',versions[2]+' New text.');
    assert.ok(await p.locator('#remove').isHidden());assert.ok(await p.locator('#removePrior').isVisible());
    await upload(reports[1]);await key('#run');await has('#notice','当前稿 C 与对应报告');
    await p.fill('#c',versions[2]);await upload(reports[1]);
    const other=await run(parse(['examples/selection-a.md','--budget','p01']));
    await readPrior(other);await key('#run');await has('#notice','需要使用相同的');
    await key('#removePrior');await key('#remove');
    assert.ok(await p.locator('#format').isEnabled());
    checked.push('Two real quick reports, missing document, changed A or C, stale fingerprints, incompatible budget, remove');
    // Hold an ordinary File read at its asynchronous boundary. A new run
    // must never mix an older C with the newly chosen A.
    const delayed=async()=>{
      await p.evaluate(()=>{
        const read=File.prototype.arrayBuffer;
        File.prototype.arrayBuffer=async function(){
          File.prototype.arrayBuffer=read;
          const value=await read.call(this);
          return await new Promise(resolve=>{window.endDraftRead=()=>resolve(value);});
        };
      });
      await file('#loadReport','newer.json',JSON.stringify(reports[1]));
      await p.waitForFunction(()=>typeof window.endDraftRead==='function');
      assert.ok(await p.isDisabled('#run'));
      assert.ok(await p.isDisabled('#loadPrior'));
    };
    const finishRead=async()=>{
      await p.evaluate(()=>{window.endDraftRead();delete window.endDraftRead;});
      await p.waitForFunction(()=>!document.querySelector('#run').disabled);
    };
    await readPrior(reports[0]);await delayed();await finishRead();await has('#notice','是否对应当前稿 C');
    await key('#run');await wait('#info table');await checkPair();
    await inputs();await delayed();await p.fill('#c',versions[2]+' Revised.');await finishRead();
    assert.ok(await p.isHidden('#remove')&&await p.isVisible('#removePrior'));
    await p.fill('#c',versions[2]);await key('#removePrior');
    checked.push('Held file read blocks early checks and editing C discards the pending report');
    if(local){
      const variants=[];
      for(const engine of ['desklib','luca']){
        const rows=[];
        for(const name of ['a','c'])rows.push(await run(parse(['examples/selection-'+name+'.md','--engine',engine,'--cpu'])));
        variants.push(rows);
        await inputs();await readPrior(rows[0]);await upload(rows[1]);await key('#run');
        try{await wait('#info table');}catch(e){
          console.error('Read two local reports',engine,await p.textContent('#notice'),errors);throw e;
        }
        const o=await changes.scan({texts:versions,priorReport:rows[0],report:rows[1]});
        await has('#summary','外接读数未重跑');
        const v=o.view;
        assert.equal(v.matched,88);assert.equal(v.paired,88);
        assert.deepEqual(await readCounts(),[1,2,3,4,0,5].map(i=>v.counts[i]));
        assert.deepEqual(await p.locator('.matrix td span').allTextContents(),v.grid.flat().map(r=>r.above?'越线':'未越线'));
        assert.equal(v.grid[0][0].raw,v.grid[0][1].raw);assert.equal(v.grid[1][0].raw,v.grid[1][1].raw);
        assert.equal(v.grid[0][0].raw,rows[0].research.windows[0].raw);
        assert.equal(v.grid[1][1].raw,rows[1].research.windows[0].raw);
        const txn=p.waitForEvent('download');await key('#download');
        assert.equal(readFileSync(await (await txn).path(),'utf8'),changes.csv(v));
        compared.push({engine,device:v.settings.device,precision:v.settings.precision,matched:v.matched,counts:v.counts,
          sizes:[v.sizes[0],v.sizes[2]],grid:v.grid});
      }
      await inputs();await readPrior(variants[0][0]);await key('#run');await has('#notice','需要使用相同的');
      checked.push('Four separate local CPU reports, both sets of cutoffs, both CSV files, reject mixed classifier selections');
    }
    await key('#clear');
    const fixture=n=>Array.from({length:n},(_,j)=>'field'+(j+1)).join(' ');
    const setTwo=async(a,c)=>{
      await inputs();await p.fill('#a',a);await p.fill('#c',c);
      await key('#run');await wait('#info .stats');
    };
    await setTwo(fixture(149),fixture(150));
    assert.equal(await p.locator('#info table').count(),0);
    await has('#summary','149 个对齐词换了参照');
    await p.locator('#text [data-i="76"]').click();await has('.readout:nth-child(2)','窗口 2');
    await inputs();await p.selectOption('#profile','abstract');
    await setTwo(fixture(79),fixture(80));assert.deepEqual(await readCounts(),[0,0,0,0,1,79]);
    await key('[data-n="5"]');await has('#info','无法判断');
    await inputs();await p.selectOption('#profile','figure');
    await setTwo(fixture(89),fixture(90));await wait('#info table');
    await has('#setting','图段');await size(390);await size(1360);
    const plain=fixture(32);
    await setTwo(plain.replace('16 field17','16 < field17'),plain.replace('16 field17','16 > field17'));
    assert.deepEqual(await readCounts(),[0,0,0,0,2,30]);
    await key('[data-n="0"]');await has('#info','串内字符有变化');
    await setTwo(plain+'\n\n'+plain,plain);
    await has('#info','重复出现');assert.deepEqual(await readCounts(),[0,0,0,0,32,0]);
    checked.push('One-to-two transition at 150, unsupported short abstract, figure role, changed sign and repeated phrasing');
    await inputs();await p.selectOption('#profile','auto');
    const forms=["With the shutter closed we measured the stray photon count for each detector with a sub-milliwatt incident beam.\n\nAt the higher bias we measured the stray photon count for each detector over ten cycles.","With the shutter closed we measured the stray photon count for each detector with a sub-microwatt incident beam.\n\nAt the higher bias we measured the stray photon count for each detector over ten cycles."];
    await setTwo(...forms);
    await has('#cautionTools','19 个对齐词需核对');
    assert.equal(await p.locator('#text .ambiguous').count(),19);
    const countsBefore=await readCounts();
    await key('#cautionTools button:first-of-type');
    await has('.ambiguity','sub-microwatt');
    assert.deepEqual(await p.locator('.surface blockquote').allTextContents(),['sub-milliwatt','sub-microwatt']);
    await picture('ambiguity');
    for(const width of widths)await size(width);
    await size(1360);
    await key('#cautionTools button:last-of-type');await has('.ambiguity','第 1 行');assert.equal(await marker(),'23');
    await key('#cautionTools button:last-of-type');await has('.ambiguity','第 3 行');assert.equal(await marker(),'4');
    assert.deepEqual(await readCounts(),countsBefore);
    const expected=await changes.scan({texts:[forms[0],'',forms[1]]});
    const pick=p.waitForEvent('download');await key('#download');
    assert.equal(readFileSync(await (await pick).path(),'utf8'),changes.csv(expected.view));
    await inputs();await p.fill('#a',forms[0]+' X');
    assert.equal(await p.locator('#cautionTools button').count(),0);
    checked.push('Both compound forms, alternate six-word contexts, seven widths, keyboard cycling, CSV and edit reset');
    await setTwo(longDrafts[0],longDrafts[2]);
    assert.equal((await readCounts()).reduce((x,y)=>x+y),8820);
    await key('#more');await wait('#info .stats');assert.equal(await marker(),'155');
    await key('#back');assert.equal(await marker(),'0');
    await key('#triple');assert.ok(await p.locator('#result').isHidden());
    assert.equal(await p.inputValue('#b'),'');
    await p.fill('#b','A hidden draft is not transferred.');
    await key('#pair');await key('#run');await wait('#info .stats');
    assert.equal((await readCounts()).reduce((x,y)=>x+y),8820);
    await key('#triple');assert.equal(await p.inputValue('#b'),'A hidden draft is not transferred.');
    await key('#clear');assert.deepEqual(await p.evaluate(()=>[localStorage.length,sessionStorage.length]),[0,0]);
    checked.push('Repeated 8,820-word paired draft, paging and switching modes preserves inactive input and discards stale results');
    assert.ok(workers>=20);
    assert.deepEqual(errors,[]);assert.deepEqual(requests,[]);
    const receipt={version:require('../package.json').version,files:Object.fromEntries(receiptNames.map(s=>[s,sha(s)])),
      widths,checked,real,compared,long,engine:browser.version(),workers,errors,requests};
    writeFileSync(join(output,local?'local-receipt.json':'receipt.json'),JSON.stringify(receipt,null,2)+'\n');
    console.log(JSON.stringify({...receipt,files:Object.keys(receipt.files).length}));
  }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
