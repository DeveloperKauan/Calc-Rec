'use strict';
const issuers=['PETR4','VALE3','MGLU3','WEGE3','ABEV3','EMBR3','SUZB3','GGBR4','B3SA3'];
let publication=window.PUBLIC_DATA, focusTicker='PETR4', peerTicker='VALE3', focusMetric=0, pins=[];
try{
 const saved=JSON.parse(localStorage.getItem('dsl-pins-v1'));
 if(Array.isArray(saved))pins=[...new Set(saved.filter(t=>issuers.includes(t)))];
 focusTicker=pins[0]||focusTicker;
}catch{}
const dayBR=d=>d.split('-').reverse().join('/');
const filingRows=t=>Object.values(publication.filings).map(f=>f.rows[t]).filter(Boolean).sort((a,b)=>a.year-b.year);
const labelMetric=['Receita','Lucro consolidado','Margem líquida'];
function reported(row,i){
 if(!row)return null;
 const [a,b]=row.accounts.map(x=>Number(x.brl_decimal));
 return i===2?(a>0?b/a:null):[a,b][i]/1e9;
}
function displayMetric(v,i){
 if(!Number.isFinite(v))return '—';
 return i===2?pct(v,2):'R$ '+fmt(v,3)+' bi';
}
function validFeed(v){
 if(v?.schema!==1||!/^\d{4}-\d\d-\d\d$/.test(v.asof)||v.asof<publication.asof||v.asof>b3DayISO(Date.now()))return false;
 const dates=Object.keys(v.cash.values).sort();
 if(!dates.length||dates.at(-1)<Object.keys(publication.cash.values).sort().at(-1)||dates.some(d=>!/^\d{4}-\d\d-\d\d$/.test(d)||d>v.asof||!Number.isFinite(v.cash.values[d])||Math.abs(v.cash.values[d])>.02))return false;
 return Object.keys(v.filings).length===5&&Object.entries(v.filings).every(([year,f])=>
  /^20\d\d$/.test(year)&&/^[a-f0-9]{64}$/.test(f.sha256)&&issuers.every(t=>{
   const r=f.rows[t],old=publication.filings[year]?.rows[t];
   return (!r&&!old)||(r&&r.year===+year&&r.code===filingRows(t).at(-1).code&&Number.isInteger(r.doc)&&r.doc>0&&Number.isInteger(r.version)&&r.version>=(old?.version||1)&&/^\d{4}-\d\d-\d\d$/.test(r.received)&&r.received<=v.asof&&r.accounts.length===2&&r.accounts.every((a,i)=>a.account===['3.01','3.11'][i]&&/^-?\d+(\.\d+)?$/.test(a.brl_decimal)&&Math.abs(+a.brl_decimal)<1e18));
  }));
}
async function publicUpdate(){
 if(!['http:','https:'].includes(location.protocol))return;
 try{
  const v=await b3Fetch('https://raw.githubusercontent.com/DeveloperKauan/Calc-Rec/main/data/public.json');
  if(validFeed(v)){publication=v;dailyStrip()}
 }catch{/* Bundled data always displays the observation date. */}
}
function dailyStrip(){
 const el=get('daily');if(!el)return;
 const active=el.contains(document.activeElement)?document.activeElement:null;
 const scroll=el.querySelector('.tape')?.scrollLeft||0;
 const cash=publication.cash.values,d=Object.keys(cash).sort().at(-1);
 const tickers=[...new Set([...pins,...issuers])];
 el.innerHTML=`<button class="find-company" id="open-company"><svg width="16" height="16" viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="2"><circle cx="8" cy="8" r="6"/><path d="m13 13 5 5"/></svg> Buscar e comparar <kbd>/</kbd></button>
 <div class="tape">${tickers.map(t=>{const q=b3cache.quotes[t];return `<button data-company="${t}">${pins.includes(t)?'★ ':''}${t} <b>${q?b3Price(q):'DFP'}</b> <small>${q?dayBR(q.as_of):filingRows(t).at(-1)?.year||'—'}</small></button>`}).join('')}</div>
 <a href="https://dadosabertos.bcb.gov.br/dataset/11-taxa-de-juros---selic" target="_blank" rel="noopener noreferrer">Selic diária <b>${pct(cash[d],6)}</b> <small>${dayBR(d)}</small></a>`;
 el.querySelector('.tape').scrollLeft=scroll;
 if(active)(active.id?get('open-company'):el.querySelector('[data-company="'+active.dataset.company+'"]'))?.focus({preventScroll:true});
 get('open-company').onclick=()=>companyDialog(focusTicker,true);
 el.querySelectorAll('[data-company]').forEach(b=>b.onclick=()=>companyDialog(b.dataset.company));
}
function updateOverview(){
 if(!get('daily'))return;
 const snapshot=JSON.stringify([b3Mode,b3Busy,b3Message,b3cache.quotes]);
 if(get('daily')._last===snapshot)return;
 get('daily')._last=snapshot;
 dailyStrip();
 const all=Object.values(b3cache.quotes).filter(b3QuoteValid);
 const stocks=all.filter(q=>q.unit==='BRL').sort((a,b)=>b.as_of.localeCompare(a.as_of)||a.symbol.localeCompare(b.symbol));
 const idx=all.find(q=>q.symbol==='^BVSP')||window.B3_SEED.quotes.find(x=>x.symbol==='^BVSP');
 const last=stocks[0]?.as_of,group=stocks.filter(q=>q.as_of===last&&Number.isFinite(q.change_pct)).sort((a,b)=>b.change_pct-a.change_pct);
 const ch=q=>Number.isFinite(q?.change_pct)?`<span class="${q.change_pct>=0?'up':'down'}">${signed(q.change_pct,2)}%</span>`:'—';
 const top=q=>q?esc(q.symbol)+' '+ch(q):'—';
 const hero=document.querySelector('.terminal-market');
 hero.querySelector('.market-hero-number').innerHTML=fmt(idx.price,2)+'<small> pts</small>';
 hero.querySelector('.market-change').innerHTML=ch(idx)+'<span>'+esc(dayBR(idx.as_of||window.B3_SEED.as_of))+' · '+esc(idx.source||'Arquivo')+'</span>';
 hero.querySelector('.market-summary').innerHTML=group.length?`<div><span>Maior variação</span><strong>${top(group[0])}</strong></div><div><span>Menor variação</span><strong>${top(group.at(-1))}</strong></div><div><span>Em alta · ${esc(dayBR(last))}</span><strong>${group.filter(q=>q.change_pct>0).length} / ${group.length}</strong></div>`:'Sem variações comparáveis';
 document.querySelector('.snapshot-pill').textContent=b3Busy?'Consultando fontes…':b3Mode==='service'?'Coletor local · dados datados':b3Mode==='browser'?'Cache brapi · por ativo':'Arquivo · sem tempo real';
 const watch=document.querySelector('.terminal-watchlist');
 watch.querySelector('tbody').innerHTML=stocks.map(q=>`<tr><td><button class="ticker-btn" data-symbol="${esc(q.symbol)}">${esc(q.symbol)} ↗</button><small>${esc(dayBR(q.as_of))}</small></td><td class="num">${b3Price(q)}</td><td class="num">${ch(q)}</td><td class="watch-direction">${esc(q.source)} · ${q.market_time?esc(b3DateDisplay(q.market_time)):'fechamento'}</td></tr>`).join('')||'<tr><td colspan="4">Sem cotações válidas</td></tr>';
 watch.querySelectorAll('button').forEach(b=>b.onclick=()=>{const t=b.dataset.symbol;if(issuers.includes(t))companyDialog(t);else{b3Selected=t;location.hash='market'}});
 watch.querySelector('.terminal-card-foot').textContent='Datas em São Paulo · registros podem ter atraso. '+(b3Busy?'Atualizando…':b3Message);
}
function companyDialog(t,search=false){
 if(!issuers.includes(t))return;
 focusTicker=t;
 if(t===peerTicker)peerTicker=issuers.find(x=>x!==t);
 const box=get('company');
 const currentRows=filingRows(t),latest=currentRows.at(-1),peer=filingRows(peerTicker);
 const q=b3cache.quotes[t];
 const metric=focusMetric;
 const options=issuers.filter(x=>x!==t).map(x=>`<option ${x===peerTicker?'selected':''}>${x}</option>`).join('');
 const paired=currentRows.map(r=>[r,peer.find(x=>x.year===r.year)]);
 const max=Math.max(1,...paired.flat().map(r=>Math.abs(reported(r,metric)||0)));
 const pin=pins.includes(t);
 box.innerHTML=`<div class="find-head"><input type="search" id="ticker-search" aria-label="Buscar nas nove empresas" placeholder="Ticker ou empresa · 9 emissoras" autocomplete="off"><button id="close-company" aria-label="Fechar">×</button></div><div id="matches" class="matches"></div>
 <div class="profile"><div><h2>${t}</h2><small>${esc(latest.name)}</small></div><button id="pin" aria-pressed="${pin}">${pin?'★ Fixado':'☆ Fixar'}</button></div>
 <p>${q?b3Price(q)+' · '+esc(dayBR(q.as_of))+' · '+esc(q.source):'Sem cotação datada'} · DRE consolidada · CVM</p>
 <div class="company-metrics">${labelMetric.map((m,i)=>`<button data-metric="${i}" aria-pressed="${i===metric}">${m} · ${latest.year}<strong>${displayMetric(reported(latest,i),i)}</strong></button>`).join('')}</div>
 <div class="compare"><b>${t}</b> × <select id="peer" aria-label="Comparar com">${options}</select><small>${labelMetric[metric]}</small></div>
 ${paired.map(([a,b])=>`<div class="comparison"><b>${a.year}</b><div>${[a,b].map((r,j)=>{const v=reported(r,metric);return `<div class="barline"><i style="width:${100*Math.abs(v||0)/max}%;background:${v<0?'#e58a7d':j?'#b2bd95':'#e6a050'}"></i></div>`}).join('')}</div><div>${[a,b].map(r=>`<span>${displayMetric(reported(r,metric),metric)}</span>`).join('')}</div></div>`).join('')}
 <small>Barras em magnitude · prejuízos em vermelho · margem = 3.11 ÷ 3.01</small>
 <details><summary>Conferir contas e documentos</summary>${paired.flat().filter(Boolean).map(r=>`<p><a target="_blank" rel="noopener noreferrer" href="https://www.rad.cvm.gov.br/ENETCONSULTA/frmDownloadDocumento.aspx?CodigoInstituicao=1&NumeroSequencialDocumento=${r.doc}">${esc(r.name)} · ${r.year} · v${r.version} ↗</a><br>Recebido em ${esc(dayBR(r.received))} · ${r.accounts.map(a=>esc(a.account+' '+a.original_value+' '+a.original_scale+' BRL')).join(' · ')}</p>`).join('')}<a href="https://dados.cvm.gov.br/dataset/cia_aberta-doc-dfp" target="_blank" rel="noopener noreferrer">CVM · DFP · ODbL</a></details>
 <div class="compare"><button id="thesis">Criar ou abrir tese ↗</button><button id="company-export">Exportar dados</button></div><small id="saved-status" role="status"></small>`;
 const input=get('ticker-search');
 input.oninput=()=>{
  const term=input.value.trim().toUpperCase();
  const list=issuers.filter(x=>(x+' '+filingRows(x).at(-1).name).toUpperCase().includes(term));
  get('matches').innerHTML=list.map(x=>`<button>${x}</button>`).join('')||'<small>Nenhum resultado nas nove emissoras</small>';
  get('matches').querySelectorAll('button').forEach(b=>b.onclick=()=>companyDialog(b.textContent));
 };
 input.onkeydown=e=>{if(e.key==='Enter'){e.preventDefault();get('matches').querySelector('button')?.click()}};
 input.oninput();
 get('close-company').onclick=()=>box.close();
 get('peer').onchange=e=>{peerTicker=e.target.value;companyDialog(t);get('peer').focus()};
 box.querySelectorAll('[data-metric]').forEach(b=>b.onclick=()=>{focusMetric=+b.dataset.metric;companyDialog(t);box.querySelector('[aria-pressed=true][data-metric]').focus()});
 get('pin').onclick=()=>{
  pins=pin?pins.filter(x=>x!==t):[t,...pins];dailyStrip();companyDialog(t);
  try{localStorage.setItem('dsl-pins-v1',JSON.stringify(pins))}catch{get('saved-status').textContent='Disponível apenas nesta sessão.'}
  get('pin').focus();
 };
 get('company-export').onclick=()=>download(t+'-'+peerTicker+'.json',JSON.stringify({source:'CVM DFP ODbL',asof:publication.asof,companies:{[t]:currentRows,[peerTicker]:peer},archives:Object.values(publication.filings).map(({url,sha256})=>({url,sha256}))},null,2));
 get('thesis').onclick=()=>{box.close();if(lastPage==='desk')deskLoadTicker(t);else{deskTicker=t;location.hash='desk'}};
 if(!box.open)box.showModal();
 if(search)input.focus();else get('close-company').focus();
}
document.addEventListener('keydown',e=>{
 if(e.key==='/'&&!e.metaKey&&!e.ctrlKey&&!e.altKey&&!e.target.matches('input,textarea,select,[contenteditable]')&&!get('company').open){
  e.preventDefault();companyDialog(focusTicker,true);
 }
});
function researchCard(p){
 const {book,observed,model}=window.RESULTS;
 const copy={
  product:['Meu Provão · viabilidade do teste de comunidade',
   'Planejamento simulado · sem participantes reais',
   'Em 10 mil simulações, 6 mil participantes deram 28% de chance de atender aos dois critérios. Com 12 mil, 91%. Hipóteses: cliques de 10% para 15%, erros estáveis em 5%, ganho mínimo de 1,5 pp e limite de dano de 3 pp. O clique não comprova entrada ou aprovação.',window.RESULTS.power],
  atlas:['Estudo B3 · '+observed.n+' pregões de teste',
   'PETR4, VALE3, ITUB4 e MGLU3 · '+observed.periods.test.join(' → '),
   'Volatilidade anual de '+pct(observed.adaptive.vol,2)+' com '+observed.chosen+' e '+pct(observed.baseline.vol,2)+' com pesos iguais. Diferença de retorno médio anualizado, IC bootstrap de 95%: '+pct(observed.ci.low)+' a '+pct(observed.ci.high)+'. Universo escolhido hoje, ajustes da brapi e caixa SGS 11. Resultado congelado, separado do simulador abaixo.',observed],
  execution:['Replay real · AMZN · 21/06/2012',
   'LOBSTER · 57.515 eventos · 90 janelas de 60 s à tarde',
   'Compras de 100 ações, 25 ms de latência e custo de 1 bp. Execução média imediata de '+pct(book.results.ioc_25ms.fill,2)+' e passiva de '+pct(book.results.join_25ms.fill,2)+'. A fila é estimada no melhor preço. Calibração pela manhã do mesmo dia. O simulador abaixo usa dados sintéticos.',book],
  veritas:['Consultar balanços da CVM',
   'DRE consolidada · 9 empresas · 5 exercícios',
   'A conta 3.11 inclui não controladores e pode divergir do lucro atribuído aos acionistas. Na avaliação local em 12 perguntas, as regras responderam 6 e o Qwen 0.5B com validação respondeu 1. Amostra de desenvolvimento. A consulta abaixo continua determinística.',model]
 }[p];
 if(!copy)return;
 const card=document.createElement('details');card.className='notice';
 card.innerHTML=`<summary>${esc(copy[0])} · Ver evidências</summary><strong>${esc(copy[1])}</strong><p>${esc(copy[2])}</p><button class="secondary">Baixar relatório</button>`;
 card.querySelector('button').onclick=()=>download(p+'-evidence.json',JSON.stringify(copy[3],null,2));
 if(p==='veritas'){
  const b=document.createElement('button');b.className='secondary';b.textContent='Comparar empresas';b.onclick=()=>companyDialog(focusTicker);card.append(b);
 }
 document.querySelector('.shell').firstElementChild.after(card);
}
