'use strict';
const {createInterface}=require('node:readline');
const {shift}=require('../../lib/phrasing');
const {weights}=require('./results/phrase-counts.json');
const lines=createInterface({input:process.stdin,crlfDelay:Infinity});
lines.on('line',line=>{
  const text=JSON.parse(line);
  console.log(JSON.stringify(shift(text,weights)));
});
