'use strict';const {test}=require('node:test'),assert=require('node:assert/strict'),{assign}=require('../src/experiment-sdk.js');
test('Stable pseudonymous experiment assignment',async()=>{let x={experiment:'community-cta-v1',unit:'synthetic-random-unit-0001',allocation:.5};assert.deepEqual(await assign(x),await assign(x))});
test('Approximately balanced SHA-256 assignment on 2000 synthetic IDs',async()=>{let x=await Promise.all(Array.from({length:2000},(_,i)=>assign({experiment:'cta-v1',unit:`test-${i}`,allocation:.5})));let p=x.filter(a=>a.group==='A').length/x.length;assert.ok(p>.45&&p<.55)});
test('Invalid assignment inputs rejected',async()=>{await assert.rejects(assign({experiment:'',unit:'test'}));await assert.rejects(assign({experiment:'x',unit:'test',allocation:1}))});
