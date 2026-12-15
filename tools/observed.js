const fs=require('node:fs'),engine=require('../src/engine');
const data=JSON.parse(fs.readFileSync(process.argv[2]||'data/market-cache.json')).research;
if(data?.kind!=='market_adjusted')throw Error('Validated market cache required');
const {assets,periods,provenance,n,chosen,ranking,ci,sensitivity,settings,adaptive,baseline}=engine.atlas(data);
const stats=({cagr,vol,sharpe,mdd,turnover})=>({cagr,vol,sharpe,mdd,turnover});
console.log(JSON.stringify({assets,periods,provenance,n,chosen,ranking,ci,sensitivity,settings,adaptive:stats(adaptive),baseline:stats(baseline)},null,2))
