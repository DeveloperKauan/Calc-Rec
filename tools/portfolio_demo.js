'use strict';
const fs=require('node:fs'),path=require('node:path'),E=require('../src/engine'),P=require('../src/portfolio'),Q=require('../src/quarter'),F=require('../data/quarters.json');
const r=P.run(E.syntheticMarket());fs.writeFileSync(path.resolve(__dirname,'../reports/portfolio-demo.json'),JSON.stringify(r,null,2)+'\n');console.log(JSON.stringify({selected:r.selected,test:r.test.map(x=>({policy:x.policy,...Object.fromEntries(Object.entries(x.metrics).filter(([k])=>k!=='nav'))})),paired:r.paired,risk_snapshot:r.risk_snapshot},null,2));
