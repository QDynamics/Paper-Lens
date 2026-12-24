'use strict';
const fs=require('node:fs');
const {performance}=require('node:perf_hooks');
const os=require('node:os');
const path=require('node:path');
const {analyze,compactReview,createCache}=require('../../lib/manuscript');
const {local}=require('../../lib/detect');
const samples=require('../../test/fixtures/generated.json');
const {tokenize}=require('../../lib/prose');
const stats=values=>{
  const x=[...values].sort((a,b)=>a-b);
  return {n:x.length,min:x[0],median:x[Math.ceil(.5*x.length)-1],p95:x[Math.ceil(.95*x.length)-1],max:x.at(-1)};
};
const sample=n=>{
  const prose=samples.map(x=>x.text).join('\n\n');
  const raw=prose.repeat(1+Math.ceil(n/tokenize(prose).length));
  const w=Array.from(raw.matchAll(/[\p{L}\p{N}]+(?:['’][\p{L}\p{N}]+)*/gu))[n-1];
  return raw.slice(0,w.index+w[0].length)+'.';
};
const timings=[];
for(const n of [129,2000,8409,32000]){
  const count=n<30000?24:12;
  const src=sample(n);
  const samples={legacy:[],coldCache:[],edited:[],transfer:[]};
  let cache=createCache();
  let report;
  for(let i=0;i<count;i++){
    const t=performance.now();
    local(src);
    const u=performance.now();
    report=analyze(src,'auto',{},createCache());
    const v=performance.now();
    const changed=src.replace('quantum','quantum'+i);
    analyze(changed,'auto',{},cache);
    const w=performance.now();
    structuredClone(compactReview(report));
    const last=performance.now();
    samples.legacy.push(u-t);
    samples.coldCache.push(v-u);
    samples.edited.push(w-v);
    samples.transfer.push(last-w);
  }
  const r={input:n,prose:report.summary.total,windows:report.blocks.length,
    timingsMs:Object.fromEntries(Object.entries(samples).map(([k,v])=>[k,stats(v)]))};
  timings.push(r);
  console.log(n,'p95',Object.values(r.timingsMs).map(x=>Math.round(x.p95)));
}
const output=path.resolve(__dirname,'../../test-output/benchmark');
fs.mkdirSync(output,{recursive:true});
fs.writeFileSync(path.join(output,'latency.json'),JSON.stringify({cpu:os.cpus()[0]?.model,
  platform:process.platform,arch:process.arch,node:process.version,timings},null,2)+'\n');
