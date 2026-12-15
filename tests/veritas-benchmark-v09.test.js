'use strict';
const {test}=require('node:test'),assert=require('node:assert/strict'),B=require('../tools/veritas_benchmark_v09.js'),T=require('../src/temporal-evidence.js');
const report=B.score(T);
// Run cases separately for CI attribution. They are not an independent model benchmark.
for(const row of report.details)test(`Veritas v09 ${row.id} [${row.category}] ${row.question}`,()=>assert.ok(row.pass,JSON.stringify(row.actual)));
test('All declared cases have unique IDs; no unlabelled or unscored examples',()=>{assert.equal(new Set(report.details.map(c=>c.id)).size,report.cases);assert.equal(report.answerable+report.unanswerable,report.cases);assert.equal(report.errors,0);assert.equal(report.false_supported,0)});

test("Packaged benchmark summary matches current case set, sources and rule hashes",()=>{const r=B.run(),s=require("../data/veritas-benchmark-summary.json");assert.equal(s.case_set_sha256,r.case_set_sha256);assert.deepEqual(s.corpus_hashes,r.corpus_hashes);assert.deepEqual(s.rules_hashes,r.rules_hashes);const {details,...current}=r.current;assert.deepEqual(s.current,current)});
