from pathlib import Path
import json,gzip
R=Path(__file__).resolve().parents[1]
html=(R/'src/index.template.html').read_text()
equities=gzip.decompress((R/'data/equities.json.gz').read_bytes()).decode()
html=html.replace('/*__EQUITIES__*/',equities.replace('<',r'\u003c'))
results={key:json.loads((R/f'reports/{key}.json').read_text()) for key in ['observed','book','model','power']}
html=html.replace('/*__RESULTS__*/',json.dumps(results,ensure_ascii=False).replace('<',r'\u003c'))
for k,path in [('RADAR','src/radar.js'),('TERMINAL','src/terminal.js'),('PUBLIC','data/public.json'),('CSS','src/style.css'),('FINLANG','src/financial-language.js'),('ENGINE','src/engine.js'),('UI','src/ui.js'),('FACTS','data/facts.json'),('B3SEED','data/b3-seed.json'),('MARKETUI','src/market-ui.js'),('QUARTER','src/quarter.js'),('QUARTERFACTS','data/quarters.json'),('PORTFOLIO','src/portfolio.js'),('PORTFOLIOUI','src/portfolio-ui.js'),('CAUSAL','src/causal.js'),('CAUSALUI','src/causal-ui.js'),('EXECUTIONPOLICY','src/execution-policy.js'),('EVIDENCEDATA','data/brazil-evidence.json'),('EVIDENCE','src/evidence.js'),('EVIDENCEUI','src/evidence-ui.js'),('NEFINDATA','data/nefin-market-monthly.json'),('NEFINRISK','src/nefin-risk.js'),('NEFINRISKUI','src/nefin-risk-ui.js'),('NEFINFACTORSTUDY','data/nefin-factor-daily-study.json'),('RISKDATA','data/risk-replay.json'),('DESKENGINE','src/desk.js'),('DESKUI','src/desk-ui.js'),('RISKUI','src/risk-ui.js'),('VALIDATION','src/validation.js'),('TEMPORAL','src/temporal-evidence.js'),('ROBUST','src/robust-execution.js'),('VALIDATIONUI','src/validation-ui.js'),('PROSPECTIVEDATA','data/prospective-registration.json'),('PROSPECTIVEUI','src/prospective-ui.js'),('PROTOCOLREPLAY','data/protocol-replay.json'),('VERITASQUALITY','data/veritas-benchmark-summary.json'),('REPLAYUI','src/replay-ui.js'),('AUDITENGINE','src/experiment-audit.js'),('AUDITDEMO','data/experiment-audit-demo.json'),('AUDITUI','src/experiment-audit-ui.js')]:
    value=(R/path).read_text(encoding='utf-8')
    if k in ('PUBLIC','FACTS','B3SEED','QUARTERFACTS','EVIDENCEDATA','NEFINDATA','NEFINFACTORSTUDY','RISKDATA','PROSPECTIVEDATA','PROTOCOLREPLAY','VERITASQUALITY','AUDITDEMO'): value=json.dumps(json.loads(value),ensure_ascii=False).replace('</','<\\/')
    html=html.replace('/*__'+k+'__*/',value)
(R/'index.html').write_text(html,encoding='utf-8')
print('Built',R/'index.html',len(html),'characters')
# The deploy directory is intentionally a single file. No private caches.
import base64,hashlib,re
scripts=re.findall(r'<script>(.*?)</script>',html,re.S)
hashes=' '.join("'sha256-"+base64.b64encode(hashlib.sha256(s.encode()).digest()).decode()+"'" for s in scripts)
policy="default-src 'none'; base-uri 'none'; form-action 'none'; img-src data: blob:; style-src 'unsafe-inline'; connect-src 'self' https://brapi.dev https://raw.githubusercontent.com; script-src "+hashes
static=html.replace('<head>','<head><meta name="referrer" content="no-referrer"><meta http-equiv="Content-Security-Policy" content="'+policy+'">',1)
(R/'dist').mkdir(exist_ok=True)
(R/'dist/index.html').write_text(static,encoding='utf-8')
