'use strict';

// Run manually with explicit user consent. Exactly one fictional request.
// OAuth credentials exist only in this test process. Never print request bodies,
// secrets, browser URLs, authentication parameters, or authorization headers.
const {check,example}=require('../lib/grammarly');
const {remote}=require('../lib/detect');
const {execFile}=require('node:child_process');
if(process.argv[2]!=='--approved-example')throw Error('This optional test needs explicit permission for one live check.');
let cache;
const store={get:async()=>cache,store:async(k,v)=>{cache=v;}};
async function open(url){
  if(process.platform!=='win32')return false;
  return new Promise(resolve=>execFile('rundll32.exe',['url.dll,FileProtocolHandler',url],{windowsHide:true},err=>resolve(!err)));
}
let calls=0;
async function fetcher(u,options){
  if(options?.body && typeof options.body==='string' && options.body.includes('check_ai_generated')){
    const item=JSON.parse(options.body);
    if(item.params?.arguments?.text!==example || ++calls>1)throw Error('Example only');
  }
  const response=await fetch(u,options);
  const url=new URL(u instanceof Request?u.url:u);
  console.log(url.hostname,url.pathname,response.status);
  if(response.status===400){
    try {
      const err=await response.clone().json();
      console.log('Error category',String(err.error||'').replace(/[^a-z_]/g,'').slice(0,45));
    } catch{}
  }
  return response;
}
check(example,{store,progress:console.log,open,fetcher,timeout:360000}).then(results=>{
  const report=remote(example,results);
  console.log(JSON.stringify({score:report.score,passages:report.chunks.length,flagged:report.flagged.length,calls}));
}).catch(e=>{console.error(e.message,'Example requests sent',calls);process.exitCode=1;});
