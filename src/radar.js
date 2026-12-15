'use strict';
// A checkpoint is explicit. A background refresh must never acknowledge a change.
const reviewKey='dsl-review-1';
let reviews={},radarTab='watch',profileTab='read',screenMode='all';
try{
 const saved=JSON.parse(localStorage.getItem(reviewKey)||'{}');
 for(const [t,r] of Object.entries(saved)){
  if(eqKey(t)&&r&&['above','below'].includes(r.side)&&[r.target,r.price].every(n=>n==null||eqNum(n)&&n>0)&&typeof r.note==='string'&&r.note.length<=400)reviews[t]=r;
 }
}catch{}
function reviewReasons(t){
 const r=reviews[t],s=eqStock(t),b=eqInfo(t).latest,d=deskStore.drafts[t],why=[];
 if(observed[t]?.asof>eq.asof)return ['Base anterior à última consulta'];
 if(d?.reviewDate&&d.status!=='closed'&&d.reviewDate<=b3DayISO(Date.now()))why.push('Revisão em '+eqDate(d.reviewDate));
 if(!r){
  const checkpoint=observed[t]?.checked;
  if(checkpoint?.isin&&s.isin!==checkpoint.isin)why.push('ISIN alterado');
  if(checkpoint&&b&&checkpoint.filing!==snapshotOf(t).filing)why.push('Novo balanço ou revisão');
  return why;
 }
 if(r.isin&&s.isin!==r.isin)return [...why,'ISIN alterado'];
 if(b&&(b.doc!==r.doc||b.v!==r.version))why.push('Novo balanço ou revisão');
 if(r.target&&s.date===eq.days.at(-1)&&s.price&&(r.side==='above'?s.price>=r.target:s.price<=r.target))why.push('Preço '+(r.side==='above'?'≥ ':'≤ ')+eqMoney(r.target));
 return why;
}
function watchNames(){
 return [...new Set([...pins,...Object.keys(reviews),...Object.keys(deskStore.drafts).filter(t=>deskStore.drafts[t].status!=='closed')])].filter(eqKey);
}
function latestTradable(t){return eqStock(t).date===eq.days.at(-1)}
function segmentPeers(t){
 const i=eqInfo(t),s=eqStock(t),ids=new Set([s.id]);
 if(!i.sector||!s.id||/classificad|outros setores/i.test(i.sector))return [];
 return Object.keys(eq.stocks).filter(a=>latestTradable(a)&&eqInfo(a).sector===i.sector&&eqStock(a).id)
  .sort((a,b)=>eqStock(b).turnover-eqStock(a).turnover)
  .filter(a=>{const id=eqStock(a).id;if(ids.has(id))return false;ids.add(id);return true});
}
function latestGrowth(t,field){
 const i=eqInfo(t),f=i.ttm;
 if(!f)return null;
 let [prev,,now]=i.inputs||[];
 if(!now){
  [prev,now]=i.series.slice(-2);
  if(!prev||!now||Number(now.start.slice(0,4))-Number(prev.start.slice(0,4))!==1||prev.scope!==now.scope||now.end.slice(4)!==prev.end.slice(4)||Number(now.end.slice(0,4))-Number(prev.end.slice(0,4))!==1||now.start.slice(4)!==prev.start.slice(4))return null;
 }
 if(!eqNum(now[field])||!eqNum(prev[field]))return null;
 return {prev,now,delta:now[field]-prev[field],growth:prev[field]>0?now[field]/prev[field]-1:null};
}
function sessionReturn(t,n){
 const s=eqStock(t),end=eq.days.length-1;
 if(!latestTradable(t))return null;
 const idx=s.ticks?s.ticks.indexOf(end-n):end-n-s.offset;
 return idx>=0&&s.chart[idx]?s.chart.at(-1)/s.chart[idx]-1:null;
}
function mainBench(t){
 const s=eqStock(t),i=eqInfo(t),peers=segmentPeers(t);
 const period=sessionReturn(t,21),flow=latestGrowth(t,'net');
 const returns=peers.map(a=>sessionReturn(a,21)).filter(eqNum).sort((a,b)=>a-b),n=returns.length;
 const median=n>=3?(returns[Math.floor(n/2)]+returns[Math.floor((n-1)/2)])/2:null;
 const gap=eqNum(period)&&eqNum(median)?100*(period-median):null;
 let title=eqNum(gap)&&Math.abs(gap)>=.005?`${Math.abs(gap).toLocaleString('pt-BR',{maximumFractionDigits:2})} pp ${gap<0?'abaixo':'acima'} dos pares em 21 pregões`:flow?`Lucro ${flow.delta<0?'recuou':flow.delta>0?'avançou':'estável'} no acumulado`:'Cobertura limitada';
 const info=eqNum(gap)?`${t} variou ${pct(period,2)}. A mediana de ${n} outras empresas do segmento foi ${pct(median,2)}.`:`${n} pares com preços nas duas datas. Para a mediana, exigimos três e preços do ativo nas mesmas datas.`;
 return `<section class="reading"><div class="microline">Leitura do papel <span>${esc(i.sector||'Sem segmento')}</span></div>
 <h3>${title}</h3><p>${info} ${flow?`De ${eqDate(flow.now.start)} a ${eqDate(flow.now.end)}, o lucro líquido passou de ${eqCompact(flow.prev.net)} no mesmo período do ano anterior para ${eqCompact(flow.now.net)}${eqNum(flow.growth)?' ('+signed(100*flow.growth,1)+'%)':''}.`:'Não há períodos de lucro comparáveis.'}</p>
 <div class="eq-actions">${peers.length?`<button id="show-peers">Ver ${peers.length} pares ↓</button>`:''}<button data-profile="reports">Ver balanços</button><button data-profile="review">${reviews[t]?'Rever regra':'Criar alerta'} ↗</button><button id="memo">Exportar análise ↓</button></div></section>`;
}
function watchPanel(t){
 const pinned=watchNames(),all=Object.keys(eq.stocks).filter(a=>latestTradable(a)&&eqNum(eqStock(a).change));
 const liquid=all.filter(a=>eqStock(a).turnover>=10000000);
 const sorted=liquid.sort((a,b)=>Math.abs(eqStock(b).change)-Math.abs(eqStock(a).change));
 const flags=pinned.filter(a=>reviewReasons(a).length);
 const list=radarTab==='flags'?flags:radarTab==='move'?sorted.slice(0,20):pinned.length?pinned:[t,...all.sort((a,b)=>eqStock(b).turnover-eqStock(a).turnover).filter(a=>a!==t).slice(0,7)];
 const caption=radarTab==='flags'?'Regras e prazos de teses':radarTab==='move'?'Maiores oscilações · volume ≥ R$ 10 mi':pinned.length?'Sua lista neste navegador':'Seleção inicial · ★ para personalizar';
 return `<aside class="watch-panel eq-card"><div class="eq-row"><h2>Radar</h2><button id="add-search" aria-label="Buscar ação">＋</button></div>
 <div class="watch-nav">${[['watch','Lista'],['move','Oscilações'],['flags','Revisar · '+flags.length]].map(([id,l])=>`<button data-watch="${id}" aria-pressed="${radarTab===id}">${l}</button>`).join('')}</div>
 <div class="tape">${list.map(a=>{const u=eqStock(a),alerts=reviewReasons(a);return `<button data-stock="${a}" aria-pressed="${t===a}"><span><b>${a}</b><small>${esc(alerts[0]||u.label)}</small></span>${eqSpark(a)}<span>${eqMoney(u.price)}<small>${latestTradable(a)?eqChange(u.change):esc(eqDate(u.date))}</small></span></button>`}).join('')||'<p>Nenhuma revisão pendente. Crie um alerta de preço ou agende uma revisão em Teses.</p>'}</div>
 <small>${caption}</small></aside>`;
}
function marketBar(){
 const universe=Object.values(eq.stocks).filter(s=>s.date===eq.days.at(-1)&&eqNum(s.change));
 const n=universe.length,up=universe.filter(s=>s.change>0).length,down=universe.filter(s=>s.change<0).length;
 return `<div class="breadth"><strong>Pregão · ${eqDate(eq.days.at(-1))}</strong><span class="rise">↗ ${up} altas</span><div aria-hidden="true"><i style="width:${100*up/(n||1)}%"></i><i style="width:${100*down/(n||1)}%"></i></div><span class="fall">↘ ${down} baixas</span><span>${n-up-down} estáveis</span><span id="sync" role="status"></span></div>`;
}
function reviewPanel(t){
 const r=reviews[t],s=eqStock(t),b=eqInfo(t).latest,d=deskStore.drafts[t],flags=reviewReasons(t);
 const diff=r?.price&&r.isin===s.isin&&s.price?100*(s.price/r.price-1):null;
 return `<section class="reading"><div class="microline">Revisão · ${t}</div><h3>${flags.length?esc(flags.join(' · ')):r?'Acompanhamento ativo':'O que faria você rever a tese?'}</h3>
 ${r?`<p>Desde ${esc(eqDate(r.date))} · ${eqMoney(r.price)} → ${eqMoney(s.price)} ${eqChange(diff)} · CVM ${esc(r.doc||'—')} → ${esc(b?.doc||'—')}</p>`:''}
 ${observed[t]?`<p>${changesFor(t).rows.join('<br>')}</p>`:''}
 ${d?.notes?.invalidation?`<p>Critério de invalidação · ${esc(d.notes.invalidation)}</p>`:''}
 ${d?.notes?.hypothesis?`<p>Hipótese salva · ${esc(d.notes.hypothesis)}</p>`:''}
 <div class="eq-controls"><select id="rule-side" aria-label="Condição"><option value="below">Fechamento ≤ R$</option><option value="above" ${r?.side==='above'?'selected':''}>Fechamento ≥ R$</option></select>
 <input id="rule-price" aria-label="Preço de alerta" inputmode="decimal" placeholder="Preço opcional" value="${r?.target?String(r.target).replace('.',','):''}"></div>
 <textarea id="rule-note" rows="2" maxlength="400" aria-label="Critério de revisão" placeholder="Ex. Conferir se a margem caiu também nos concorrentes.">${esc(r?.note||'')}</textarea>
 <p>Um novo documento da CVM também entra em Revisar. O prazo da tese é alterado em Minhas teses. A regra usa o último fechamento oficial e só é verificada neste navegador com o site aberto. Salvar redefine a referência. O alerta de preço permanece enquanto a condição valer.</p>
 <div class="eq-actions"><button class="eq-primary" id="rule-save">${r||observed[t]?'Registrar revisão':'Monitorar '+t}</button>${r?'<button id="rule-delete">Remover regra</button>':''}<button id="to-desk">Abrir tese ↗</button></div><p id="review-message" role="status"></p></section>`;
}
function reportPanel(t){
 const i=eqInfo(t),f=fundamentals(t);
 return `<section class="reading"><div class="microline">CVM · ${esc(i.latest?.scope==='con'?'consolidado':i.latest?'individual':'sem vínculo')}</div>
 <h3>Resultados de ${t}</h3>
 <div class="eq-scroll"><table><thead><tr><th>Conta</th><th>Anterior</th><th>Atual</th><th>∆ anual</th></tr></thead><tbody>
 ${[['rev','Receita 3.01'],['ebit','EBIT'],['net','Lucro líquido'],['owner','Controladora']].map(([field,l])=>{const g=latestGrowth(t,field);return `<tr><td>${l}</td><td>${eqCompact(g?.prev[field])}</td><td>${eqCompact(g?.now[field])}</td><td>${eqNum(g?.growth)?eqChange(100*g.growth):'—'}</td></tr>`}).join('')}</tbody></table></div>
 <p>${i.ttm?`Acumulado de ${esc(eqDate(i.latest.start))} a ${esc(eqDate(i.latest.end))} contra o ano anterior. Sem variação percentual para base negativa ou zero.`:'Sem período comparável.'} ${esc(i.latest?.line)}</p>
 <div class="eq-metrics">${eqFields.slice(4).map(([k,l,u])=>`<div><small>${l}</small><strong>${eqFormat(f[k],u)}</strong></div>`).join('')}</div>
 <p>Fluxos em 12 meses, saldos finais. ${(i.inputs||[]).map(r=>`<a target="_blank" rel="noopener" href="https://www.rad.cvm.gov.br/ENET/frmGerenciaPaginaFRE.aspx?NumeroSequencialDocumento=${Number(r.doc)}&amp;CodigoTipoInstituicao=1">${esc(r.end)} · v${Number(r.v)} ↗</a>`).join(' / ')}</p>
 <button id="to-desk">Abrir tese ↗</button></section>`;
}
function showReading(t){
 const root=get('reading');
 root.innerHTML=`<div class="watch-nav">${[['read','Análise'],['reports','Balanços'],['review','Alertas e tese']].map(([k,l])=>`<button data-profile="${k}" aria-pressed="${profileTab===k}">${l}</button>`).join('')}</div>`+(profileTab==='review'?reviewPanel(t):profileTab==='reports'?reportPanel(t):mainBench(t));
 root.querySelectorAll('[data-profile]').forEach(b=>b.onclick=()=>{profileTab=b.dataset.profile;showReading(t)});
 if(get('to-desk'))get('to-desk').onclick=()=>{deskTicker=t;location.hash='desk'};
 if(get('memo'))get('memo').onclick=()=>exportReading(t);
 if(get('show-peers'))get('show-peers').onclick=()=>{screenMode='peers';scan={q:'',sector:'',order:'volume',fav:false,page:0};eqHome();document.querySelector('.eq-screen').scrollIntoView()};
 function save(next,msg){
  try{localStorage.setItem(reviewKey,JSON.stringify(next))}catch{get('review-message').textContent='O navegador bloqueou o armazenamento. Não foi salvo.';return}
  if(observed[t]){observed[t].checked=snapshotOf(t);persistObserved()}reviews=next;radarTab='watch';eqHome();get('review-message').textContent=msg;
 }
 if(get('rule-delete'))get('rule-delete').onclick=()=>{let next={...reviews};delete next[t];save(next,'Regra removida.')};
 if(get('rule-save'))get('rule-save').onclick=()=>{
  if(observed[t]?.asof>eq.asof){get('review-message').textContent='A base local é antiga. Atualize antes de registrar.';return}
  const input=get('rule-price').value.trim(),s=eqStock(t),v=Number(input.replace(',','.'));
  if(input&&(!/^\d+([,.]\d{1,6})?$/.test(input)||v<=0||v>1e7)){get('review-message').textContent='Use um preço positivo, como 32,50.';return}
  save({...reviews,[t]:{price:s.price,date:s.date,isin:s.isin,doc:eqInfo(t).latest?.doc||null,version:eqInfo(t).latest?.v||null,target:v||null,side:get('rule-side').value,note:get('rule-note').value.trim()}},'Regra salva para '+t+'.');
 };
}
function exportReading(t){
 const peers=segmentPeers(t),i=eqInfo(t);
 const notes=['# '+t+' · '+(i.name||eqStock(t).label),'Base de '+eqDate(eq.days.at(-1))+' · B3 / CVM',get('reading').querySelector('h3').textContent,get('reading').querySelector('p').textContent,
 '## Empresas do segmento · '+(i.sector||'indisponível'),
 'Um papel por CNPJ, pelo maior volume no último pregão. Os retornos exigem observações nas duas datas. Preços sem ajustes por proventos ou mudanças de capital.',
 ['Papel','Preço','Origem','21 pregões','P/L','P/VP','ROE','Lucro a/a','Fim do balanço'].join(' | '),
 '---|---|---|---|---|---|---|---|---'];
 for(const a of [t,...peers]){
  const f=fundamentals(a);
  notes.push([a,eqMoney(f.price),eqStamp(a),pct(sessionReturn(a,21),2),fmt(f.pe),fmt(f.pb),pct(f.roe,2),pct(latestGrowth(a,'net')?.growth,2),eqInfo(a).latest?.end||'—'].join(' | '));
 }
 notes.push('## Evidências','Variação de preço de '+eqDate(eq.days.at(-22))+' a '+eqDate(eq.days.at(-1))+'. Sobreposição de CSV vale somente para preço e múltiplos. A comparação de lucro usa o acumulado contra o mesmo período anterior, se a base é positiva.');
 for(const a of [t,...peers])notes.push(a+' · '+(eqStock(a).id||'—')+' · '+(eqInfo(a).inputs||[]).map(r=>r.start+' a '+r.end+' #'+r.doc+' v'+r.v).join(' / '));
 notes.push('## Fontes',...Object.values(eq.sources).map(([url,digest])=>url+' · SHA256 '+digest));
 download(t+'-analise-'+eq.days.at(-1)+'.md',notes.join('\n\n').replace(/(Papel \| [^\n]+)\n\n(?=---)/,'$1\n').replace(/^(---\|.+|[A-Z0-9]+ \| .+)\n\n(?=[A-Z0-9]+ \| )/gm,'$1\n'),'text/markdown');
}

// Keep the previous distinct snapshot visible across reloads of the same session.
// Acknowledgements are separate from observations. Neither stores free text.
const observationKey='dsl-last-observation-1';
let observed={},observationLocal=true;
try{
 const data=JSON.parse(localStorage.getItem(observationKey)||'{}');
 for(const [t,d] of Object.entries(data)){
  if(eqKey(t)&&d?.last&&[d.last,d.before,d.checked].filter(Boolean).every(x=>
   (x.date===null||/^\d{8}$/.test(x.date))&&(x.price==null||eqNum(x.price)&&x.price>0)&&
   (x.profit==null||eqNum(x.profit))&&typeof x.filing==='string'&&typeof x.window==='string'))observed[t]=d;
 }
}catch{observationLocal=false}
function persistObserved(){
 try{localStorage.setItem(observationKey,JSON.stringify(observed));observationLocal=true}catch{observationLocal=false}
}
function snapshotOf(t){
 const s=eqStock(t),i=eqInfo(t),b=i.latest;
 return {date:s.date,price:s.price,isin:s.isin,filing:b?b.doc+' v'+b.v:'',window:i.ttm?.end||'',profit:i.ttm?.net??null};
}
function trackList(){
 const names=watchNames();
 let changed=false;
 for(const k of Object.keys(observed))if(!names.includes(k)){delete observed[k];changed=true}
 for(const t of names){
  const current=snapshotOf(t),o=observed[t];
  if(!o){observed[t]={asof:eq.asof,last:current,checked:current};changed=true}
  else if((!o.asof||eq.asof>=o.asof)&&(!o.last.date||current.date>=o.last.date)&&JSON.stringify(o.last)!==JSON.stringify(current)){
   observed[t]={asof:eq.asof,before:o.last,last:current,checked:o.checked||o.last};changed=true;
  }
 }
 if(changed)persistObserved();
}
function changesFor(t){
 const s=eqStock(t),o=observed[t],base=o?.before,latest=snapshotOf(t),why=reviewReasons(t),rows=[];
 if(o?.asof>eq.asof)return {t,why,rows:['Atualize a base antes de revisar.']};
 if(base?.price&&s.price&&base.isin===s.isin&&base.date!==s.date){
  rows.push(`${eqDate(base.date)} → ${eqDate(s.date)} · ${eqMoney(base.price)} → ${eqMoney(s.price)} ${eqChange((s.price/base.price-1)*100)}`);
 }else if(!latestTradable(t))rows.push('Sem negócio no último pregão · '+esc(eqStamp(t)));
 else rows.push('Último pregão · '+eqMoney(s.price)+' '+eqChange(s.change));
 if(base&&base.filing!==latest.filing)rows.push('CVM '+esc(base.filing||'—')+' → '+esc(latest.filing||'—'));
 if(base&&eqNum(base.profit)&&eqNum(latest.profit)&&base.profit!==latest.profit)rows.push('Lucro 12m · '+eqCompact(base.profit)+' → '+eqCompact(latest.profit));
 return {t,why,rows};
}
function dailyReview(){
 trackList();
 const items=watchNames().map(changesFor).sort((a,b)=>b.why.length-a.why.length||b.rows.length-a.rows.length||Math.abs(eqStock(b.t).change||0)-Math.abs(eqStock(a.t).change||0));
 if(!items.length)return '<div class="first-watch"><span>☆</span> Marque uma ação com a estrela para ver mudanças de preço e novos balanços a cada visita.</div>';
 const pending=items.filter(x=>x.why.length).length;
 return `<section class="daily-review"><div class="eq-row"><h2>Desde a última consulta</h2><small>${items.length} em acompanhamento · ${pending} para revisar</small></div>
 <div class="review-list">${items.map(({t,rows,why})=>`<button data-review="${t}"><b>${t}</b><span>${rows.join('<br>')}</span><strong>${esc(why.join(' · ')||'Ver tese')} ↗</strong></button>`).join('')}</div>
 <small>${observationLocal?'Compara as duas últimas bases distintas vistas aqui. Na primeira consulta, usa a variação do pregão.':'Sem acesso ao armazenamento. O histórico desta aba não será preservado.'}</small></section>`;
}
