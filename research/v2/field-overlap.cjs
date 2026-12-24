'use strict';
// Exact 18-word overlaps. Hash buckets only locate candidate strings.
// Every token is checked before marking either paper for exclusion.
const {createInterface}=require('node:readline');
const {protect}=require('../../lib/prose');
const {norm}=require('./ledger-input.cjs');
const N=18,SHIFT=19,BLOCK=(1<<SHIFT)-1;
const clean=(text,kind)=>norm(protect(text,kind).text);
class Index{
  constructor(bits=23){
    this.head=new Uint32Array(1<<bits);
    this.strings=new Map();
    this.next=[];this.words=[];this.by=[];
    this.used=1;
    this.earlier=new Set();
    this.other=new Set();
  }
  intern(term){
    if(!this.strings.has(term))this.strings.set(term,this.strings.size+1);
    return this.strings.get(term);
  }
  add(tokens,paper=0){
    const store=paper>0;
    if(tokens.length<N)return;
    const ids=store?tokens.map(w=>this.intern(w)):tokens.map(w=>this.strings.get(w)||0);
    const offset=this.used;
    if(store){
      if(this.used+ids.length>=2**32)throw Error('Too many input tokens for exact index');
      for(const v of ids){
        const k=this.used>>>SHIFT;
        if(!this.words[k]){
          for(const pool of [this.words,this.by,this.next])pool[k]=new Uint32Array(1<<SHIFT);
        }
        this.words[k][this.used&BLOCK]=v;
        this.used++;
      }
    }
    let from=0;
    for(let end=0;end<ids.length;end++){
      if(!ids[end]){from=end+1;continue;}
      const i=end-N+1;
      if(i<from)continue;
      let hash=0;
      for(let j=i;j<=end;j++)hash=Math.imul(hash^ids[j],16777619);
      const bucket=(hash^(hash>>>13))&(this.head.length-1);
      let duplicate=false;
      for(let p=this.head[bucket];p;p=this.next[p>>>SHIFT][p&BLOCK]){
        let k=0;
        for(;k<N;k++){
          const u=p+k;
          if(this.words[u>>>SHIFT][u&BLOCK]!==ids[i+k])break;
        }
        if(k!==N)continue;
        duplicate=true;
        const other=this.by[p>>>SHIFT][p&BLOCK];
        if(!store)this.earlier.add(other);
        else if(other!==paper){this.other.add(paper);this.other.add(other);}
        break; // One owner suffices. Any other owners already failed the across-paper check.
      }
      if(store&&!duplicate){
        const v=offset+i;
        this.by[v>>>SHIFT][v&BLOCK]=paper;
        this.next[v>>>SHIFT][v&BLOCK]=this.head[bucket];
        this.head[bucket]=v;
      }
    }
  }
}
async function run(){
  const index=new Index();
  let previous=0,candidates=0;
  for await(const line of createInterface({input:process.stdin,crlfDelay:Infinity})){
    const row=JSON.parse(line);
    if(row.reference){
      const words=clean(row.text,row.reference==='historical'?'plain':'auto');
      if(row.reference==='dev'){
        const mid=Math.floor((words.length-120)/2);
        words.splice(mid+120);words.splice(0,mid);
      }
      index.add(words);
      if(++previous%100000===0)console.error(previous,'prior texts');
    }else{
      if(previous||!Number.isSafeInteger(row.owner)||row.owner<=0)throw Error('Invalid phase');
      index.add(clean(row.text,'auto'),row.owner);
      if(++candidates%20000===0)console.error(candidates,'candidate texts');
    }
  }
  const asc=(a,b)=>a-b;
  console.log(JSON.stringify({previous,candidates,earlier:[...index.earlier].sort(asc),other:[...index.other].sort(asc)}));
}
if(require.main===module)run().catch(e=>{console.error(e);process.exitCode=1;});
module.exports={Index};
