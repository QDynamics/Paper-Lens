'use strict';
// Experimental review ordering. These counts refer to aligned changes.
// Give a lower weight to punctuation, closed-class words and word movement.
const {terms}=require('../../lib/revision-focus');
const stop=new Set(('a an the i we my our us her him their its they he she it himself itself themselves this these those that there which what how who where if is am was are were be been being do does did can may might will would could should shall here any every each another few by as for with either in within of on from ago after as between through at into to and or but has have had such then more article present also further so now however thus hence therefore e g i both new shown using use example see given into one two other several about below above into respect both same give given over well all work studied very just case whereas because whether if during follows following order other latter paper note still').split(' '));
function stem(k){
  if(k.length<5)return k;
  return k.replace(/ies$/,'y').replace(/(?:ing|ed|es|s)$/,'');
}
function features(before,after,edits){
  const words=[before,after].map(s=>terms(s).filter(t=>/^[\p{L}\p{N}]/u.test(t.key)));
  const all=words.map(a=>new Set(a.map(t=>stem(t.key.toLowerCase()))));
  const feature={};
  for(const k of ['literal','unmoved','semantic']){
    const sides=[0,0];
    let best=0,sum=0,units=0;
    for(const x of edits){
      const z=[0,0];
      for(const j of [0,1]){
        const range=x[j?'now':'prior'];
        if(!range)continue;
        for(const w of words[j]){
          if(w.start<range.start||w.end>range.end)continue;
          const t=w.key.toLowerCase();
          let weight=1;
          if(k!=='literal'&&all[1-j].has(stem(t)))weight=0;
          if(k==='semantic'&&stop.has(t))weight*=.25;
          z[j]+=weight;
        }
        sides[j]+=z[j];
      }
      const extent=Math.max(...z);
      if(extent>0)units++;
      best=Math.max(best,extent);
      sum+=extent;
    }
    feature[k]={widest:best,total:sum,big:Math.max(...sides),net:Math.abs(sides[0]-sides[1]),units};
  }
  return feature;
}
module.exports={features};
