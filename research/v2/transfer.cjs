'use strict';
const {protect,tokenize}=require('../../lib/prose');
const {local}=require('../../lib/detect');
const {contrast}=require('../../lib/contrast');
const {wordPattern,compact}=require('../../lib/structure');
const stats=require('../../lib/body-statistics.json');
const {createInterface}=require('node:readline');
const deny=new Set();
const seq=t=>tokenize(t.toLowerCase());
function screen(words,store=false){
  for(let j=18;j<=words.length;j++){
    const key=words.slice(j-18,j).join(' ');
    if(store)deny.add(key);
    else if(deny.has(key))return true;
  }
  return false;
}
async function run(){
  let records=0;
  const lines=createInterface({input:process.stdin,crlfDelay:Infinity});
  for await(const line of lines){
    const r=JSON.parse(line);
    if(r.set==='dev'||r.set==='ref'){
      let tokens=seq(protect(r.text).text);
      if(r.set==='dev'){
        const start=Math.floor((tokens.length-120)/2);
        if(start<0)throw Error('Short dev input');
        tokens=tokens.slice(start,start+120);
      }
      screen(tokens,true);
      continue;
    }
    const masked=protect(r.text).text;
    const words=Array.from(masked.matchAll(wordPattern));
    const overlap=screen(seq(masked));
    const lengths=r.section==='caption'?[30,60]:r.section==='abstract'?[0]:r.section==='conclusion'?[120]:[60,120];
    for(const size of lengths){
      const n=size||words.length;
      const base={...r,id:r.paper+'-'+r.origin+'-'+r.section+'-'+size,overlap,size,available:words.length};
      if(words.length<n || !size&&(n<80||n>360)){
        delete base.text;
        console.log(JSON.stringify({...base,skip:'length'}));continue;
      }
      const first=r.set==='aig'||r.set==='mixset'?Math.floor((words.length-n)/2):0;
      const last=words[first+n-1];
      const text=compact(size?masked.slice(words[first].index,last.index+last[0].length):masked);
      const result=local(text,'masked');
      if(result.total!==n)throw Error('Token mismatch '+r.paper+' '+result.total+'/'+n);
      const out={...base,n,text,rank:result.meanRank,coverage:result.score};
      if(size&&stats[n])out.contrast=contrast(text,stats[n]);
      console.log(JSON.stringify(out));records++;
    }
  }
  console.error('Known development phrases',deny.size,'eligible excerpts',records);
}
run().catch(e=>{console.error(e.message);process.exitCode=1;});
