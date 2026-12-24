'use strict';
const {Runs,norm}=require('./ledger-input.cjs');
const [early,others]=JSON.parse(require('node:fs').readFileSync(0,'utf8'));
const known=new Runs();
for(const text of early)known.screen(norm(text),true);
process.stdout.write(JSON.stringify(others.map(t=>known.screen(norm(t)))));
