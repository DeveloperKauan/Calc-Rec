/* Local tooling; does not send or persist participant IDs. */
const fs=require('node:fs'),A=require('../src/experiment-audit.js');
async function main(){const [mode,path,arg]=process.argv.slice(2);if(!path||!['plan','audit'].includes(mode))throw Error('Usage: node tools/experiment_audit_cli.js plan plan.json | audit bundle.json [prior-plan-sha256]');if(fs.statSync(path).size>20e6)throw Error('File exceeds 20 MB');const data=JSON.parse(fs.readFileSync(path,'utf8'));if(mode==='plan'){console.log(await A.planHash(data));return}let report=await A.audit(data,{expectedPlanHash:arg??null});console.log(JSON.stringify(report,null,2));if(report.decision.startsWith('BLOCK_')||report.decision==='WAIT_MATURITY')process.exitCode=2}
main().catch(e=>{console.error(e.message);process.exitCode=1});
