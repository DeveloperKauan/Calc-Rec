'use strict';
const fs=require('node:fs'),path=require('node:path'),E=require('../src/engine.js');let rows=[];
for(let quantity of [500,2000,5000])for(let liquidity of ['normal','thin'])for(let latency of [0,3])for(let vol of [5,15]){
 let x=E.execution({quantity,liquidity,latency,vol,trials:200});for(let s of x.summary)rows.push({quantity,liquidity,latency,vol,policy:s.policy,mean_bps:s.mean,p95_bps:s.p95,fill_rate:s.fill,completion_rate:s.complete});
}
let cols=Object.keys(rows[0]);let output=[cols.join(','),...rows.map(r=>cols.map(k=>r[k]).join(','))].join('\n')+'\n';fs.writeFileSync(path.join(__dirname,'../reports/execution-stress.csv'),output);console.log(`${rows.length} policy/scenario rows, 24 scenario configurations, 200 paths each.`);
