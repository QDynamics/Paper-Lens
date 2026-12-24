'use strict';
// Open the extracted kit by its local launch page in an offline browser.
const {chromium}=require('playwright');
const {readFileSync,mkdirSync,writeFileSync}=require('node:fs');
const {join,resolve,basename}=require('node:path');
const {pathToFileURL}=require('node:url');
const {createHash}=require('node:crypto');
const assert=require('node:assert/strict');
const dir=resolve(process.argv[2]),out=resolve('test-output/desktop');
const item=s=>join(dir,s);
const url=s=>pathToFileURL(item(s)).href;
const sha=f=>createHash('sha256').update(readFileSync(f)).digest('hex');
const version=require('../package.json').version;
assert.equal(basename(dir),'Paper Lens '+version);
mkdirSync(out,{recursive:true});
(async()=>{
  const browser=await chromium.launch({headless:true,executablePath:process.env.EDGE_EXE||undefined,
    args:['--disable-background-networking','--disable-sync','--no-first-run']});
  const errors=[],hosts=[],results=[];
  try{
    const ctx=await browser.newContext({offline:true,viewport:{width:1360,height:960}});
    await ctx.route(/^https?:/,route=>{hosts.push(route.request().url());return route.abort();});
    const page=await ctx.newPage();
    page.on('pageerror',e=>errors.push(e.message));
    page.on('console',m=>{if(m.type()==='error')errors.push(m.text());});
    page.setDefaultTimeout(10000);
    const home=async()=>{
      await page.goto(url('Start.html'));
      assert.match(await page.title(),/Paper Lens/);
    };
    const link=async (id,file)=>{
      await page.locator('#'+id).press('Enter');
      await page.waitForURL(url(file));
      assert.equal(page.url(),url(file));
    };
    const capture=async name=>{
      await page.evaluate(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r))));
      await page.screenshot({path:join(out,name+'.png'),fullPage:true,timeout:16000});
    };
    await home();
    const widths=[1360,1000,768,500,390,320];
    for(const width of widths){
      await page.setViewportSize({width,height:880});
      const size=await page.evaluate(()=>[document.documentElement.scrollWidth,innerWidth]);
      assert.ok(size[0]<=size[1],size.join(' > '));
      if([1360,390].includes(width))await capture('start-'+width);
    }
    results.push('Landing page at six widths');
    await page.setViewportSize({width:1320,height:950});
    await link('editor','dist/Paper Lens.html');
    await page.click('#fileButton');await page.click('#study');
    assert.equal(await page.textContent('#issueCount'),'2');
    assert.match(await page.inputValue('#draft'),/In Fig\. 2\(a\), the echo visibility rises/);
    results.push('Editor opens and the fictional manuscript shows both issues');
    await home();await link('drafts','docs/Drafts.html');
    await page.locator('#info mark').first().waitFor({state:'visible'});
    assert.deepEqual(await page.locator('#tiles strong').allTextContents(),['25','42','14','17','0.0%']);
    assert.deepEqual((await page.locator('#info mark').allTextContents()).map(s=>s.trim()),['<','>']);
    results.push('Three-draft view shows the two opposite signs and zero flagged words');
    await page.locator('#pair').press('Enter');
    await page.locator('#info table').waitFor({state:'visible'});
    assert.deepEqual(await page.locator('#tiles strong').allTextContents(),['88','0','0','0','2','0']);
    assert.deepEqual(await page.locator('.matrix td span').allTextContents(),['未越线','越线','未越线','越线']);
    results.push('Two versions separate a changed comparison rule from wording and text alignment');
    await home();await link('compare','docs/Compare.html');
    await page.locator('blockquote').waitFor({state:'visible'});
    assert.match(await page.innerText('#headline'),/1 处判定不同/);
    results.push('Saved-report example has a single differing decision');
    await home();await link('studies','docs/Benchmarks.html');
    await page.locator('#rows button').first().waitFor({state:'visible'});
    assert.equal(await page.locator('#rows button').count(),5);
    results.push('Benchmark controls ready');
    await home();
    await page.locator('summary').filter({hasText:'看引言开头'}).press('Enter');
    await link('scope','docs/Sections.html');
    await page.selectOption('#method','desklib');
    assert.match(await page.innerText('#cohort'),/146 对/);
    assert.match(await page.innerText('#editPlot'),/117 \/ 146/);
    await page.selectOption('#panel','abstract-all');
    assert.match(await page.innerText('#cohort'),/868 对/);
    results.push('Paired section display and method controls ready');
    await home();
    await page.locator('summary').filter({hasText:'两代检测器'}).press('Enter');
    await link('versions','docs/DetectorVersions.html');
    assert.match(await page.innerText('#headline'),/少提示 30 份.*少检出 44 份/);
    await page.locator('#ordered').press('Enter');
    assert.match(await page.innerText('#headline'),/15.6%.*56.0%/);
    results.push('Fixed settings and equal false-positive rate on the same 141 introduction pairs');
    await home();
    const pending=page.waitForEvent('download');
    await page.locator('#vsix').press('Enter');
    const download=await pending;
    const name='paper-lens-'+version+'.vsix';
    assert.equal(download.suggestedFilename(),name);
    assert.equal(sha(await download.path()),sha(item('dist/'+name)));
    results.push('Local VSIX saved without change');
    assert.deepEqual(errors,[]);assert.deepEqual(hosts,[]);
    const fingerprints=Object.fromEntries(['Start.html','dist/Paper Lens.html','docs/Compare.html','docs/Drafts.html','docs/Benchmarks.html','docs/Sections.html','docs/DetectorVersions.html']
      .map(k=>[k,sha(item(k))]));
    const data={version,edge:browser.version(),fingerprints,methods:Object.fromEntries(
      ['test/desktop.py','test/desktop.cjs','scripts/desktop.py','scripts/packaged_docs.py','test/package_links.py'].map(p=>[p,sha(resolve(p))])),widths,results,errors,hosts};
    writeFileSync(join(out,'results.json'),JSON.stringify(data,null,2)+'\n');
    console.log('Offline desktop browser',results.length,'checks passed.',browser.version());
  }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
