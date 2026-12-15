'use strict';
const fs=require('node:fs'),path=require('node:path'),E=require('../src/engine'),C=require('../src/causal'),P=require('../src/execution-policy'),R=path.resolve(__dirname,'..');
const rows=C.demo(),r=C.analysis(rows,{minimum:.5,complete:true});fs.writeFileSync(path.join(R,'data/experiment-continuous-synthetic.csv'),['id,group,pre,post',...rows.map(x=>[x.id,x.group,x.pre,x.post].join(','))].join('\n')+'\n');fs.writeFileSync(path.join(R,'reports/causal-demo.json'),JSON.stringify({kind:'synthetic',...r},null,2)+'\n');
let search=P.search(E.execution({trials:20}).settings);fs.writeFileSync(path.join(R,'reports/execution-policy-demo.json'),JSON.stringify(search,null,2)+'\n');
console.log(JSON.stringify({causal:{raw:r.raw,adjusted:r.adjusted,variance_reduction:r.variance_reduction},execution:{selected:search.selected,decision:search.decision,stress_pass:search.stress_pass,holdout:search.holdout}},null,2));
