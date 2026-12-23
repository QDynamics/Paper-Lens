'use strict';

const readline = require('node:readline');
const crypto = require('node:crypto');
const {protect,metrics,features} = require('../lib/prose');
const {partition,shortFeatures}=require('../lib/passages');
const input = readline.createInterface({input:process.stdin,crlfDelay:Infinity});

input.on('line', line => {
  const source = JSON.parse(line);
  const {text} = protect(source);
  const m = metrics(text);
  const key = crypto.createHash('sha256').update(m.clean.toLowerCase()).digest('hex');
  const row=[m.n,key,features(m)];
  if(process.argv.includes('--passages')){
    row.push(partition(text).map(({start,end})=>{
      const prose=text.slice(start,end);
      return [crypto.createHash('sha256').update(prose.toLowerCase().replace(/\s+/g,' ')).digest('hex'),shortFeatures(prose)];
    }));
  }
  process.stdout.write(JSON.stringify(row)+'\n');
});
