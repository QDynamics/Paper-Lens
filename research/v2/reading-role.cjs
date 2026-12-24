'use strict';
const {createInterface}=require('node:readline');
const {structure}=require('../../lib/structure');
const {readings}=require('../../lib/figure-reading');
const {units}=require('./paragraph-units.cjs');
const {createHash}=require('node:crypto');
const assert=require('node:assert/strict');
const hash=s=>createHash('sha256').update(s).digest('hex');
const cue=/\b(?:ris(?:e[sn]?|ing)|rose|fell|fall(?:s|ing|en)?|(?:increas|decreas|improv|enhanc|reduc|declin|chang|compar|stabili[sz])(?:e[sd]?|ing)|trend[s]?|compared with|higher|lower|slower|faster|greater|smaller|larger|better|worse|less|more than|different from|similar to|equal to|nearly constant|unchanged|consistent with|[a-z]+er than|(?:suggest|indicate|imply|implie|exceed|outperform|deviate|demonstrate|confirm|support)[sd]?|attributed to|due to|as a result of|lead(?:s|ing)? to|responsible for|account(?:s|ed)? for)\b/i;
async function run(){
  for await(const line of createInterface({input:process.stdin,crlfDelay:Infinity})){
    const {id,text}=JSON.parse(line);
    const d=structure(text,'auto','auto');
    const r=units(text);
    assert(!r.skip&&r.figure&&d.paragraphs.length===1);
    const matches=d.sentences.filter(s=>s.refs.some(r=>r.kind==='figure'&&r.number));
    const old=matches.filter(s=>cue.test(s.plain));
    assert.equal(!!old.length,r.cue);
    const b=v=>({sentence:v.id,start:v.start,end:v.end});
    const links=readings(d);
    assert(links.length<=1);
    const suggested=(links[0]?.choices||[]).map(v=>{
      const z={...b(d.sentences[v.sentence]),cue:v.focus,role:v.role,distance:v.distance,refs:v.references.map(x=>x.sentence)};
      assert(z.refs.every(k=>z.sentence-k===z.distance));
      if(z.cue)assert(z.cue.start>=z.start&&z.cue.end<=z.end&&z.cue.end>z.cue.start);
      return z;
    });
    assert(suggested.length<=2);
    console.log(JSON.stringify({id,digest:hash(text),mention:matches.slice(0,2).map(b),same:old.slice(0,2).map(b),suggested}));
  }
}
run().catch(e=>{console.error(e);process.exitCode=1;});
