'use strict';
let eq=window.EQUITIES, focusTicker='PETR4', peerTicker='VALE3', focusMetric=0, pins=[], overlay={}, compared=[], spanDays=63;
let scan={q:'',sector:'',order:'volume',fav:false,page:0}, syncLabel='Base incorporada';
const eqKey=t=>typeof t==='string'&&Object.hasOwn(eq.stocks,t), eqInfo=t=>eq.issuers[eq.stocks[t]?.id]||{}, eqStock=t=>eq.stocks[t]||{};
const eqDate=d=>d?d.replaceAll('-','').replace(/^(\d{4})(\d\d)(\d\d)$/,'$3/$2/$1'):'—';
const eqISO=d=>d?.replace(/^(\d{4})(\d\d)(\d\d)$/,'$1-$2-$3');
const eqNum=n=>Number.isFinite(n), eqMoney=n=>eqNum(n)?'R$ '+fmt(n,n<.1?4:2):'—';
const eqCompact=n=>eqNum(n)?'R$ '+new Intl.NumberFormat('pt-BR',{notation:'compact',maximumFractionDigits:2}).format(n):'—';
const eqChange=n=>eqNum(n)?`<span class="${n<0?'loss':'gain'}">${signed(n,2)}%</span>`:'—';
const eqClean=v=>String(v).normalize('NFD').replace(/[\u0300-\u036f]/g,'').toUpperCase().replace(/[^A-Z0-9]/g,'');
const eqMatch=(t,q)=>[t,eqStock(t).label,eqInfo(t).name,eqStock(t).id,eqInfo(t).sector].some(v=>v&&eqClean(v).includes(eqClean(q)));
const eqColors=['#ffb348','#69dbcd','#d49cf9','#fa7485'];
const eqFields=[
 ['pe','P/L','x'],['pb','P/VP','x'],['roe','ROE','%'],['margin','Margem líquida','%'],
 ['rev','Receita¹'],['net','Lucro líquido'],['owner','Lucro atribuível'],['eps','LPA estimado','R'],['bps','VPA estimado','R'],
 ['gross','Margem bruta','%'],['operating','Margem EBIT','%'],['ebit','EBIT'],['roa','ROA','%'],['assets','Ativos'],['equity','Patrimônio líquido'],['cash','Caixa e equivalentes'],['debt','Empréstimos e financiamentos'],['netDebt','Dívida líquida parcial'],['liquidity','Liquidez corrente','x'],['volume','Volume financeiro']
];
function eqFormat(v,type){return !eqNum(v)?'—':type==='%'?pct(v,2):type==='x'?fmt(v,2)+'×':type==='R'?eqMoney(v):eqCompact(v)}
function fundamentals(t){
 const s=eqStock(t),i=eqInfo(t),b=i.latest||{},f=i.ttm||{},n=i.outstanding,m=s.multiple,p=overlay[t]?.price??s.price;
 const ratio=(a,b)=>eqNum(a)&&b>0?a/b:null;
 const per=a=>n&&m&&eqNum(a)?a*m/n:null,eps=per(f.owner),bps=per(b.book);
 const industrial=f.line?.includes('venda')||f.line?.includes('serviço')&&!f.line.includes('intermedia');
 return {price:p,change:overlay[t]?null:s.change,volume:s.turnover,pe:ratio(p,eps),pb:ratio(p,bps),eps,bps,
 roe:ratio(f.owner,b.book),roa:ratio(f.net,b.assets),margin:industrial?ratio(f.net,f.rev):null,
 gross:industrial?ratio(f.gross,f.rev):null,operating:industrial?ratio(f.ebit,f.rev):null,liquidity:ratio(b.current,b.due),
 netDebt:eqNum(b.debt)&&eqNum(b.cash)?b.debt-b.cash:null,rev:f.rev,net:f.net,owner:f.owner,ebit:f.ebit,assets:b.assets,equity:b.equity,cash:b.cash,debt:b.debt};
}
function datedQuote(symbol){
 const s=eqStock(symbol),q=b3cache.quotes[symbol];
 if(!s.date||b3QuoteValid(q)&&q.as_of>=eqISO(s.date))return q;
 return {symbol,unit:'BRL',price:s.price,as_of:eqISO(s.date),change_pct:s.change,source:'B3 · COTAHIST',url:eq.sources[s.date.slice(0,4)===eq.asof.slice(0,4)?'year':'prev'][0],snapshot_type:'published_close'};
}
function eqCsv(text){
 const lines=text.trim().split(/\r?\n/),sep=lines[0].includes(';')?';':',',out={};
 if(lines.length<2||lines.length>2001||lines[0].toLowerCase().split(sep).join()!=='ticker,data,preco')throw Error('Use o cabeçalho ticker;data;preco.');
 for(let [i,line] of lines.slice(1).entries()){
  let [t,date,v,...rest]=line.split(sep).map(x=>x.trim());t=t.toUpperCase();
  const price=Number(v?.replace(',','.'));
  if(rest.length||!eqKey(t)||out[t]||!/^\d{4}-\d\d-\d\d$/.test(date)||!Number.isFinite(Date.parse(date))||new Date(date).toISOString().slice(0,10)!==date||date>b3DayISO(Date.now())||date<(eqISO(eqStock(t).date)||'1900-01-01')||!/^\d+([.,]\d{1,6})?$/.test(v)||!(price>0&&price<1e8))throw Error('Linha '+(i+2)+' inválida, repetida ou anterior ao fechamento oficial.');
  out[t]={date,price};
 }
 return out;
}
try{
 let saved=JSON.parse(localStorage.getItem('dsl-pins-v1'));
 if(Array.isArray(saved))pins=[...new Set(saved.filter(t=>typeof t==='string'&&eqKey(t)))];
 let q=new URLSearchParams(location.search).get('acao')?.toUpperCase();
 focusTicker=eqKey(q)?q:pins[0]||focusTicker;
}catch{}
function eqSave(t){
 pins=pins.includes(t)?pins.filter(x=>x!==t):[t,...pins];
 try{localStorage.setItem('dsl-pins-v1',JSON.stringify(pins))}catch{syncLabel='Favoritos só nesta aba'}
}
function eqValid(v){
 if(!/^\d{4}-\d\d-\d\d$/.test(v.asof)||v.schema!==2||v.asof<eq.asof||v.asof>b3DayISO(Date.now())||v.days.length!==253||v.days.at(-1)<eq.days.at(-1)||v.days.some((d,i)=>!/^\d{8}$/.test(d)||i&&d<=v.days[i-1])||Object.keys(v.stocks).length<.95*Object.keys(eq.stocks).length||!v.stocks[focusTicker])return false;
 for(const [t,s] of Object.entries(v.stocks)){
  if(!/^[A-Z0-9]{4}\d{1,2}B?$/.test(t)||s.id&&!v.issuers[s.id]||!Array.isArray(s.chart)||s.chart.length>253||s.chart.some(x=>!eqNum(x)||x<=0)||s.date&&(!v.days.includes(s.date)||!eqNum(s.price)||s.price<=0))return false;
  if(s.ticks&&(s.ticks.length!==s.chart.length||s.ticks.some(x=>!Number.isInteger(x)||!v.days[x])))return false;
 }
 if(!['year','prev'].every(k=>v.sources[k][0].startsWith('https://bvmf.bmfbovespa.com.br/InstDados/SerHist/')))return false;
 if(!Object.keys(eq.issuers).every(c=>!v.issuers[c]||!eq.issuers[c].latest||v.issuers[c].latest?.end>=eq.issuers[c].latest.end))return false;
 return Object.values(v.issuers).every(i=>Array.isArray(i.series)&&i.series.length<=5&&(!i.ttm||Array.isArray(i.inputs)));
}
let eqBusy=false;
function quoteNote(){
 const box=get('eq-extra');if(!box)return;
 const q=b3cache.quotes[focusTicker],s=eqStock(focusTicker);
 box.textContent=b3QuoteValid(q)&&q.unit==='BRL'&&q.as_of>(eqISO(s.date)||'')?'Cotação adicional · '+q.source+' · '+eqMoney(q.price)+' em '+eqDate(q.as_of)+' · indicadores pelo fechamento':'';
 box.hidden=!box.textContent;
}
async function publicUpdate(){
 if(eqBusy)return;
 if(!/^https?:$/.test(location.protocol)){syncLabel='Modo offline · base incorporada';eqStatus();return}
 eqBusy=true;syncLabel='Consultando…';eqStatus();
 try{
  const r=await fetch('https://raw.githubusercontent.com/DeveloperKauan/Calc-Rec/main/data/equities.json.gz',{cache:'no-store',signal:AbortSignal.timeout(22000)});
  if(!r.ok)throw Error();
  const buf=new Uint8Array(await r.arrayBuffer());
  if(buf.length>6000000)throw Error();
  const stream=new Blob([buf]).stream();
  const v=await new Response(buf[0]===31?stream.pipeThrough(new DecompressionStream('gzip')):stream).json();
  if(!eqValid(v))throw Error();
  syncLabel='Base consultada às '+new Date().toLocaleTimeString('pt-BR',{hour:'2-digit',minute:'2-digit'});
  if(JSON.stringify(v)!==JSON.stringify(eq)){
   if(get('company').open||get('rule-note')||get('eq-q')===document.activeElement){syncLabel='Nova base disponível · recarregue após salvar';return}
   eq=v;pins=pins.filter(eqKey);compared=compared.filter(eqKey);
   for(const [t,r] of Object.entries(overlay))if(!eqKey(t)||r.date<eqISO(eqStock(t).date))delete overlay[t];
   if(get('equity-home'))eqHome();
   if(get('company').open)companyDialog(focusTicker,get('company').classList.contains('finding'));
  }
 }catch{syncLabel='Cópia local · atualização indisponível'}
 finally{eqBusy=false;eqStatus()}
}
setInterval(publicUpdate,7200000);
function eqStatus(){if(get('sync'))get('sync').textContent=syncLabel}
function eqStamp(t){return overlay[t]?'CSV pessoal · '+eqDate(overlay[t].date):eqStock(t).date?'B3 · '+eqDate(eqStock(t).date):'Sem preço na janela'}
function eqBadge(t){return `<span class="eq-badge" aria-hidden="true">${t.slice(0,2)}</span>`}
function eqSpark(t){
 const a=eqStock(t).chart.slice(-22),lo=Math.min(...a),hi=Math.max(...a);
 return `<svg viewBox="0 0 72 30" width="72" height="30" aria-hidden="true"><polyline fill="none" stroke="${a.at(-1)<a[0]?'#ff8476':'#73d2aa'}" stroke-width="1.8" points="${a.map((v,i)=>i*70/(a.length-1||1)+','+(27-24*(v-lo)/(hi-lo||1))).join(' ')}"/></svg>`;
}
function eqChart(el,tickers){
 const data=tickers.map(t=>{const s=eqStock(t);return new Map(s.chart.map((v,i)=>[s.ticks?.[i]??s.offset+i,v]))});
 const dates=eq.days.map((_,i)=>i).slice(-spanDays-1).filter(i=>data.every(d=>d.has(i)));
 const switcher=`<div class="eq-tabs">${[[21,'1M'],[63,'3M'],[126,'6M'],[252,'1A']].map(([k,n])=>`<button data-span="${k}" aria-pressed="${spanDays===k}">${n}</button>`).join('')}</div>`;
 const many=data.length>1,series=data.map((m,j)=>dates.map(i=>many?100*(m.get(i)/m.get(dates[0])-1):eqStock(tickers[j]).price*m.get(i)/eqStock(tickers[j]).chart.at(-1)));
 const W=Math.max(235,el.clientWidth),H=W<450?190:254,L=2,R=W-62,B=H-25;
 const lo=Math.min(...series.flat()),hi=Math.max(...series.flat()),pad=(hi-lo)*.1||1;
 const x=i=>L+(dates[i]-dates[0])/(dates.at(-1)-dates[0])*(R-L),y=v=>10+(hi+pad-v)/(hi-lo+2*pad)*(B-10);
 const label=v=>fmt(v,2)+(many?'%':''),date=i=>eqDate(eq.days[dates[i]]).slice(0,5);
 const id='shade'+el.id;
 el.innerHTML=`<div class="eq-row"><div class="eq-legend">${tickers.map((t,j)=>`<b style="color:${eqColors[j]}">● ${t} ${dates.length>1?signed(100*(data[j].get(dates.at(-1))/data[j].get(dates[0])-1),2)+'%':''}</b>`).join('')}</div>${switcher}</div>`;
 el.querySelectorAll('[data-span]').forEach(b=>b.onclick=()=>{spanDays=+b.dataset.span;eqChart(el,tickers)});
 if(dates.length<2){el.insertAdjacentHTML('beforeend','<p>Sem dois pregões em comum nesta janela. Amplie o período ou troque o papel.</p>');return}
 const ticks=W<450?3:6;
 const rule=reviews[tickers[0]],target=rule?.target;
 const mark=!many&&target&&rule.isin===eqStock(tickers[0]).isin&&y(target)>=10&&y(target)<=B;
 el.insertAdjacentHTML('beforeend',`<div class="eq-plot"><svg viewBox="0 0 ${W} ${H}" tabindex="0" role="img" aria-label="${many?'Variação percentual':'Fechamento aproximado em reais'}. Use as setas para ler os valores.">
 <defs><linearGradient id="${id}" x1="0" x2="0" y1="0" y2="1"><stop stop-color="#ffa530" stop-opacity=".2"/><stop offset="1" stop-color="#ffa530" stop-opacity=".01"/></linearGradient></defs>
 ${Array.from({length:5},(_,i)=>{let v=lo-pad+(hi-lo+2*pad)*i/4;return `<path d="M0 ${y(v)}H${R}" stroke="#3d3a34" stroke-dasharray="3 3"/><text x="${W-1}" y="${y(v)+4}" text-anchor="end">${label(v)}</text>`}).join('')}
 ${series.map((a,j)=>{let line=a.map((v,i)=>x(i)+','+y(v)).join(' ');return `${many?'':`<polygon points="${L},${B} ${line} ${R},${B}" fill="url(#${id})"/>`}<polyline points="${line}" stroke="${eqColors[j]}" stroke-width="2.5" fill="none" stroke-linejoin="round"/><circle cx="${R}" cy="${y(a.at(-1))}" r="4" fill="${eqColors[j]}"/>`}).join('')}
 ${Array.from({length:Math.min(dates.length,ticks)},(_,k)=>Math.round((dates.length-1)*k/(Math.min(dates.length,ticks)-1))).map(i=>`<text x="${x(i)}" text-anchor="${i?'middle':'start'}" y="${H-3}">${date(i)}</text>`).join('')}
 ${mark?`<path d="M0 ${y(target)}H${R}" stroke="#81dbc9" stroke-dasharray="4 3"/><text x="7" y="${y(target)-4}" style="fill:#81dbc9">Alerta ${fmt(target,2)}</text>`:''}
 <line y1="0" y2="${B}" stroke="#617190" opacity="0"/></svg><output hidden></output></div><small>${dates.length} pregões${many?' em comum · base 0%':' · preço aproximado em R$'} · sem ajuste por proventos ou desdobramentos</small>`);
 const plot=el.querySelector('.eq-plot'),tip=plot.querySelector('output'),bar=plot.querySelector('line');let cursor=dates.length-1;
 function inspect(i){
  cursor=Math.max(0,Math.min(i,dates.length-1));tip.hidden=false;
  tip.textContent=eqDate(eq.days[dates[cursor]])+'  ·  '+series.map((a,j)=>tickers[j]+' '+label(a[cursor])).join('  ·  ');
  tip.style.left=Math.max(0,Math.min(W-tip.offsetWidth,x(cursor)-tip.offsetWidth/2))+'px';
  bar.setAttribute('x1',x(cursor));bar.setAttribute('x2',x(cursor));bar.setAttribute('opacity',1);
 }
 plot.onpointermove=e=>{let a=e.clientX-plot.getBoundingClientRect().left;inspect(dates.reduce((b,_,i)=>Math.abs(x(i)-a)<Math.abs(x(b)-a)?i:b,0))};
 plot.onpointerdown=plot.onpointermove;
 plot.onpointerleave=()=>{tip.hidden=true;bar.setAttribute('opacity',0)};
 plot.onkeydown=e=>{if(['ArrowRight','ArrowLeft'].includes(e.key)){e.preventDefault();inspect(cursor+(e.key==='ArrowRight'?1:-1))}};
}
function eqSelect(t){
 focusTicker=t;compared=compared.filter(x=>x!==t);
 if(peerTicker===t)peerTicker=t==='VALE3'?'PETR4':'VALE3';
 if(get('equity-home'))eqHome();
 try{const url=new URL(location.href);url.searchParams.set('acao',t);history.replaceState(null,'',url)}catch{}
}
function updateOverview(){if(get('equity-home')&&!get('open-company'))eqHome();quoteNote()}
function eqHome(){
 const el=get('equity-home'),t=focusTicker,s=eqStock(t),i=eqInfo(t),f=fundamentals(t);
 const sectors=[...new Set(Object.values(eq.issuers).map(i=>i.sector).filter(Boolean))].sort((a,b)=>a.localeCompare(b,'pt'));
 el.innerHTML=`<div class="eq-row eq-head"><h1>Mercado <em>/</em> B3</h1><button id="open-company"><svg width="18" height="18" viewBox="0 0 20 20" stroke="currentColor" stroke-width="1.8" fill="none"><circle cx="8" cy="8" r="6"/><path d="M13 13L18 18"/></svg>Buscar ação, empresa ou CNPJ <kbd>/</kbd></button><button id="eq-refresh" title="Atualizar a base">↻ &nbsp; Atualizar</button></div>
 ${marketBar()}${dailyReview()}
 <div class="eq-grid"><section class="eq-card main-chart"><div class="eq-row"><div class="eq-id">${eqBadge(t)}<div><h2>${t}</h2><small>${esc(s.label)} · ${esc(s.kind)}</small></div></div>
 <div class="eq-actions"><button id="eq-pin" aria-label="Favoritar ${t}" aria-pressed="${pins.includes(t)}">${pins.includes(t)?'★':'☆'}</button><button class="eq-primary" id="eq-compare">＋ Comparar</button></div></div>
 <div class="eq-price">${eqMoney(f.price)} ${eqChange(f.change)} <small>${esc(eqStamp(t))}</small></div>
 <small hidden id="eq-extra"></small><div id="eq-main-chart"></div>
 <div class="eq-metrics">${eqFields.slice(0,4).map(([k,l,u])=>`<div><small>${l}</small><strong>${eqFormat(f[k],u)}</strong></div>`).join('')}</div>
 <div class="quick"><button data-jump="read">Análise ↓</button><button data-jump="reports">Balanços ↓</button><button data-jump="review">${reviews[t]?'Minha regra':'Criar alerta'} ↓</button><button id="jump-screen">Explorar ↓</button></div></section>
 ${watchPanel(t)}</div>
 <section id="reading" class="eq-card"></section>
 <section class="eq-card eq-screen"><div class="eq-row"><h2>Explorar ações <small id="eq-count"></small></h2><div class="eq-actions"><button id="eq-fav" aria-pressed="${scan.fav}">☆ Favoritas</button><button id="eq-csv">Exportar CSV ↓</button></div></div>
 <div class="watch-nav">${[['all','Todos'],['peers','Pares de '+t],['profit','Lucro em alta'],['diverge','Preço em queda + lucro em alta']].map(([v,l])=>`<button data-mode="${v}" aria-pressed="${screenMode===v}">${l}</button>`).join('')}</div><small id="mode-info"></small><div class="eq-controls"><input type="search" id="eq-q" aria-label="Filtrar ações" placeholder="Ticker, empresa ou CNPJ" value="${esc(scan.q)}"><select id="eq-sector" aria-label="Setor"><option value="">Todos os segmentos</option>${sectors.map(a=>`<option${scan.sector===a?' selected':''}>${esc(a)}</option>`).join('')}</select>
 <select id="eq-order" aria-label="Ordenação">${Object.entries({volume:'Maior volume do pregão',ticker:'Ticker A–Z',change:'Maiores altas',loss:'Maiores baixas',pe:'Menor P/L positivo',pb:'Menor P/VP positivo',roe:'Maior ROE',margin:'Maior margem líquida'}).map(([k,n])=>`<option value="${k}"${scan.order===k?' selected':''}>${n}</option>`).join('')}</select></div>
 <div id="eq-results"></div>
 <details><summary>Importar cotações pessoais · CSV ${Object.keys(overlay).length?'('+Object.keys(overlay).length+' em uso)':''}</summary>
 <p>Use ticker;data;preco com uma linha por ativo. Por exemplo, PETR4;${eqISO(eq.days.at(-1))};39,55. Os preços substituem a cotação e recalculam os múltiplos apenas nesta aba. Gráficos, volumes e teses preservam a fonte original.</p>
 <input type="file" id="eq-file" aria-label="Arquivo CSV" accept=".csv,text/csv"><button id="eq-reset">Restaurar B3</button><p role="alert" id="eq-error"></p></details>
 <small>Inclui códigos sem preço e históricos. Volume e variação do último pregão com cotação para cada papel. ¹ Conta 3.01 da DRE. Abra os indicadores para conferir definições.</small></section>`;
 eqStatus();quoteNote();eqChart(get('eq-main-chart'),[t]);
 get('open-company').onclick=()=>companyDialog(t,true);
 el.querySelectorAll('[data-review]').forEach(b=>b.onclick=()=>{profileTab='review';eqSelect(b.dataset.review);get('reading').scrollIntoView()});
 showReading(t);
 get('jump-screen').onclick=()=>document.querySelector('.eq-screen').scrollIntoView();
 el.querySelectorAll('[data-jump]').forEach(b=>b.onclick=()=>{profileTab=b.dataset.jump;showReading(t);get('reading').scrollIntoView()});
 get('eq-compare').onclick=()=>{peerTicker=segmentPeers(t)[0]||(t==='VALE3'?'PETR4':'VALE3');compared=[];companyDialog(t)};
 get('add-search').onclick=get('open-company').onclick;
 el.querySelectorAll('[data-watch]').forEach(b=>b.onclick=()=>{radarTab=b.dataset.watch;eqHome()});
 el.querySelectorAll('[data-mode]').forEach(b=>b.onclick=()=>{screenMode=b.dataset.mode;scan.page=0;scan.sector='';scan.q='';scan.fav=false;eqHome();document.querySelector('.eq-screen').scrollIntoView()});
 get('eq-refresh').onclick=()=>{publicUpdate();b3Poll(true)};
 el.querySelectorAll('[data-stock]').forEach(b=>b.onclick=()=>{profileTab=radarTab==='flags'?'review':'read';eqSelect(b.dataset.stock);if(innerWidth<=800)document.querySelector(radarTab==='flags'?'#reading':'.main-chart').scrollIntoView()});
 get('eq-pin').onclick=()=>{eqSave(t);eqHome()};
 get('eq-fav').onclick=e=>{scan.fav=!scan.fav;e.currentTarget.setAttribute('aria-pressed',scan.fav);scan.page=0;eqScreen()};
 for(const key of ['q','sector','order'])get('eq-'+key).oninput=e=>{scan[key]=e.target.value;scan.page=0;eqScreen()};
 get('eq-file').onchange=async e=>{try{const file=e.target.files[0];if(!file||file.size>200000)throw Error('Limite de 200 KB.');overlay=eqCsv(await file.text());eqHome()}catch(err){get('eq-error').textContent=err.message}};
 get('eq-reset').onclick=()=>{overlay={};eqHome()};
 eqScreen();
}
function eqScreen(){
 const order=scan.order,k=order==='loss'?'change':order,desc=['volume','change','roe','margin'].includes(order);
 const peers=new Set(segmentPeers(focusTicker));
 get('mode-info').textContent=screenMode==='all'?'':screenMode==='peers'?'Um papel por emissor do segmento, escolhido pelo maior volume do último pregão.':'Lucro líquido acumulado acima da base positiva do ano anterior, com fechamento no último pregão.'+(screenMode==='diverge'?' Preço bruto em queda em 21 pregões. Confira eventos societários.':'');
 const eligible=t=>{
  if(screenMode==='all')return true;
  if(screenMode==='peers')return peers.has(t);
  return latestTradable(t)&&latestGrowth(t,'net')?.growth>0&&(screenMode!=='diverge'||sessionReturn(t,21)<0);
 };
 const rows=Object.keys(eq.stocks).filter(t=>eligible(t)&&(!scan.fav||pins.includes(t))&&(!scan.sector||eqInfo(t).sector===scan.sector)&&(!scan.q||eqMatch(t,scan.q))).map(t=>({ticker:t,...fundamentals(t)}));
 const value=r=>['volume','change'].includes(k)&&eqStock(r.ticker).date!==eq.days.at(-1)?null:r[k];
 rows.sort((a,b)=>k==='ticker'?a.ticker.localeCompare(b.ticker):Number(eqNum(value(b)))-Number(eqNum(value(a)))||(value(a)-value(b))*(desc?-1:1)||a.ticker.localeCompare(b.ticker));
 const pages=Math.max(1,Math.ceil(rows.length/12));
 scan.page=Math.min(scan.page,pages-1);get('eq-count').textContent=rows.length+' papéis';
 get('eq-results').innerHTML=`<div class="eq-scroll"><table><thead><tr><th>Ativo</th><th>Preço</th><th>Dia</th><th>21 pregões</th><th>Lucro a/a</th><th>P/L</th><th>P/VP</th><th>ROE</th><th>Vol. financeiro</th><th></th></tr></thead><tbody>${rows.slice(scan.page*12,scan.page*12+12).map(r=>{
 const t=r.ticker;return `<tr><td><button data-load="${t}">${eqBadge(t)}<span>${t}<small>${esc(eqStock(t).label)}</small></span></button></td><td>${eqMoney(r.price)}<small>${esc(eqStamp(t))}</small></td><td>${eqChange(r.change)}</td><td>${pct(sessionReturn(t,21),1)}</td><td>${pct(latestGrowth(t,"net")?.growth,1)}</td><td>${fmt(r.pe)}</td><td>${fmt(r.pb)}</td><td>${pct(r.roe,2)}</td><td>${eqCompact(r.volume)}</td><td><button data-versus="${t}">${t===focusTicker?'Abrir':'Comparar'}</button></td></tr>`}).join('')}</tbody></table></div>${rows.length?'':'<p>Nenhum papel encontrado. Revise o segmento ou os favoritos.</p>'}<div class="eq-row eq-pager"><button id="eq-prev" ${scan.page?'':'disabled'}>← Anterior</button>${scan.page+1} de ${pages}<button id="eq-next" ${scan.page+1<pages?'':'disabled'}>Próxima →</button></div>`;
 const top=()=>document.querySelector('.eq-screen').scrollIntoView({block:'start'});
 get('eq-prev').onclick=()=>{scan.page--;eqScreen();top()};get('eq-next').onclick=()=>{scan.page++;eqScreen();top()};
 document.querySelectorAll('[data-load]').forEach(b=>b.onclick=()=>{eqSelect(b.dataset.load);window.scrollTo(0,0)});
 document.querySelectorAll('[data-versus]').forEach(b=>b.onclick=()=>{if(b.dataset.versus!==focusTicker){peerTicker=b.dataset.versus;compared=[]}companyDialog(focusTicker)});
 get('eq-csv').onclick=()=>download('acoes-'+eq.days.at(-1)+'.csv','ticker;data;preco\n'+rows.filter(r=>r.price).map(r=>[r.ticker,overlay[r.ticker]?.date||eqISO(eqStock(r.ticker).date),String(r.price).replace('.',',')].join(';')).join('\n'),'text/csv');
}
function eqAnnual(ts){
 const metric=r=>focusMetric===0?r.rev:focusMetric===1?r.net:r.rev>0&&eqNum(r.net)&&/venda|serviço/.test(r.line)&&!r.line.includes('intermedia')?r.net/r.rev:null;
 const years=[...new Set(ts.flatMap(t=>eqInfo(t).series?.map(r=>r.end.slice(0,4))||[]))].sort().slice(-5);
 const cells=years.map(y=>ts.map(t=>{let r=eqInfo(t).series?.findLast(r=>r.end.startsWith(y));return r?metric(r):null}));
 const max=Math.max(1,...cells.flat().filter(eqNum).map(Math.abs));
 return `<div class="eq-tabs">${['Receita¹','Lucro','Margem'].map((l,k)=>`<button data-metric="${k}" aria-pressed="${k===focusMetric}">${l}</button>`).join('')}</div>${years.map((y,i)=>`<div class="comparison"><b>${y}</b><div>${cells[i].map((v,j)=>`<div class="eq-bar"><b style="color:${eqColors[j]}">${ts[j]}</b><i><em style="background:${eqColors[j]};width:${eqNum(v)?Math.abs(v)/max*50:0}%;${v<0?'right':'left'}:50%"></em></i><span>${focusMetric===2?pct(v,2):eqCompact(v)}</span></div>`).join('')}</div></div>`).join('')}`;
}
function companyDialog(t,search=false){
 const box=get('company');
 if(t!==focusTicker){profileTab='read';peerTicker=segmentPeers(t)[0]||(t==='VALE3'?'PETR4':'VALE3');eqSelect(t)}
 if(peerTicker===t||!eqKey(peerTicker))peerTicker=t==='VALE3'?'PETR4':'VALE3';
 compared=compared.filter(a=>a!==peerTicker&&a!==t);
 const ts=[t,peerTicker,...compared],options=Object.keys(eq.stocks).filter(a=>!ts.includes(a)).map(a=>`<option value="${a}">${a} · ${esc(eqStock(a).label)}</option>`).join('');
 const data=ts.map(fundamentals),pin=pins.includes(t);
 box.innerHTML=`<div class="eq-row"><input type="search" id="ticker-search" placeholder="Buscar por empresa, ticker ou CNPJ" aria-label="Pesquisar empresa" autocomplete="off"><button id="close-company" aria-label="Fechar">×</button></div><div id="matches"></div>
 <div class="eq-row"><h2>${t}</h2><button id="solo">Abrir ação ↗</button><button id="pin" aria-pressed="${pin}">${pin?'★ Favorita':'☆ Favoritar'}</button></div><small>${esc(eqInfo(t).name||eqStock(t).label)} · ${esc(eqInfo(t).sector)}</small>
 <div class="eq-controls"><select id="peer" aria-label="Comparar com"><option value="${peerTicker}">${peerTicker} · ${esc(eqStock(peerTicker).label)}</option>${options}</select>${ts.length<4?`<select id="eq-add" aria-label="Adicionar ativo"><option value="">＋ Adicionar ativo</option>${options}</select>`:''}${compared.map(a=>`<button data-remove="${a}">${a} ×</button>`).join('')}</div>
 <div id="eq-peer-chart"></div>
 <div class="eq-actions eq-pad"><button id="thesis">Criar ou abrir tese ↗</button><button id="company-export">Exportar JSON</button></div>
 <h3>Indicadores</h3><small>Fluxos em 12 meses · saldos na data do balanço. Deslize a tabela para ver todos os ativos.</small><div class="eq-scroll"><table><thead><tr><th>Indicador</th>${ts.map((a,j)=>`<th style="color:${eqColors[j]}">${a}</th>`).join('')}</tr></thead><tbody>
 <tr><td>Preço</td>${ts.map((a,j)=>`<td>${eqMoney(data[j].price)}<small>${esc(eqStamp(a))}</small></td>`).join('')}</tr>
 <tr><td>Balanço</td>${ts.map(a=>`<td>${esc(eqDate(eqInfo(a).latest?.end))}</td>`).join('')}</tr>
 ${eqFields.map(([k,l,u])=>`<tr><td>${l}</td>${data.map(r=>`<td>${eqFormat(r[k],u)}</td>`).join('')}</tr>`).join('')}</tbody></table></div>
 <details><summary>Como calculamos · fontes e documentos</summary><p>Fluxos dos últimos 12 meses. Somamos ao último exercício o acumulado atual e subtraímos o mesmo intervalo anterior. ROE e ROA usam os saldos finais. P/L e P/VP usam lucro e patrimônio da controladora por ação em circulação no balanço, multiplicados pela composição da unit. Estimativas sem diferenças de direitos por classe ou eventos posteriores. Sem denominador positivo ou escala conferida, exibimos —.</p><p>¹ A conta 3.01 varia conforme o setor. Bancos reportam intermediação financeira. Dívida parcial soma empréstimos de curto e longo prazo e deduz caixa. Consulte o JSON para reproduzir os números.</p>
 ${ts.map(a=>{let i=eqInfo(a);return `<p>${a} · CNPJ ${esc(eqStock(a).id||'não confirmado')} · ${i.latest?.scope==='con'?'Consolidado':i.latest?'Individual':'Sem demonstrativo'} · ${esc(i.latest?.line)}<br>${(i.inputs||[i.latest].filter(Boolean)).map(r=>`<a target="_blank" rel="noopener" href="https://www.rad.cvm.gov.br/ENET/frmGerenciaPaginaFRE.aspx?NumeroSequencialDocumento=${Number(r.doc)}&amp;CodigoTipoInstituicao=1">${esc(r.end)} · doc. ${Number(r.doc)} v${Number(r.v)}</a>`).join(' / ')}</p>`}).join('')}</details>
 <h3>Resultados anuais</h3>${eqAnnual(ts)}<small>Exercícios encerrados no ano indicado. Confira as datas e o escopo de cada DFP no JSON.</small>`;
 if(!box.open){box.showModal();box.scrollTop=0}
 box.classList.toggle('finding',search);
 if(search)get('thesis').textContent='Abrir tese · '+t+' ↗';
 if(search){
  get('matches').innerHTML='<small>Pesquisar na B3 · '+Object.keys(eq.stocks).length+' códigos</small>'+[...new Set([...watchNames(),t,'PETR4','ITUB4','WEGE3','BBAS3','VALE3'])].slice(0,7).map(a=>`<button data-pick="${a}"><b>${a}</b> ${esc(eqStock(a).label)} · ${eqMoney(eqStock(a).price)}</button>`).join('');
  box.querySelectorAll('[data-pick]').forEach(b=>b.onclick=()=>companyDialog(b.dataset.pick))
 }
 eqChart(get('eq-peer-chart'),ts);
 const input=get('ticker-search');
 input.oninput=()=>{
  const q=eqClean(input.value),a=Object.keys(eq.stocks).filter(k=>eqMatch(k,q)).sort((a,b)=>Number(b===q)-Number(a===q)||Number(b.startsWith(q))-Number(a.startsWith(q))||(eqStock(b).turnover||0)-(eqStock(a).turnover||0)).slice(0,8);
  get('matches').innerHTML=q?a.map(k=>`<button data-hit="${k}"><b>${k}</b> ${esc(eqStock(k).label)} · ${eqMoney(fundamentals(k).price)}</button>`).join('')||'<p>Nenhum papel encontrado.</p>':'';
  get('matches').querySelectorAll('button').forEach(b=>b.onclick=()=>{companyDialog(b.dataset.hit);box.scrollTop=0});
 };
 input.onkeydown=e=>{if(e.key==='Enter'){e.preventDefault();get('matches').querySelector('button')?.click()}};
 get('close-company').onclick=()=>box.close();
 get('solo').onclick=()=>{box.close();location.hash='overview';window.scrollTo(0,0)};
 get('peer').onchange=e=>{peerTicker=e.target.value;companyDialog(t)};
 if(get('eq-add'))get('eq-add').onchange=e=>{if(e.target.value)compared.push(e.target.value);companyDialog(t)};
 box.querySelectorAll('[data-remove]').forEach(b=>b.onclick=()=>{compared=compared.filter(a=>a!==b.dataset.remove);companyDialog(t)});
 box.querySelectorAll('[data-metric]').forEach(b=>b.onclick=()=>{let y=box.scrollTop;focusMetric=+b.dataset.metric;companyDialog(t);box.scrollTop=y});
 get('pin').onclick=()=>{eqSave(t);if(get('equity-home'))eqHome();companyDialog(t)};
 get('company-export').onclick=()=>download(ts.join('-')+'.json',JSON.stringify({asof:eq.asof,sources:eq.sources,days:eq.days,assets:ts.map((ticker,j)=>({ticker,stock:eqStock(ticker),personal:overlay[ticker],issuer:eqInfo(ticker),metrics:data[j]}))},null,2));
 get('thesis').onclick=()=>{box.close();if(lastPage==='desk')deskLoadTicker(t);else{deskTicker=t;location.hash='desk'}};
 if(search)input.focus();else get('close-company').focus();
 box.onclose=()=>{box.classList.remove('finding');if(get('equity-home')&&get('open-company'))get('open-company').focus({preventScroll:true})};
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
   'CVM · demonstrações anuais e trimestrais',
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
